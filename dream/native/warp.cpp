#include <opencv2/core/core.hpp>
#include <opencv2/imgproc/imgproc.hpp>
#include <cstring>

extern "C" const char* cv_build() { return CV_VERSION; }

extern "C" int warp_maps(int w, int h, const double* k, const double* d, int nd,
                         const double* r, const double* p, void* xy, void* fraction) {
    try {
        cv::Mat K(3,3,CV_64F,const_cast<double*>(k)), D(1,nd,CV_64F,const_cast<double*>(d));
        cv::Mat R(3,3,CV_64F,const_cast<double*>(r)), P(3,3,CV_64F,const_cast<double*>(p));
        cv::Mat a(h,w,CV_16SC2,xy), b(h,w,CV_16UC1,fraction);
        cv::initUndistortRectifyMap(K,D,R,P,cv::Size(w,h),CV_16SC2,a,b);
        return 0;
    } catch (const cv::Exception&) { return -1; }
}

extern "C" int transform(const void* input, int w, int h, int type, int dst_w, int dst_h,
                         int color_code, int convert_after, int interp, const void* xy,
                         const void* fraction, void* output, int output_type) {
    try {
        cv::Mat src(h,w,type,const_cast<void*>(input)), gray, temp;
        cv::Mat dst(dst_h,dst_w,output_type,output);
        if (color_code>=0 && !convert_after) { cv::cvtColor(src,gray,color_code); src=gray; }
        cv::Mat& transformed = (color_code>=0 && convert_after) ? temp : dst;
        if (xy) {
            cv::Mat a(dst_h,dst_w,CV_16SC2,const_cast<void*>(xy));
            cv::Mat b(dst_h,dst_w,CV_16UC1,const_cast<void*>(fraction));
            cv::remap(src,transformed,a,b,interp,cv::BORDER_CONSTANT);
        } else {
            cv::resize(src,transformed,cv::Size(dst_w,dst_h),0,0,interp);
        }
        if (color_code>=0 && convert_after) cv::cvtColor(temp,dst,color_code);
        return dst.data==output ? 0 : -2;
    } catch (const cv::Exception&) { return -1; }
}
