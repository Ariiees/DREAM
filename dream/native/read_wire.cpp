// §5.4–5.5. Decode an in-memory record and check complete wires on the worker.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <openssl/evp.h>
#include <optional>
#include "read_geometry.hpp"
#include "read_packed.hpp"

namespace py = pybind11;
namespace wire {

void external_plane(Bytes blob, size_t h, size_t w, unsigned width,
                    const std::string& coder, Output destination) {
    py::gil_scoped_acquire lock;
    auto decode = py::module_::import("dream.state_planes").attr("decompress");
    auto decoded = decode(py::bytes(reinterpret_cast<const char*>(blob.data()),blob.size()),
                          py::make_tuple(h,w),width,coder);
    auto bytes = py::array::ensure(decoded,py::array::c_style);
    require(bytes && bytes.ndim()==2 && size_t(bytes.shape(0))==h &&
            size_t(bytes.shape(1))==w && size_t(bytes.itemsize())==width &&
            size_t(bytes.nbytes())==destination.size(), "state plane extent");
    std::memcpy(destination.data(),bytes.data(),destination.size());
}

struct BufferView {
    py::buffer_info info;
    Bytes bytes;
    explicit BufferView(const py::buffer& input):info(input.request()) {
        require(info.ndim==1 && info.itemsize==1 && (!info.size || info.strides[0]==1),"noncontiguous byte buffer");
        bytes=Bytes(static_cast<const uint8_t*>(info.ptr),size_t(info.size));
    }
};

struct Model {
    Json fitted;
    std::string family, direct;
    size_t off=0,n=0,w=0,h=0,step=0;
    std::vector<std::string> coders;
    std::optional<Projection> projection;
    std::optional<RangeGeometry> radial;
    std::optional<FixedColor> color;
    bool supported=false;
    explicit Model(const std::string& description) {
        auto p=Json::parse(description);
        if(p.contains("packet")) {
            direct=p.at("packet");
            if(direct=="per-message Zstd19"){supported=true;return;}
            if(direct!="transpose+Zstd3" && direct!="FFV1")return;
            const auto& d=p.at("layout");
            off=d.at("off");n=d.at("n");step=d.at("step");
            if(direct=="transpose+Zstd3"){supported=true;return;}
            auto enc=d.at("enc").get<std::string>();
            std::transform(enc.begin(),enc.end(),enc.begin(),[](unsigned char c){return std::tolower(c);});
            supported=enc=="uyvy" || enc=="yuv422";
            if(supported){w=d.at("w");h=d.at("h");}
            return;
        }
        if(!p.contains("program"))return;
        fitted=p.at("program");family=fitted.value("family",std::string());
        coders=fitted.value("state_plane_coders",coders);
        if(coders.empty())return;
        if(family=="projection") {
            const auto& ir=fitted.at("ir");const auto& m=ir.at("projection");
            const auto& op=m.at("arithmetic");
            if(!op.is_object() || op.value("angle_formula","")!="direct" ||
               op.value("angular_units","")!="degrees" || m.value("table_tick",0.)!=0)return;
            projection.emplace(ir);
        } else if(family=="range_geometry")radial.emplace(fitted);
        else if(family=="image_state"){
            if(fitted.at("variant")=="color")color.emplace(fitted);
        } else if(family!="packed" || fitted.contains("model"))return;
        supported=true;
    }

    void restore(Codecs& codecs, State& state, Bytes encoded, Bytes corr, Output out) const {
        require(supported,"unbound record program");
        if(!direct.empty()){
            if(direct=="per-message Zstd19"){codecs.inflate(encoded,out);return;}
            require(off<=out.size() && n<=out.size()-off,"packet wire extent");
            if(direct=="transpose+Zstd3"){
                state.repair.resize(out.size());codecs.inflate(encoded,state.repair);
                Bytes original(state.repair);
                std::memcpy(out.data(),original.data(),off);
                interleave_bytes(original.subspan(off,n),out.subspan(off,n),step);
                size_t end=off+n;
                std::memcpy(out.data()+end,original.data()+end,out.size()-end);
            } else packed_ffv1(encoded,out,off,n,w,h,step);
            return;
        }
        state.decode(codecs,encoded,coders,out.size());
        if(projection)projection->render(state,codecs,corr,out);
        else if(radial)radial->render(state,codecs,corr,out);
        else if(family=="packed")packed_yuv(fitted,state,corr,out);
        else image(fitted,color?&*color:nullptr,codecs,state,corr,out);
    }
};

bool digest_matches(Bytes payload, Bytes expected) {
    if(expected.size()!=32)return false;
    thread_local std::unique_ptr<EVP_MD_CTX,decltype(&EVP_MD_CTX_free)> ctx(EVP_MD_CTX_new(),EVP_MD_CTX_free);
    unsigned char actual[EVP_MAX_MD_SIZE];
    unsigned len=0;
    require(ctx && EVP_DigestInit_ex(ctx.get(),EVP_sha256(),nullptr)==1 &&
            EVP_DigestUpdate(ctx.get(),payload.data(),payload.size())==1 &&
            EVP_DigestFinal_ex(ctx.get(),actual,&len)==1 && len==32,"EVP SHA-256 failed");
    return std::memcmp(actual,expected.data(),len)==0;
}

py::object restore(const Model& model, const py::buffer& pre, const py::buffer& post,
                  const py::buffer& payload, const py::buffer& correction, size_t size, py::object expected) {
    std::optional<BufferView> digest;
    if(!expected.is_none())digest.emplace(py::reinterpret_borrow<py::buffer>(expected));
    bool matched=true;
    BufferView prefix(pre),suffix(post),state(payload),repair(correction);
    require(prefix.bytes.size()<=size && suffix.bytes.size()<=size-prefix.bytes.size(),"wire envelope");
    auto obj=PyBytes_FromStringAndSize(nullptr,static_cast<Py_ssize_t>(size));
    if(!obj)throw py::error_already_set();
    py::bytes result=py::reinterpret_steal<py::bytes>(obj);
    Output out(reinterpret_cast<uint8_t*>(PyBytes_AS_STRING(obj)),size);
    {
        py::gil_scoped_release unlock;
        thread_local Codecs codecs;
        thread_local State scratch;
        auto head=prefix.bytes.size(),tail=suffix.bytes.size();
        std::memcpy(out.data(),prefix.bytes.data(),head);
        std::memcpy(out.data()+size-tail,suffix.bytes.data(),tail);
        model.restore(codecs,scratch,state.bytes,repair.bytes,out.subspan(head,size-head-tail));
        if(digest)matched=digest_matches(out,digest->bytes);
    }
    if(!matched)return py::none();
    return result;
}

bool verified(const py::buffer& payload, size_t n, const py::buffer& expected) {
    BufferView buffer(payload),digest(expected);
    if(buffer.bytes.size()!=n)return false;
    py::gil_scoped_release unlock;
    return digest_matches(buffer.bytes,digest.bytes);
}
}

PYBIND11_MODULE(read_wire, m) {
    py::class_<wire::Model>(m,"Program").def(py::init<const std::string&>())
        .def_readonly("supported",&wire::Model::supported).def("restore",&wire::restore,
            py::arg("pre"), py::arg("post"), py::arg("payload"), py::arg("correction"),
            py::arg("size"), py::arg("expected")=py::none());
    m.def("verified",&wire::verified);
}
