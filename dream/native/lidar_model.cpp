// Decode inferred range, azimuth, beam slots, intensity and firing time to
// the original six-field layout. Corrections are handled by the caller.
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <vector>

template<typename T>
static inline void store(std::uint8_t *dst, T value) {
    std::memcpy(dst, &value, sizeof(value));
}

extern "C" void predict_scan(const std::uint16_t *ranges, const std::uint8_t *intensities,
                             const std::uint16_t *azimuth, const double *time,
                             const double *elev, const double *offset, const std::uint16_t *ring,
                             const double *time_offset, std::size_t n, std::size_t period,
                             std::size_t time_stride, double quantum, std::uint8_t *out) {
    constexpr double rad = 3.141592653589793238462643383279502884 / 180.;
    std::vector<double> cos_elev(period), sin_elev(period);
    for (std::size_t j = 0; j < period; ++j) {
        cos_elev[j] = std::cos(elev[j] * rad);
        sin_elev[j] = std::sin(elev[j] * rad);
    }
    std::size_t tick = 0;
    const double *base_time = time;
    for (std::size_t first = 0, g = 0; first < n; first += period, ++g) {
        const std::size_t count = std::min(period, n - first);
        const double angle = azimuth[g] * 0.01;
        for (std::size_t j = 0; j < count; ++j, out += 26) {
            const std::size_t i = first + j;
            float xyz[3] = {};
            if (ranges[i]) {
                const double r = ranges[i] * quantum;
                const double xy = r * cos_elev[j];
                const double bearing = (angle + offset[j]) * rad;
                xyz[0] = static_cast<float>(xy * std::cos(bearing));
                xyz[1] = static_cast<float>(xy * std::sin(bearing));
                xyz[2] = static_cast<float>(r * sin_elev[j]);
            }
            std::memcpy(out, xyz, sizeof(xyz));
            store(out + 12, static_cast<float>(intensities[i]));
            store(out + 16, ring[j]);
            store(out + 18, *base_time + time_offset[tick]);
            if (++tick == time_stride) {
                tick = 0;
                ++base_time;
            }
        }
    }
}

