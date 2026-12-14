// W2 uses the registered ROS two-stream approximate-time policy and 20 Hz callback.
#include <message_filters/sync_policies/approximate_time.h>
#include <sensor_msgs/msg/image.hpp>

#include <array>
#include <cstdint>
#include <functional>
#include <limits>
#include <memory>
#include <vector>

using Image = sensor_msgs::msg::Image;
using Policy = message_filters::sync_policies::ApproximateTime<Image, Image>;

class SyncSession {
    message_filters::Synchronizer<Policy> sync{Policy(10)};
    double last = -std::numeric_limits<double>::infinity();
    uint32_t current = 0;

    void callback(Image::ConstSharedPtr left, Image::ConstSharedPtr right) {
        double time = left->header.stamp.sec + left->header.stamp.nanosec * 1e-9;
        if (time < last + 1.0 / 20.0) return;
        last = time;
        output.push_back({current, left->width, right->width});
    }

public:
    std::vector<std::array<uint32_t, 3>> output;

    SyncSession() {
        sync.registerCallback(std::bind(&SyncSession::callback, this,
                                        std::placeholders::_1, std::placeholders::_2));
    }

    void feed(int64_t stamp, uint32_t ordinal, uint8_t side) {
        current = ordinal;
        auto image = std::make_shared<Image>();
        image->width = ordinal;
        image->header.stamp.sec = stamp / 1000000000;
        image->header.stamp.nanosec = stamp % 1000000000;
        if (side == 0) sync.add<0>(image);
        else sync.add<1>(image);
    }
};

extern "C" void* start_sync() {
    try {
        return new SyncSession();
    } catch (...) {
        return nullptr;
    }
}

extern "C" void end_sync(void* handle) {
    delete static_cast<SyncSession*>(handle);
}

extern "C" int64_t push_sync(void* handle, const int64_t* stamps, const uint32_t* ids,
                             const uint8_t* sides, size_t count, uint32_t* triples, size_t capacity) {
    try {
        auto& session = *static_cast<SyncSession*>(handle);
        session.output.clear();
        for (size_t i = 0; i < count; ++i) session.feed(stamps[i], ids[i], sides[i]);
        if (session.output.size() > capacity) return -1;
        size_t j = 0;
        for (const auto& callback : session.output) {
            for (auto value : callback) triples[j++] = value;
        }
        return static_cast<int64_t>(session.output.size());
    } catch (...) {
        return -1;
    }
}
