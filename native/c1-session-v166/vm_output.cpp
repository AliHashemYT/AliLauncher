#include <stdio.h>
#include <stdarg.h>
#include <stdint.h>
#include <errno.h>

// A bounded JNI vfprintf hook. It does not replace global stdout/stderr or
// change VM results. The VM owns all calls until DestroyJavaVM has returned.
static FILE* output;
static unsigned char busy;
static unsigned long long written, dropped;
static int output_error;
static const size_t capacity = 262144;

extern "C" int ps4java_c1_output_open(const char* path) {
  if (output) return EBUSY;
  written = dropped = 0; output_error = 0; busy = 0;
  output = fopen(path, "wb");
  return output ? 0 : errno ? errno : EIO;
}

extern "C" int ps4java_c1_vfprintf(FILE*, const char* format, va_list arguments) {
  const int saved_errno = errno;
  char message[4096];
  const int count = vsnprintf(message, sizeof(message), format, arguments);
  if (count < 0) { errno = saved_errno; return count; }
  if (__atomic_test_and_set(&busy, __ATOMIC_ACQUIRE)) {
    __atomic_add_fetch(&dropped, 1, __ATOMIC_RELAXED);
    errno = saved_errno; return count;
  }
  size_t bytes = static_cast<size_t>(count);
  if (bytes >= sizeof(message)) { bytes = sizeof(message)-1; __atomic_add_fetch(&dropped,1,__ATOMIC_RELAXED); }
  if (bytes > capacity-written) { bytes=capacity-written; __atomic_add_fetch(&dropped,1,__ATOMIC_RELAXED); }
  if (output && bytes) {
    size_t actual = fwrite(message,1,bytes,output); written += actual;
    if (actual != bytes || fflush(output)) output_error = errno ? errno : EIO;
  } else if (!output) output_error = EBADF;
  __atomic_clear(&busy,__ATOMIC_RELEASE);
  errno=saved_errno; return count;
}

extern "C" int ps4java_c1_output_close(void) {
  if (!output) return EBADF;
  if (fclose(output) && !output_error) output_error=errno ? errno : EIO;
  output=nullptr;return output_error;
}
extern "C" unsigned long long ps4java_c1_output_bytes(void) { return written; }
extern "C" unsigned long long ps4java_c1_output_dropped(void) { return __atomic_load_n(&dropped,__ATOMIC_RELAXED); }
