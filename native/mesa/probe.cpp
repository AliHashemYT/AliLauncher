#define GL_GLEXT_PROTOTYPES 1
#include <GL/osmesa.h>
#include <GL/glext.h>
#include <stdio.h>
#include <string.h>
#include "probe.h"
#ifdef __ORBIS__
#include "runtime_adapter.h"
#endif

namespace {
struct MesaApi {
    decltype(&::glActiveTexture) glActiveTexture = nullptr;
    decltype(&::glAttachShader) glAttachShader = nullptr;
    decltype(&::glBindAttribLocation) glBindAttribLocation = nullptr;
    decltype(&::glBindBuffer) glBindBuffer = nullptr;
    decltype(&::glBindFragDataLocation) glBindFragDataLocation = nullptr;
    decltype(&::glBindFramebuffer) glBindFramebuffer = nullptr;
    decltype(&::glBindRenderbuffer) glBindRenderbuffer = nullptr;
    decltype(&::glBindTexture) glBindTexture = nullptr;
    decltype(&::glBindVertexArray) glBindVertexArray = nullptr;
    decltype(&::glBlitFramebuffer) glBlitFramebuffer = nullptr;
    decltype(&::glBufferData) glBufferData = nullptr;
    decltype(&::glCheckFramebufferStatus) glCheckFramebufferStatus = nullptr;
    decltype(&::glClear) glClear = nullptr;
    decltype(&::glClearColor) glClearColor = nullptr;
    decltype(&::glClearDepth) glClearDepth = nullptr;
    decltype(&::glCompileShader) glCompileShader = nullptr;
    decltype(&::glCreateProgram) glCreateProgram = nullptr;
    decltype(&::glCreateShader) glCreateShader = nullptr;
    decltype(&::glDeleteBuffers) glDeleteBuffers = nullptr;
    decltype(&::glDeleteFramebuffers) glDeleteFramebuffers = nullptr;
    decltype(&::glDeleteProgram) glDeleteProgram = nullptr;
    decltype(&::glDeleteRenderbuffers) glDeleteRenderbuffers = nullptr;
    decltype(&::glDeleteShader) glDeleteShader = nullptr;
    decltype(&::glDeleteTextures) glDeleteTextures = nullptr;
    decltype(&::glDeleteVertexArrays) glDeleteVertexArrays = nullptr;
    decltype(&::glDepthFunc) glDepthFunc = nullptr;
    decltype(&::glDrawArrays) glDrawArrays = nullptr;
    decltype(&::glEnable) glEnable = nullptr;
    decltype(&::glEnableVertexAttribArray) glEnableVertexAttribArray = nullptr;
    decltype(&::glFinish) glFinish = nullptr;
    decltype(&::glFramebufferRenderbuffer) glFramebufferRenderbuffer = nullptr;
    decltype(&::glFramebufferTexture2D) glFramebufferTexture2D = nullptr;
    decltype(&::glGenBuffers) glGenBuffers = nullptr;
    decltype(&::glGenFramebuffers) glGenFramebuffers = nullptr;
    decltype(&::glGenRenderbuffers) glGenRenderbuffers = nullptr;
    decltype(&::glGenTextures) glGenTextures = nullptr;
    decltype(&::glGenVertexArrays) glGenVertexArrays = nullptr;
    decltype(&::glGetError) glGetError = nullptr;
    decltype(&::glGetIntegerv) glGetIntegerv = nullptr;
    decltype(&::glGetProgramInfoLog) glGetProgramInfoLog = nullptr;
    decltype(&::glGetProgramiv) glGetProgramiv = nullptr;
    decltype(&::glGetShaderInfoLog) glGetShaderInfoLog = nullptr;
    decltype(&::glGetShaderiv) glGetShaderiv = nullptr;
    decltype(&::glGetString) glGetString = nullptr;
    decltype(&::glGetUniformLocation) glGetUniformLocation = nullptr;
    decltype(&::glLinkProgram) glLinkProgram = nullptr;
    decltype(&::glReadPixels) glReadPixels = nullptr;
    decltype(&::glRenderbufferStorage) glRenderbufferStorage = nullptr;
    decltype(&::glShaderSource) glShaderSource = nullptr;
    decltype(&::glTexImage2D) glTexImage2D = nullptr;
    decltype(&::glTexParameteri) glTexParameteri = nullptr;
    decltype(&::glTexSubImage2D) glTexSubImage2D = nullptr;
    decltype(&::glUniform1f) glUniform1f = nullptr;
    decltype(&::glUniform1i) glUniform1i = nullptr;
    decltype(&::glUseProgram) glUseProgram = nullptr;
    decltype(&::glVertexAttribPointer) glVertexAttribPointer = nullptr;
    decltype(&::glViewport) glViewport = nullptr;
    bool load() {
        glActiveTexture = reinterpret_cast<decltype(glActiveTexture)>(OSMesaGetProcAddress("glActiveTexture")); if (!glActiveTexture) return false;
        glAttachShader = reinterpret_cast<decltype(glAttachShader)>(OSMesaGetProcAddress("glAttachShader")); if (!glAttachShader) return false;
        glBindAttribLocation = reinterpret_cast<decltype(glBindAttribLocation)>(OSMesaGetProcAddress("glBindAttribLocation")); if (!glBindAttribLocation) return false;
        glBindBuffer = reinterpret_cast<decltype(glBindBuffer)>(OSMesaGetProcAddress("glBindBuffer")); if (!glBindBuffer) return false;
        glBindFragDataLocation = reinterpret_cast<decltype(glBindFragDataLocation)>(OSMesaGetProcAddress("glBindFragDataLocation")); if (!glBindFragDataLocation) return false;
        glBindFramebuffer = reinterpret_cast<decltype(glBindFramebuffer)>(OSMesaGetProcAddress("glBindFramebuffer")); if (!glBindFramebuffer) return false;
        glBindRenderbuffer = reinterpret_cast<decltype(glBindRenderbuffer)>(OSMesaGetProcAddress("glBindRenderbuffer")); if (!glBindRenderbuffer) return false;
        glBindTexture = reinterpret_cast<decltype(glBindTexture)>(OSMesaGetProcAddress("glBindTexture")); if (!glBindTexture) return false;
        glBindVertexArray = reinterpret_cast<decltype(glBindVertexArray)>(OSMesaGetProcAddress("glBindVertexArray")); if (!glBindVertexArray) return false;
        glBlitFramebuffer = reinterpret_cast<decltype(glBlitFramebuffer)>(OSMesaGetProcAddress("glBlitFramebuffer")); if (!glBlitFramebuffer) return false;
        glBufferData = reinterpret_cast<decltype(glBufferData)>(OSMesaGetProcAddress("glBufferData")); if (!glBufferData) return false;
        glCheckFramebufferStatus = reinterpret_cast<decltype(glCheckFramebufferStatus)>(OSMesaGetProcAddress("glCheckFramebufferStatus")); if (!glCheckFramebufferStatus) return false;
        glClear = reinterpret_cast<decltype(glClear)>(OSMesaGetProcAddress("glClear")); if (!glClear) return false;
        glClearColor = reinterpret_cast<decltype(glClearColor)>(OSMesaGetProcAddress("glClearColor")); if (!glClearColor) return false;
        glClearDepth = reinterpret_cast<decltype(glClearDepth)>(OSMesaGetProcAddress("glClearDepth")); if (!glClearDepth) return false;
        glCompileShader = reinterpret_cast<decltype(glCompileShader)>(OSMesaGetProcAddress("glCompileShader")); if (!glCompileShader) return false;
        glCreateProgram = reinterpret_cast<decltype(glCreateProgram)>(OSMesaGetProcAddress("glCreateProgram")); if (!glCreateProgram) return false;
        glCreateShader = reinterpret_cast<decltype(glCreateShader)>(OSMesaGetProcAddress("glCreateShader")); if (!glCreateShader) return false;
        glDeleteBuffers = reinterpret_cast<decltype(glDeleteBuffers)>(OSMesaGetProcAddress("glDeleteBuffers")); if (!glDeleteBuffers) return false;
        glDeleteFramebuffers = reinterpret_cast<decltype(glDeleteFramebuffers)>(OSMesaGetProcAddress("glDeleteFramebuffers")); if (!glDeleteFramebuffers) return false;
        glDeleteProgram = reinterpret_cast<decltype(glDeleteProgram)>(OSMesaGetProcAddress("glDeleteProgram")); if (!glDeleteProgram) return false;
        glDeleteRenderbuffers = reinterpret_cast<decltype(glDeleteRenderbuffers)>(OSMesaGetProcAddress("glDeleteRenderbuffers")); if (!glDeleteRenderbuffers) return false;
        glDeleteShader = reinterpret_cast<decltype(glDeleteShader)>(OSMesaGetProcAddress("glDeleteShader")); if (!glDeleteShader) return false;
        glDeleteTextures = reinterpret_cast<decltype(glDeleteTextures)>(OSMesaGetProcAddress("glDeleteTextures")); if (!glDeleteTextures) return false;
        glDeleteVertexArrays = reinterpret_cast<decltype(glDeleteVertexArrays)>(OSMesaGetProcAddress("glDeleteVertexArrays")); if (!glDeleteVertexArrays) return false;
        glDepthFunc = reinterpret_cast<decltype(glDepthFunc)>(OSMesaGetProcAddress("glDepthFunc")); if (!glDepthFunc) return false;
        glDrawArrays = reinterpret_cast<decltype(glDrawArrays)>(OSMesaGetProcAddress("glDrawArrays")); if (!glDrawArrays) return false;
        glEnable = reinterpret_cast<decltype(glEnable)>(OSMesaGetProcAddress("glEnable")); if (!glEnable) return false;
        glEnableVertexAttribArray = reinterpret_cast<decltype(glEnableVertexAttribArray)>(OSMesaGetProcAddress("glEnableVertexAttribArray")); if (!glEnableVertexAttribArray) return false;
        glFinish = reinterpret_cast<decltype(glFinish)>(OSMesaGetProcAddress("glFinish")); if (!glFinish) return false;
        glFramebufferRenderbuffer = reinterpret_cast<decltype(glFramebufferRenderbuffer)>(OSMesaGetProcAddress("glFramebufferRenderbuffer")); if (!glFramebufferRenderbuffer) return false;
        glFramebufferTexture2D = reinterpret_cast<decltype(glFramebufferTexture2D)>(OSMesaGetProcAddress("glFramebufferTexture2D")); if (!glFramebufferTexture2D) return false;
        glGenBuffers = reinterpret_cast<decltype(glGenBuffers)>(OSMesaGetProcAddress("glGenBuffers")); if (!glGenBuffers) return false;
        glGenFramebuffers = reinterpret_cast<decltype(glGenFramebuffers)>(OSMesaGetProcAddress("glGenFramebuffers")); if (!glGenFramebuffers) return false;
        glGenRenderbuffers = reinterpret_cast<decltype(glGenRenderbuffers)>(OSMesaGetProcAddress("glGenRenderbuffers")); if (!glGenRenderbuffers) return false;
        glGenTextures = reinterpret_cast<decltype(glGenTextures)>(OSMesaGetProcAddress("glGenTextures")); if (!glGenTextures) return false;
        glGenVertexArrays = reinterpret_cast<decltype(glGenVertexArrays)>(OSMesaGetProcAddress("glGenVertexArrays")); if (!glGenVertexArrays) return false;
        glGetError = reinterpret_cast<decltype(glGetError)>(OSMesaGetProcAddress("glGetError")); if (!glGetError) return false;
        glGetIntegerv = reinterpret_cast<decltype(glGetIntegerv)>(OSMesaGetProcAddress("glGetIntegerv")); if (!glGetIntegerv) return false;
        glGetProgramInfoLog = reinterpret_cast<decltype(glGetProgramInfoLog)>(OSMesaGetProcAddress("glGetProgramInfoLog")); if (!glGetProgramInfoLog) return false;
        glGetProgramiv = reinterpret_cast<decltype(glGetProgramiv)>(OSMesaGetProcAddress("glGetProgramiv")); if (!glGetProgramiv) return false;
        glGetShaderInfoLog = reinterpret_cast<decltype(glGetShaderInfoLog)>(OSMesaGetProcAddress("glGetShaderInfoLog")); if (!glGetShaderInfoLog) return false;
        glGetShaderiv = reinterpret_cast<decltype(glGetShaderiv)>(OSMesaGetProcAddress("glGetShaderiv")); if (!glGetShaderiv) return false;
        glGetString = reinterpret_cast<decltype(glGetString)>(OSMesaGetProcAddress("glGetString")); if (!glGetString) return false;
        glGetUniformLocation = reinterpret_cast<decltype(glGetUniformLocation)>(OSMesaGetProcAddress("glGetUniformLocation")); if (!glGetUniformLocation) return false;
        glLinkProgram = reinterpret_cast<decltype(glLinkProgram)>(OSMesaGetProcAddress("glLinkProgram")); if (!glLinkProgram) return false;
        glReadPixels = reinterpret_cast<decltype(glReadPixels)>(OSMesaGetProcAddress("glReadPixels")); if (!glReadPixels) return false;
        glRenderbufferStorage = reinterpret_cast<decltype(glRenderbufferStorage)>(OSMesaGetProcAddress("glRenderbufferStorage")); if (!glRenderbufferStorage) return false;
        glShaderSource = reinterpret_cast<decltype(glShaderSource)>(OSMesaGetProcAddress("glShaderSource")); if (!glShaderSource) return false;
        glTexImage2D = reinterpret_cast<decltype(glTexImage2D)>(OSMesaGetProcAddress("glTexImage2D")); if (!glTexImage2D) return false;
        glTexParameteri = reinterpret_cast<decltype(glTexParameteri)>(OSMesaGetProcAddress("glTexParameteri")); if (!glTexParameteri) return false;
        glTexSubImage2D = reinterpret_cast<decltype(glTexSubImage2D)>(OSMesaGetProcAddress("glTexSubImage2D")); if (!glTexSubImage2D) return false;
        glUniform1f = reinterpret_cast<decltype(glUniform1f)>(OSMesaGetProcAddress("glUniform1f")); if (!glUniform1f) return false;
        glUniform1i = reinterpret_cast<decltype(glUniform1i)>(OSMesaGetProcAddress("glUniform1i")); if (!glUniform1i) return false;
        glUseProgram = reinterpret_cast<decltype(glUseProgram)>(OSMesaGetProcAddress("glUseProgram")); if (!glUseProgram) return false;
        glVertexAttribPointer = reinterpret_cast<decltype(glVertexAttribPointer)>(OSMesaGetProcAddress("glVertexAttribPointer")); if (!glVertexAttribPointer) return false;
        glViewport = reinterpret_cast<decltype(glViewport)>(OSMesaGetProcAddress("glViewport")); if (!glViewport) return false;
        return true;
    }
};
void stage(void (*logger)(const char*), const char* value) {
    if (logger) logger(value);
}
bool compile_shader(MesaApi& a, GLuint shader, const char* text, Ps4JavaMesaProbe* report) {
    a.glShaderSource(shader, 1, &text, nullptr);
    a.glCompileShader(shader);
    GLint okay = 0;
    a.glGetShaderiv(shader, GL_COMPILE_STATUS, &okay);
    if (!okay) a.glGetShaderInfoLog(shader, sizeof(report->detail), nullptr, report->detail);
    return okay != 0;
}
}

