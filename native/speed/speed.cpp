// Tiny Voca Fast for Android: speeding finished speech up without changing its pitch, with the same
// libraries and settings as the Linda add-on's speedup.py (Sonic; Rubber Band 4, faster or finer engine).
#include <jni.h>
#include <vector>
#include <algorithm>
#include "rubberband/rubberband-c.h"
extern "C" {
#include "sonic.h"
}

static const int RATE = 24000;

static jfloatArray toJava(JNIEnv* env, const float* data, size_t n) {
    jfloatArray out = env->NewFloatArray((jsize) n);
    if (out && n) env->SetFloatArrayRegion(out, 0, (jsize) n, data);
    return out;
}

extern "C" JNIEXPORT jfloatArray JNICALL
Java_org_tinyvoca_fast_Speedup_sonic(JNIEnv* env, jclass, jfloatArray wave, jfloat speed) {
    jsize n = env->GetArrayLength(wave);
    std::vector<float> in(n);
    env->GetFloatArrayRegion(wave, 0, n, in.data());
    // Sonic keeps 16-bit integers and does not clip: a peak over full scale would wrap around.
    for (float& x : in) x = std::max(-0.98f, std::min(0.98f, x));
    sonicStream stream = sonicCreateStream(RATE, 1);
    if (!stream) return wave;
    sonicSetSpeed(stream, speed);
    sonicWriteFloatToStream(stream, in.data(), n);
    sonicFlushStream(stream);
    int count = sonicSamplesAvailable(stream);
    std::vector<float> out(std::max(count, 1));
    int read = count ? sonicReadFloatFromStream(stream, out.data(), count) : 0;
    sonicDestroyStream(stream);
    return toJava(env, out.data(), read);
}

extern "C" JNIEXPORT jfloatArray JNICALL
Java_org_tinyvoca_fast_Speedup_rubberband(JNIEnv* env, jclass, jfloatArray wave, jfloat speed, jboolean finer) {
    jsize n = env->GetArrayLength(wave);
    std::vector<float> in(n);
    env->GetFloatArrayRegion(wave, 0, n, in.data());
    RubberBandOptions options = RubberBandOptionThreadingNever | (finer ? RubberBandOptionEngineFiner : 0);
    RubberBandState state = rubberband_new(RATE, 1, options, 1.0 / speed, 1.0);
    if (!state) return wave;
    // Offline mode: the whole piece is known, which gives the best quality and an exact length.
    rubberband_set_expected_input_duration(state, n);
    rubberband_set_max_process_size(state, n);
    const float* channels[1] = {in.data()};
    rubberband_study(state, channels, n, 1);
    rubberband_process(state, channels, n, 1);
    std::vector<float> out;
    int count;
    while ((count = rubberband_available(state)) > 0) {
        std::vector<float> part(count);
        float* parts[1] = {part.data()};
        unsigned got = rubberband_retrieve(state, parts, count);
        out.insert(out.end(), part.begin(), part.begin() + got);
    }
    rubberband_delete(state);
    return toJava(env, out.data(), out.size());
}
