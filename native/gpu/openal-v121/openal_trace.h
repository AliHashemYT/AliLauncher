/* Project diagnostic hooks; upstream OpenAL retains all cleanup and thread ownership. */
#ifndef PS4JAVA_OPENAL_V121_TRACE_H
#define PS4JAVA_OPENAL_V121_TRACE_H
#include <errno.h>
extern "C" void ps4java_gpu_trace(const char*, int, int);
inline void ps4java_openal_mark(const char* operation, int after, int code=0)
{
    const int saved = errno;
    ps4java_gpu_trace(operation, after, code);
    errno = saved;
}
#endif
