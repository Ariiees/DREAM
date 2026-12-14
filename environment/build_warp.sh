#!/bin/sh
# Build the warp ABI used by the v17 reprojection family.
set -eu
work=${1:?supply a working directory}
prefix=${2:?supply an installation prefix}
mkdir -p "$work" "$prefix/include/opencv2" "$prefix/lib"
curl -fLsS --retry 3 https://codeload.github.com/opencv/opencv/tar.gz/refs/tags/2.4.13.7 -o "$work/warp.tgz"
(cd "$work" && echo '192d903588ae2cdceab3d7dc5a5636b023132c8369f184ca89ccec0312ae33d0  warp.tgz' | sha256sum -c -)
tar -xzf "$work/warp.tgz" -C "$work"
src="$work/opencv-2.4.13.7"
build="$work/warp-build"
cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTS=OFF -DBUILD_PERF_TESTS=OFF \
    -DBUILD_EXAMPLES=OFF -DBUILD_opencv_python=OFF -DBUILD_opencv_java=OFF -DBUILD_opencv_gpu=OFF \
    -DWITH_CUDA=OFF -DWITH_FFMPEG=OFF -DWITH_IPP=OFF -DWITH_OPENEXR=OFF -DWITH_OPENCL=OFF
cmake --build "$build" --target opencv_imgproc -j2
cp -a "$build"/lib/libopencv_core.so* "$build"/lib/libopencv_imgproc.so* "$prefix/lib/"
cp -R "$src/modules/core/include/opencv2/." "$src/modules/imgproc/include/opencv2/." "$prefix/include/opencv2/"
cp "$build/cvconfig.h" "$prefix/include/"
