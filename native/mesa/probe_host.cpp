#include "probe.h"
#include <stdio.h>
#include <stdlib.h>
static void trace(const char* text) { fprintf(stderr, "stage=%s\n", text); fflush(stderr); }
static void string_value(const char* text) {
    putchar('"');
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(text); *p; ++p) {
        if (*p == '"' || *p == '\\') { putchar('\\'); putchar(*p); }
        else if (*p < 32) printf("\\u%04x", *p);
        else putchar(*p);
    }
    putchar('"');
}
int main(int argc, char** argv) {
    unsigned char* rgba = static_cast<unsigned char*>(malloc(640 * 360 * 4));
    if (!rgba) return 10;
    Ps4JavaMesaProbe report = {};
    const int result = ps4java_mesa_probe(rgba, 640, 360, &report, trace);
    printf("{\"schema\":1,\"target\":\"desktop-reference\",\"consoleTested\":false,\"result\":%d,\"context\":%d,\"major\":%d,\"minor\":%d,\"shader\":%d,\"fbo\":%d,\"texture\":%d,\"depth\":%d,\"blit\":%d,\"glError\":%u,\"version\":",
        result, report.context_created, report.version_major, report.version_minor, report.shader_compiled,
        report.framebuffer_complete, report.texture_verified, report.depth_verified, report.blit_verified, report.gl_error);
    string_value(report.version); printf(",\"renderer\":"); string_value(report.renderer);
    printf(",\"detail\":"); string_value(report.detail); puts("}");
    if (!result && argc > 1) {
        FILE* image = fopen(argv[1], "wb");
        if (!image) { free(rgba); return 11; }
        fprintf(image, "P6\n640 360\n255\n");
        for (int y = 0; y < 360; ++y) for (int x = 0; x < 640; ++x)
            fwrite(rgba + 4 * (y * 640 + x), 1, 3, image);
        fclose(image);
    }
    free(rgba);
    return result;
}
