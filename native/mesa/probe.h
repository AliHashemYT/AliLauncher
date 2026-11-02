#ifndef PS4JAVA_MESA_PROBE_H
#define PS4JAVA_MESA_PROBE_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int context_created;
    int version_major;
    int version_minor;
    int shader_compiled;
    int framebuffer_complete;
    int texture_verified;
    int depth_verified;
    int blit_verified;
    uint32_t gl_error;
    char version[128];
    char renderer[128];
    char detail[1024];
} Ps4JavaMesaProbe;
/* rgba is caller-owned width*height*4 storage. The logger records the last
 * entered stage even if a native library call crashes. Returns zero only
 * when all context/shader/texture/depth/FBO/readback checks pass. */
int ps4java_mesa_probe(unsigned char* rgba, int width, int height,
                      Ps4JavaMesaProbe* report, void (*log_stage)(const char*));
#ifdef __cplusplus
}
#endif
#endif
