CXX ?= c++
FLAGS = -O3 -std=c++17 -fPIC -shared -ffp-contract=off
OPENCV_PREFIX ?= /opt/opencv-2.4
OPENCV_INCLUDES ?= -I$(OPENCV_PREFIX)/include
OPENCV_LIBS ?= $(OPENCV_PREFIX)/lib

all: stamp_sync.so read_wire.so whole_scan.so camera_model.so camera_med.so lidar_model.so lidar_correction.so libfixedcolor.so librvl.so warp.so ambiguity.so

%.so: %.cpp
	$(CXX) $(FLAGS) $< -o $@

whole_scan.so: whole_scan.cpp lidar_model.cpp lidar_correction.cpp
	$(CXX) $(FLAGS) -march=native $(shell python3-config --includes) $< -o $@ -lzstd

read_wire.so: read_wire.cpp read_planes.hpp read_image.hpp read_geometry.hpp read_packed.hpp
	$(CXX) $(FLAGS) -std=c++20 -fvisibility=hidden -march=native $(shell python3-config --includes) $< -o $@ -lzstd -lcrypto -lavcodec -lavutil

libfixedcolor.so: fixedcolor.cpp
	$(CXX) $(FLAGS) $< -o $@

librvl.so: rvl.cpp
	$(CXX) $(FLAGS) $< -o $@

warp.so: warp.cpp
	$(CXX) $(FLAGS) $(OPENCV_INCLUDES) $< -o $@ -L$(OPENCV_LIBS) -Wl,-rpath,$(OPENCV_LIBS) -lopencv_imgproc -lopencv_core

ROS_PREFIX ?= /opt/ros/humble
stamp_sync.so: stamp_sync.cpp
	$(CXX) $(FLAGS) $(foreach d,$(wildcard $(ROS_PREFIX)/include/*/),-idirafter $(d)) -I$(ROS_PREFIX)/include $< -o $@ -L$(ROS_PREFIX)/lib -Wl,-rpath,$(ROS_PREFIX)/lib -lrclcpp -lrcutils -lmessage_filters
