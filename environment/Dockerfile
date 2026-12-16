FROM ghcr.io/xu-cheng/texlive-full@sha256:9aa57c8ddef934cb1f25837539c654980680ea4d42554a05ca7a672845ebfe6a AS typesetting
FROM ros:humble-ros-base-jammy@sha256:c9216ad36f6d7c69994cb192df28f6d325766dc2e0851f0c2809f438d7e5c221 AS dependencies
ARG DREAM_BUILD_CPUS
COPY environment/docker-step.sh /opt/build-step.sh
SHELL ["/bin/sh","/opt/build-step.sh"]
ENV DEBIAN_FRONTEND=noninteractive OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake curl ca-certificates python3-dev python3-pip python3-opencv \
    python3-matplotlib python3-pil python3-yaml nlohmann-json3-dev libzstd-dev libsqlite3-dev \
    texlive-latex-base texlive-pictures texlive-fonts-recommended tex-gyre fonts-linuxlibertine \
    poppler-utils && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/dream
COPY environment/requirements.txt environment/requirements.txt
RUN python3 -m pip install --no-cache-dir -r environment/requirements.txt
COPY environment/build_warp.sh environment/build_warp.sh
RUN sh environment/build_warp.sh /opt/build /opt/opencv-2.4
FROM dependencies AS sensors
ARG DREAM_BUILD_CPUS
RUN apt-get update && apt-get install -y --no-install-recommends ros-humble-ouster-ros && rm -rf /var/lib/apt/lists/*
FROM sensors AS system
ARG DREAM_BUILD_CPUS
RUN if ! dpkg -s libssl-dev pybind11-dev libavcodec-dev libavutil-dev >/dev/null 2>&1; then \
        apt-get update && apt-get install -y --no-install-recommends libssl-dev pybind11-dev libavcodec-dev libavutil-dev && rm -rf /var/lib/apt/lists/*; \
    fi
FROM system AS offline
COPY --from=typesetting /lib/ld-musl-x86_64.so.1 /lib/ld-musl-x86_64.so.1
COPY --from=typesetting /opt/texlive /opt/texlive
RUN ln -s ld-musl-x86_64.so.1 /lib/libc.musl-x86_64.so.1
RUN apt-get update && apt-get install -y --no-install-recommends strace=5.16-0ubuntu3 && rm -rf /var/lib/apt/lists/*
COPY environment/system.lock /opt/build/system.lock
RUN dpkg-query -W > /opt/build/installed && diff -u /opt/build/system.lock /opt/build/installed
FROM offline AS artifact
ARG DREAM_COMMIT
ENV DREAM_COMMIT="${DREAM_COMMIT}" DREAM_DATA=/data DREAM_WORK=/work DREAM_DOCKER=1
COPY . .
RUN sh environment/build_native.sh -j2 && ln -s /opt/dream/bin/dream /usr/local/bin/dream
ENV PATH="/opt/dream/bin:${PATH}" PYTHONPATH=/opt/dream
CMD ["make", "smoke"]
