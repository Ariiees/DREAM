# Codec and data licences

The artifact source uses the licence at the repository root. The Docker build obtains the following third-party implementations separately. The Python package versions are pinned in [requirements.txt](requirements.txt).

| Measurement component | Implementation and licence |
|---|---|
| Zstandard, including transposed bytes and correction streams | Zstandard offers BSD-3-Clause or GPL-2.0. The Python `zstandard` binding uses BSD-3-Clause. [Zstandard](https://github.com/facebook/zstd) · [Python binding](https://github.com/indygreg/python-zstandard) |
| LZ4 and MCAP | LZ4's library uses BSD-2-Clause. Its Python binding uses BSD-3-Clause. MCAP's Python reader and writer use MIT. [LZ4](https://github.com/lz4/lz4) · [Python binding](https://github.com/python-lz4/python-lz4) · [MCAP](https://github.com/foxglove/mcap) |
| JPEG XL, JPEG-LS and PNG | The imagecodecs wrapper and libjxl use BSD-3-Clause. CharLS uses BSD-3-Clause. libpng uses the PNG Reference Library License and its deflate backend uses the zlib licence. [imagecodecs](https://github.com/cgohlke/imagecodecs) · [libjxl](https://github.com/libjxl/libjxl) · [CharLS](https://github.com/team-charls/charls) · [libpng](https://libpng.org/pub/png/src/libpng-LICENSE.txt) · [zlib](https://zlib.net/zlib_license.html) |
| FFV1 and lossless H.264 RGB | PyAV uses BSD-3-Clause. FFV1 uses FFmpeg's libavcodec. The pinned wheel's `avcodec_license()` reports LGPL version 3 or later. The H.264 RGB arm selects libx264rgb. x264 uses GPL-2.0-or-later and FFmpeg describes the effect of linking GPL components on the combined build. [PyAV](https://github.com/PyAV-Org/PyAV) · [FFmpeg licensing](https://ffmpeg.org/legal.html) · [x264](https://www.videolan.org/developers/x264.html) |
| fpzip | LLNL fpzip and its Python wrapper each use BSD-3-Clause. [LLNL implementation](https://github.com/LLNL/fpzip) · [Python wrapper](https://github.com/seung-lab/fpzip) |
| LAZ | laspy uses BSD-2-Clause. Its lazrs backend uses MIT. [laspy](https://github.com/laspy/laspy) · [lazrs Python](https://github.com/laz-rs/laz-rs-python) · [laz-rs](https://github.com/laz-rs/laz-rs) |
| Draco | Google Draco and DracoPy use Apache-2.0. [Draco](https://github.com/google/draco) · [DracoPy](https://github.com/seung-lab/DracoPy) |
| RVL, MED, transposition and byte correction | The implementations are included in this artifact. [RVL](../dream/native/rvl.cpp) · [MED](../dream/native/camera_med.cpp) · [Artifact licence](../LICENSE) |
| Image geometry and ROS adapters | The warp build uses OpenCV 2.4.13.7 under its three-clause BSD licence. The rosbags Python adapter uses Apache-2.0. The Ouster ROS driver uses BSD-3-Clause and includes upstream component notices. [OpenCV source release](https://github.com/opencv/opencv/tree/2.4.13.7) · [rosbags](https://gitlab.com/ternaris/rosbags) · [Ouster driver](https://github.com/ouster-lidar/ouster-ros) |

The publishers host the public recordings. The [dataset manifest](../data/manifest.csv) lists their download locations, terms and SHA-256 digests. See the [row schema](../data/manifest.schema.json).

We collected the [vehicle recording](../data/vehicle/README.md) ourselves. To protect reviewer anonymity, we provide [measurements and hashes](../results/raw/q4/) during review and will publish the complete recording on Google Drive upon acceptance. The download URL and data licence are pending. See the [release plan](../REPRODUCE.md#the-vehicle-drive-during-review).
