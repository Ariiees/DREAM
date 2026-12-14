FROM ros:humble-ros-base-jammy AS dependencies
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
FROM sensors AS artifact
ARG DREAM_BUILD_CPUS
RUN if ! dpkg -s libssl-dev pybind11-dev libavcodec-dev libavutil-dev >/dev/null 2>&1; then \
        apt-get update && apt-get install -y --no-install-recommends libssl-dev pybind11-dev libavcodec-dev libavutil-dev && rm -rf /var/lib/apt/lists/*; \
    fi
COPY . .
RUN sh environment/build_native.sh -j2 && ln -s /opt/dream/bin/dream /usr/local/bin/dream
ENV PATH="/opt/dream/bin:${PATH}" PYTHONPATH=/opt/dream
CMD ["make", "smoke"]