int ps4java_mesa_probe(unsigned char* rgba, int width, int height,
                      Ps4JavaMesaProbe* report, void (*logger)(const char*)) {
    if (!rgba || !report || width < 64 || height < 64 || width > 1920 || height > 1080) return 1;
    memset(report, 0, sizeof(*report));
#ifdef __ORBIS__
    mesa_orbis_set_trace_logger(logger);
    // Clear the callback on every return, including context creation failures.
    struct TraceScope { ~TraceScope() { mesa_orbis_set_trace_logger(nullptr); } } trace_scope;
#endif
    memset(rgba, 0, (size_t)width * (size_t)height * 4);
    // Every requested attribute is checked by Mesa, with no version override.
    const int attributes[] = {OSMESA_FORMAT, OSMESA_RGBA, OSMESA_DEPTH_BITS, 24,
        OSMESA_STENCIL_BITS, 8, OSMESA_PROFILE, OSMESA_CORE_PROFILE,
        OSMESA_CONTEXT_MAJOR_VERSION, 3, OSMESA_CONTEXT_MINOR_VERSION, 2, 0};
    stage(logger, "mesa-create-core-3.2");
    OSMesaContext context = OSMesaCreateContextAttribs(attributes, nullptr);
    if (!context) { snprintf(report->detail, sizeof(report->detail), "OSMesaCreateContextAttribs returned null"); return 2; }
    stage(logger, "mesa-make-current");
    if (!OSMesaMakeCurrent(context, rgba, GL_UNSIGNED_BYTE, width, height)) {
        OSMesaDestroyContext(context); return 3;
    }
    MesaApi a;
    if (!a.load()) { snprintf(report->detail, sizeof(report->detail), "Required OpenGL entry point is missing"); OSMesaDestroyContext(context); return 7; }
    report->context_created = 1;
    OSMesaPixelStore(OSMESA_Y_UP, 0);
    a.glGetIntegerv(GL_MAJOR_VERSION, &report->version_major);
    a.glGetIntegerv(GL_MINOR_VERSION, &report->version_minor);
    const char* version = reinterpret_cast<const char*>(a.glGetString(GL_VERSION));
    const char* renderer = reinterpret_cast<const char*>(a.glGetString(GL_RENDERER));
    snprintf(report->version, sizeof(report->version), "%s", version ? version : "unknown");
    snprintf(report->renderer, sizeof(report->renderer), "%s", renderer ? renderer : "unknown");
    if (report->version_major < 3 || (report->version_major == 3 && report->version_minor < 2)) {
        snprintf(report->detail, sizeof(report->detail), "Actual context is below OpenGL 3.2");
        OSMesaDestroyContext(context); return 4;
    }
    GLuint vertex = 0, fragment = 0, program = 0, vao = 0, vbo = 0;
    GLuint fbo = 0, color = 0, depth = 0, sample = 0;
    int result = 5;
    const char* vertex_text = "#version 150\nin vec2 position; uniform float z; out vec2 uv;\n"
        "void main(){uv=position*0.5+0.5;gl_Position=vec4(position,z,1.0);}\n";
    const char* fragment_text = "#version 150\nuniform sampler2D image; in vec2 uv; out vec4 pixel;\n"
        "void main(){pixel=texture(image,uv);}\n";
    stage(logger, "mesa-compile-glsl-150");
    vertex = a.glCreateShader(GL_VERTEX_SHADER); fragment = a.glCreateShader(GL_FRAGMENT_SHADER);
    if (!compile_shader(a, vertex, vertex_text, report) || !compile_shader(a, fragment, fragment_text, report)) goto cleanup;
    program = a.glCreateProgram(); a.glAttachShader(program, vertex); a.glAttachShader(program, fragment);
    a.glBindAttribLocation(program, 0, "position"); a.glBindFragDataLocation(program, 0, "pixel");
    a.glLinkProgram(program);
    {
        GLint linked = 0; a.glGetProgramiv(program, GL_LINK_STATUS, &linked);
        if (!linked) { a.glGetProgramInfoLog(program, sizeof(report->detail), nullptr, report->detail); goto cleanup; }
    }
    report->shader_compiled = 1;
    stage(logger, "mesa-create-texture-depth-fbo");
    a.glGenTextures(1, &color); a.glBindTexture(GL_TEXTURE_2D, color);
    a.glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 64, 64, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    a.glGenRenderbuffers(1, &depth); a.glBindRenderbuffer(GL_RENDERBUFFER, depth);
    a.glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT24, 64, 64);
    a.glGenFramebuffers(1, &fbo); a.glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    a.glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, color, 0);
    a.glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, depth);
    if (a.glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) {
        snprintf(report->detail, sizeof(report->detail), "Color/depth framebuffer is incomplete"); goto cleanup;
    }
    report->framebuffer_complete = 1;
    a.glGenTextures(1, &sample); a.glActiveTexture(GL_TEXTURE0); a.glBindTexture(GL_TEXTURE_2D, sample);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    a.glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    {
        const unsigned char texels[] = {0,255,0,255, 0,255,255,255,
            0,255,0,255, 0,255,255,255};
        const unsigned char red[] = {255,0,0,255, 255,0,0,255,
            255,0,0,255, 255,0,0,255};
        const float triangle[] = {-0.8f,-0.8f, 0.8f,-0.8f, 0.0f,0.8f};
        a.glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 2, 2, 0, GL_RGBA, GL_UNSIGNED_BYTE, texels);
        a.glGenVertexArrays(1, &vao); a.glBindVertexArray(vao);
        a.glGenBuffers(1, &vbo); a.glBindBuffer(GL_ARRAY_BUFFER, vbo);
        a.glBufferData(GL_ARRAY_BUFFER, sizeof(triangle), triangle, GL_STATIC_DRAW);
        a.glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, nullptr); a.glEnableVertexAttribArray(0);
        a.glUseProgram(program); a.glUniform1i(a.glGetUniformLocation(program, "image"), 0);
        a.glViewport(0, 0, 64, 64); a.glEnable(GL_DEPTH_TEST); a.glDepthFunc(GL_LESS);
        a.glClearColor(0, 0, 1, 1); a.glClearDepth(1.0); a.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        stage(logger, "mesa-texture-draw-readback");
        a.glUniform1f(a.glGetUniformLocation(program, "z"), 0.0f); a.glDrawArrays(GL_TRIANGLES, 0, 3);
        unsigned char center[4] = {}, corner[4] = {}, left[4] = {}, right[4] = {};
        a.glReadPixels(32, 32, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, center);
        a.glReadPixels(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, corner);
        a.glReadPixels(22, 20, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, left);
        a.glReadPixels(42, 20, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, right);
        report->texture_verified = left[0] == 0 && left[1] == 255 && left[2] == 0 &&
            right[0] == 0 && right[1] == 255 && right[2] == 255 &&
            center[0] == 0 && center[1] == 255 && center[2] == 255 &&
            corner[0] == 0 && corner[1] == 0 && corner[2] == 255;
        if (!report->texture_verified) { snprintf(report->detail, sizeof(report->detail), "Textured triangle pixel mismatch"); goto cleanup; }
        stage(logger, "mesa-depth-occlusion-readback");
        a.glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 2, 2, GL_RGBA, GL_UNSIGNED_BYTE, red);
        a.glUniform1f(a.glGetUniformLocation(program, "z"), 0.8f); a.glDrawArrays(GL_TRIANGLES, 0, 3);
        a.glReadPixels(32, 32, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, center);
        report->depth_verified = center[0] == 0 && center[1] == 255 && center[2] == 255;
        if (!report->depth_verified) { snprintf(report->detail, sizeof(report->detail), "Far triangle bypassed depth test"); goto cleanup; }
        stage(logger, "mesa-framebuffer-blit");
        a.glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo); a.glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
        a.glBlitFramebuffer(0, 0, 64, 64, 0, 0, width, height, GL_COLOR_BUFFER_BIT, GL_NEAREST);
        a.glBindFramebuffer(GL_FRAMEBUFFER, 0); a.glFinish();
        a.glReadPixels(width / 2, height / 2, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, center);
        report->blit_verified = center[0] == 0 && center[1] == 255 && center[2] == 255;
        if (!report->blit_verified) { snprintf(report->detail, sizeof(report->detail), "Default framebuffer blit mismatch"); goto cleanup; }
    }
    report->gl_error = a.glGetError();
    result = report->gl_error == GL_NO_ERROR ? 0 : 6;
cleanup:
    stage(logger, "mesa-destroy-context");
    a.glBindFramebuffer(GL_FRAMEBUFFER, 0); a.glUseProgram(0);
    if (vbo) a.glDeleteBuffers(1, &vbo); if (vao) a.glDeleteVertexArrays(1, &vao);
    if (sample) a.glDeleteTextures(1, &sample); if (fbo) a.glDeleteFramebuffers(1, &fbo);
    if (depth) a.glDeleteRenderbuffers(1, &depth); if (color) a.glDeleteTextures(1, &color);
    if (program) a.glDeleteProgram(program); if (vertex) a.glDeleteShader(vertex); if (fragment) a.glDeleteShader(fragment);
    OSMesaDestroyContext(context);
    stage(logger, result == 0 ? "mesa-probe-passed" : "mesa-probe-failed");
    return result;
}
