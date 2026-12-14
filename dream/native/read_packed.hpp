#pragma once

#include "read_planes.hpp"

namespace wire {

// The stored planes contain Y at full width and U, V at half width.
// The original message orders each pixel pair as U0 Y0 V0 Y1.
inline void uyvy_row(uint8_t* out, const uint8_t* y, const uint8_t* u, const uint8_t* v, size_t pairs) {
    for (size_t i = 0; i < pairs; ++i) {
        out[4*i] = u[i];
        out[4*i + 1] = y[2*i];
        out[4*i + 2] = v[i];
        out[4*i + 3] = y[2*i + 1];
    }
}

inline void packed_yuv(const Json& program, const State& state, Bytes corr, Output out) {
    const auto& shape = program.at("shape");
    require(shape.size() == 2 && state.planes.size() == 3 && state.table.empty() &&
            !program.contains("model") && corr.empty(), "unexpected packed YUV state");
    const size_t h = shape.at(0), w = shape.at(1);
    require(h && w && w % 2 == 0 && product(product(h, w), 2) == out.size(), "UYVY geometry");
    for (size_t k = 0; k < 3; ++k) {
        const Plane& plane = state.planes[k];
        require(plane.width == 1 && plane.h == h && plane.w == (k ? w/2 : w) &&
                plane.bytes.size() == product(plane.w, h), "UYVY plane shape");
    }
    uyvy_row(out.data(), state.planes[0].bytes.data(), state.planes[1].bytes.data(),
             state.planes[2].bytes.data(), product(w, h) / 2);
}

inline void packed_ffv1(Bytes input, Output out, size_t off, size_t n,
                        size_t w, size_t h, size_t step) {
    require(w && h && w <= INT_MAX && h <= INT_MAX && w % 2 == 0 &&
            step == product(w, 2) && n == product(h, step) && off <= out.size() &&
            n <= out.size() - off, "FFV1 UYVY geometry");
    // Each packet starts with lengths for the codec header, wire envelope and frame.
    auto extra = take(input, pop<uint32_t>(input));
    auto envelope = take(input, pop<uint32_t>(input));
    auto frame = take(input, pop<uint32_t>(input));
    require(input.empty() && envelope.size() == out.size() - n && extra.size() <= INT_MAX &&
            !frame.empty() && frame.size() <= INT_MAX, "FFV1 UYVY packet extent");
    const auto* codec = avcodec_find_decoder(AV_CODEC_ID_FFV1);
    require(codec != nullptr, "FFV1 decoder unavailable");
    auto release_context = [](AVCodecContext* c) { avcodec_free_context(&c); };
    auto release_packet = [](AVPacket* p) { av_packet_free(&p); };
    auto release_frame = [](AVFrame* f) { av_frame_free(&f); };
    std::unique_ptr<AVCodecContext, decltype(release_context)> ctx(avcodec_alloc_context3(codec));
    std::unique_ptr<AVPacket, decltype(release_packet)> packet(av_packet_alloc());
    std::unique_ptr<AVFrame, decltype(release_frame)> decoded(av_frame_alloc());
    require(ctx && packet && decoded, "FFV1 decoder allocation");
    ctx->thread_count = 1;
    ctx->thread_type = FF_THREAD_SLICE;
    ctx->width = int(w);
    ctx->height = int(h);
    ctx->pix_fmt = AV_PIX_FMT_YUV422P;
    ctx->extradata = static_cast<uint8_t*>(av_mallocz(extra.size() + AV_INPUT_BUFFER_PADDING_SIZE));
    require(ctx->extradata, "FFV1 decoder metadata");
    std::memcpy(ctx->extradata, extra.data(), extra.size());
    ctx->extradata_size = int(extra.size());
    require(av_new_packet(packet.get(), int(frame.size())) == 0, "FFV1 decoder packet");
    std::memcpy(packet->data, frame.data(), frame.size());
    require(avcodec_open2(ctx.get(), codec, nullptr) == 0 &&
            avcodec_send_packet(ctx.get(), packet.get()) == 0 &&
            avcodec_receive_frame(ctx.get(), decoded.get()) == 0 &&
            decoded->format == AV_PIX_FMT_YUV422P && decoded->width == int(w) &&
            decoded->height == int(h), "FFV1 decoded picture");
    for (int p = 0; p < 3; ++p) {
        require(decoded->data[p] && decoded->linesize[p] >= int(p ? w/2 : w), "FFV1 row stride");
    }
    std::memcpy(out.data(), envelope.data(), off);
    for (size_t r = 0; r < h; ++r) {
        uyvy_row(out.data() + off + r*step, decoded->data[0] + r*decoded->linesize[0],
                 decoded->data[1] + r*decoded->linesize[1], decoded->data[2] + r*decoded->linesize[2], w/2);
    }
    std::memcpy(out.data() + off + n, envelope.data() + off, envelope.size() - off);
}

} // namespace wire