namespace {
constexpr double kRadians = 3.141592653589793238462643383279502884 / 180.;

double angle_degrees(const void *angles, std::size_t i, double grid) {
    if (grid == 0.) return static_cast<const double *>(angles)[i];
    if (grid == .01) return static_cast<const std::uint16_t *>(angles)[i] * grid;
    return static_cast<const std::uint32_t *>(angles)[i] * grid;
}

template<typename Trig>
Trig angle_radians(double degrees, bool degrees_first) {
    return degrees_first ? static_cast<Trig>(degrees) * static_cast<Trig>(kRadians)
                         : static_cast<Trig>(degrees * kRadians);
}

// The optional descriptor writes directly into a caller-selected numeric layout.
struct Layout {
    int width, offsets[7], types[7];
    const double *translation;
    double range_scale, table_tick;
    const double *origin;
    const double *range_offset;
};
inline void scalar(std::uint8_t *out, const Layout &l, int lane, double v) {
    if (l.offsets[lane] < 0) return;
    out += l.offsets[lane];
    switch (l.types[lane]) {
      case 1: store(out, static_cast<uint8_t>(v)); break;
      case 2: store(out, static_cast<uint16_t>(v)); break;
      case 3: store(out, static_cast<uint32_t>(v)); break;
      case 4: store(out, static_cast<float>(v)); break;
      case 5: store(out, v); break;
    }
}
struct Scan {
    const std::uint16_t *ranges;
    const std::uint8_t *intensities;
    const void *azimuth;
    const double *time, *elev, *offset;
    const std::uint16_t *rings;
    const double *time_offset;
    std::size_t n, period, time_stride;
    double quantum, grid;
    bool float_distance, radians_first, addition;
    std::uint8_t *out;
    const Layout *layout = nullptr;
};

template<typename Trig, typename Product>
void project_scan(const Scan& s) {
    // Tables hold the chosen float/double rounded trigonometric values. In the
    // addition variant, each firing and beam enters the trig functions once.
    const Layout *l = s.layout;
    const int width = l ? l->width : 26;
    const double table_step = l ? l->table_tick : 0;
    const int entries = table_step ? std::lround(360/table_step) : 0;
    std::vector<float> lut_s(entries), lut_c(entries);
    for (int i=0;i<entries;++i) {
        lut_s[i]=std::sin(i*table_step*kRadians); lut_c[i]=std::cos(i*table_step*kRadians);
    }
    auto index = [&](double degrees) {int v=std::lround(degrees/table_step)%entries;return v<0?v+entries:v;};
    std::vector<Trig> se(s.period), ce(s.period), sa(s.period), ca(s.period), off_rad(s.period);
    for (std::size_t j=0; j<s.period; ++j) {
        const Trig el = angle_radians<Trig>(s.elev[j], !s.radians_first);
        se[j] = entries ? lut_s[index(s.elev[j])] : std::sin(el);
        ce[j] = entries ? lut_c[index(s.elev[j])] : std::cos(el);
        off_rad[j] = angle_radians<Trig>(s.offset[j], !s.radians_first);
        if (s.addition) {
            sa[j] = entries ? lut_s[index(s.offset[j])] : std::sin(off_rad[j]);
            ca[j] = entries ? lut_c[index(s.offset[j])] : std::cos(off_rad[j]);
        }
    }
    std::size_t tick = 0;
    const double *time = s.time;
    std::uint8_t *out = s.out;
    for (std::size_t first=0, g=0; first<s.n; first+=s.period, ++g) {
        const double a = angle_degrees(s.azimuth, g, s.grid);
        const Trig a_rad = angle_radians<Trig>(a, !s.radians_first);
        const Trig base_sin = s.addition ? (entries ? lut_s[index(a)] : std::sin(a_rad)) : 0;
        const Trig base_cos = s.addition ? (entries ? lut_c[index(a)] : std::cos(a_rad)) : 0;
        double ox=0.,oy=0.,oz=0.;
        if(l && l->origin) {
            const double cosine=std::cos(a*kRadians), sine=std::sin(a*kRadians);
            ox=l->origin[0]*cosine-l->origin[1]*sine;
            oy=l->origin[0]*sine+l->origin[1]*cosine;oz=l->origin[2];
        }
        const std::size_t count=std::min(s.period, s.n-first);
        for (std::size_t j=0; j<count; ++j, out+=width) {
            const std::size_t i=first+j;
            double xyz[3] = {};
            if (s.ranges[i]) {
                Product r = s.float_distance
                    ? static_cast<Product>(s.ranges[i] * static_cast<float>(s.quantum))
                    : static_cast<Product>(s.ranges[i] * s.quantum);
                if (l && l->range_offset)
                    r = s.float_distance ? static_cast<float>(r) + static_cast<float>(l->range_offset[j])
                                         : r + l->range_offset[j];
                const Product xy = r * static_cast<Product>(ce[j]);
                Trig cosine, sine;
                if (s.addition) {
                    cosine = base_cos*ca[j] - base_sin*sa[j];
                    sine = base_sin*ca[j] + base_cos*sa[j];
                } else if (entries) {
                    int ix=index(a+s.offset[j]);cosine=lut_c[ix];sine=lut_s[ix];
                } else {
                    const Trig angle = s.radians_first
                        ? a_rad + off_rad[j]
                        : (static_cast<Trig>(a) + static_cast<Trig>(s.offset[j])) *
                          static_cast<Trig>(kRadians);
                    cosine = std::cos(angle);
                    sine = std::sin(angle);
                }
                xyz[0] = xy * static_cast<Product>(cosine);
                xyz[1] = xy * static_cast<Product>(sine);
                xyz[2] = r * static_cast<Product>(se[j]);
                if(l && l->origin) {xyz[0]+=ox;xyz[1]+=oy;xyz[2]+=oz;}
            }
            if(l) {
                for(int d=0;d<3;++d) scalar(out,*l,d,xyz[d]+(l->translation && s.ranges[i] ? l->translation[3*j+d] : 0.));
                scalar(out,*l,3,s.intensities[i]); scalar(out,*l,4,s.rings[j]);
                scalar(out,*l,5,*time+s.time_offset[tick]); scalar(out,*l,6,std::round(s.ranges[i]*s.quantum*l->range_scale));
            } else {
                for(int d=0;d<3;++d) store(out+4*d,static_cast<float>(xyz[d]));
                store(out+12, static_cast<float>(s.intensities[i]));
                store(out+16, s.rings[j]);store(out+18,*time+s.time_offset[tick]);
            }
            if (++tick == s.time_stride) {
                tick=0;
                ++time;
            }
        }
    }
}
}

extern "C" void predict_operation(const std::uint16_t *ranges, const std::uint8_t *intensities,
                                  const void *azimuth, const double *time, const double *elev,
                                  const double *offset, const std::uint16_t *rings,
                                  const double *time_offset, std::size_t n, std::size_t period,
                                  std::size_t stride, double quantum, double grid,
                                  int float_distance, int float_trig, int float_products,
                                  int radians_first, int addition, std::uint8_t *out) {
    const Scan s{ranges, intensities, azimuth, time, elev, offset, rings, time_offset, n, period,
                 stride, quantum, grid, bool(float_distance), bool(radians_first), bool(addition), out};
    if (float_trig) {
        if (float_products) project_scan<float,float>(s);
        else project_scan<float,double>(s);
    } else {
        if (float_products) project_scan<double,float>(s);
        else project_scan<double,double>(s);
    }
}

extern "C" void predict_layout(const std::uint16_t *ranges, const std::uint8_t *intensities,
                                  const void *azimuth, const double *time, const double *elev,
                                  const double *offset, const std::uint16_t *rings,
                                  const double *time_offset, std::size_t n, std::size_t period,
                                  std::size_t stride, double quantum, double grid,
                                  int float_distance, int float_trig, int float_products,
                                  int radians_first, int addition, const Layout *layout, std::uint8_t *out) {
    const Scan s{ranges, intensities, azimuth, time, elev, offset, rings, time_offset, n, period,
                 stride, quantum, grid, bool(float_distance), bool(radians_first), bool(addition), out, layout};
    if (float_trig) {
        if (float_products) project_scan<float,float>(s);
        else project_scan<float,double>(s);
    } else {
        if (float_products) project_scan<double,float>(s);
        else project_scan<double,double>(s);
    }
}
