/* Typed core API addresses supplied by this Mesa EGL implementation. */
#pragma once
static struct {
    PFNGLACTIVETEXTUREPROC ActiveTexture;
    PFNGLATTACHSHADERPROC AttachShader;
    PFNGLBINDATTRIBLOCATIONPROC BindAttribLocation;
    PFNGLBINDBUFFERPROC BindBuffer;
    PFNGLBINDFRAGDATALOCATIONPROC BindFragDataLocation;
    PFNGLBINDFRAMEBUFFERPROC BindFramebuffer;
    PFNGLBINDRENDERBUFFERPROC BindRenderbuffer;
    PFNGLBINDTEXTUREPROC BindTexture;
    PFNGLBINDVERTEXARRAYPROC BindVertexArray;
    PFNGLBUFFERDATAPROC BufferData;
    PFNGLCHECKFRAMEBUFFERSTATUSPROC CheckFramebufferStatus;
    PFNGLCLEARPROC Clear;
    PFNGLCLEARCOLORPROC ClearColor;
    PFNGLCLEARDEPTHPROC ClearDepth;
    PFNGLCLIENTWAITSYNCPROC ClientWaitSync;
    PFNGLCOMPILESHADERPROC CompileShader;
    PFNGLCREATEPROGRAMPROC CreateProgram;
    PFNGLCREATESHADERPROC CreateShader;
    PFNGLDELETEBUFFERSPROC DeleteBuffers;
    PFNGLDELETEFRAMEBUFFERSPROC DeleteFramebuffers;
    PFNGLDELETEPROGRAMPROC DeleteProgram;
    PFNGLDELETERENDERBUFFERSPROC DeleteRenderbuffers;
    PFNGLDELETESHADERPROC DeleteShader;
    PFNGLDELETESYNCPROC DeleteSync;
    PFNGLDELETETEXTURESPROC DeleteTextures;
    PFNGLDELETEVERTEXARRAYSPROC DeleteVertexArrays;
    PFNGLDEPTHFUNCPROC DepthFunc;
    PFNGLDEPTHMASKPROC DepthMask;
    PFNGLDISABLEPROC Disable;
    PFNGLDRAWELEMENTSPROC DrawElements;
    PFNGLENABLEPROC Enable;
    PFNGLENABLEVERTEXATTRIBARRAYPROC EnableVertexAttribArray;
    PFNGLFENCESYNCPROC FenceSync;
    PFNGLFRAMEBUFFERRENDERBUFFERPROC FramebufferRenderbuffer;
    PFNGLFRAMEBUFFERTEXTURE2DPROC FramebufferTexture2D;
    PFNGLGENBUFFERSPROC GenBuffers;
    PFNGLGENFRAMEBUFFERSPROC GenFramebuffers;
    PFNGLGENRENDERBUFFERSPROC GenRenderbuffers;
    PFNGLGENTEXTURESPROC GenTextures;
    PFNGLGENVERTEXARRAYSPROC GenVertexArrays;
    PFNGLGETERRORPROC GetError;
    PFNGLGETINTEGERVPROC GetIntegerv;
    PFNGLGETPROGRAMINFOLOGPROC GetProgramInfoLog;
    PFNGLGETPROGRAMIVPROC GetProgramiv;
    PFNGLGETSHADERINFOLOGPROC GetShaderInfoLog;
    PFNGLGETSHADERIVPROC GetShaderiv;
    PFNGLGETSTRINGPROC GetString;
    PFNGLGETUNIFORMLOCATIONPROC GetUniformLocation;
    PFNGLLINKPROGRAMPROC LinkProgram;
    PFNGLPIXELSTOREIPROC PixelStorei;
    PFNGLREADPIXELSPROC ReadPixels;
    PFNGLRENDERBUFFERSTORAGEPROC RenderbufferStorage;
    PFNGLSHADERSOURCEPROC ShaderSource;
    PFNGLTEXIMAGE2DPROC TexImage2D;
    PFNGLTEXPARAMETERIPROC TexParameteri;
    PFNGLUNIFORM1FPROC Uniform1f;
    PFNGLUNIFORM1IPROC Uniform1i;
    PFNGLUNIFORM4FPROC Uniform4f;
    PFNGLUSEPROGRAMPROC UseProgram;
    PFNGLVERTEXATTRIBPOINTERPROC VertexAttribPointer;
    PFNGLVIEWPORTPROC Viewport;
} gl_api;
static int resolve_gl_api(void){
    gl_api.ActiveTexture=(PFNGLACTIVETEXTUREPROC)eglGetProcAddress("glActiveTexture");if(!gl_api.ActiveTexture)return ENOSYS;
    gl_api.AttachShader=(PFNGLATTACHSHADERPROC)eglGetProcAddress("glAttachShader");if(!gl_api.AttachShader)return ENOSYS;
    gl_api.BindAttribLocation=(PFNGLBINDATTRIBLOCATIONPROC)eglGetProcAddress("glBindAttribLocation");if(!gl_api.BindAttribLocation)return ENOSYS;
    gl_api.BindBuffer=(PFNGLBINDBUFFERPROC)eglGetProcAddress("glBindBuffer");if(!gl_api.BindBuffer)return ENOSYS;
    gl_api.BindFragDataLocation=(PFNGLBINDFRAGDATALOCATIONPROC)eglGetProcAddress("glBindFragDataLocation");if(!gl_api.BindFragDataLocation)return ENOSYS;
    gl_api.BindFramebuffer=(PFNGLBINDFRAMEBUFFERPROC)eglGetProcAddress("glBindFramebuffer");if(!gl_api.BindFramebuffer)return ENOSYS;
    gl_api.BindRenderbuffer=(PFNGLBINDRENDERBUFFERPROC)eglGetProcAddress("glBindRenderbuffer");if(!gl_api.BindRenderbuffer)return ENOSYS;
    gl_api.BindTexture=(PFNGLBINDTEXTUREPROC)eglGetProcAddress("glBindTexture");if(!gl_api.BindTexture)return ENOSYS;
    gl_api.BindVertexArray=(PFNGLBINDVERTEXARRAYPROC)eglGetProcAddress("glBindVertexArray");if(!gl_api.BindVertexArray)return ENOSYS;
    gl_api.BufferData=(PFNGLBUFFERDATAPROC)eglGetProcAddress("glBufferData");if(!gl_api.BufferData)return ENOSYS;
    gl_api.CheckFramebufferStatus=(PFNGLCHECKFRAMEBUFFERSTATUSPROC)eglGetProcAddress("glCheckFramebufferStatus");if(!gl_api.CheckFramebufferStatus)return ENOSYS;
    gl_api.Clear=(PFNGLCLEARPROC)eglGetProcAddress("glClear");if(!gl_api.Clear)return ENOSYS;
    gl_api.ClearColor=(PFNGLCLEARCOLORPROC)eglGetProcAddress("glClearColor");if(!gl_api.ClearColor)return ENOSYS;
    gl_api.ClearDepth=(PFNGLCLEARDEPTHPROC)eglGetProcAddress("glClearDepth");if(!gl_api.ClearDepth)return ENOSYS;
    gl_api.ClientWaitSync=(PFNGLCLIENTWAITSYNCPROC)eglGetProcAddress("glClientWaitSync");if(!gl_api.ClientWaitSync)return ENOSYS;
    gl_api.CompileShader=(PFNGLCOMPILESHADERPROC)eglGetProcAddress("glCompileShader");if(!gl_api.CompileShader)return ENOSYS;
    gl_api.CreateProgram=(PFNGLCREATEPROGRAMPROC)eglGetProcAddress("glCreateProgram");if(!gl_api.CreateProgram)return ENOSYS;
    gl_api.CreateShader=(PFNGLCREATESHADERPROC)eglGetProcAddress("glCreateShader");if(!gl_api.CreateShader)return ENOSYS;
    gl_api.DeleteBuffers=(PFNGLDELETEBUFFERSPROC)eglGetProcAddress("glDeleteBuffers");if(!gl_api.DeleteBuffers)return ENOSYS;
    gl_api.DeleteFramebuffers=(PFNGLDELETEFRAMEBUFFERSPROC)eglGetProcAddress("glDeleteFramebuffers");if(!gl_api.DeleteFramebuffers)return ENOSYS;
    gl_api.DeleteProgram=(PFNGLDELETEPROGRAMPROC)eglGetProcAddress("glDeleteProgram");if(!gl_api.DeleteProgram)return ENOSYS;
    gl_api.DeleteRenderbuffers=(PFNGLDELETERENDERBUFFERSPROC)eglGetProcAddress("glDeleteRenderbuffers");if(!gl_api.DeleteRenderbuffers)return ENOSYS;
    gl_api.DeleteShader=(PFNGLDELETESHADERPROC)eglGetProcAddress("glDeleteShader");if(!gl_api.DeleteShader)return ENOSYS;
    gl_api.DeleteSync=(PFNGLDELETESYNCPROC)eglGetProcAddress("glDeleteSync");if(!gl_api.DeleteSync)return ENOSYS;
    gl_api.DeleteTextures=(PFNGLDELETETEXTURESPROC)eglGetProcAddress("glDeleteTextures");if(!gl_api.DeleteTextures)return ENOSYS;
    gl_api.DeleteVertexArrays=(PFNGLDELETEVERTEXARRAYSPROC)eglGetProcAddress("glDeleteVertexArrays");if(!gl_api.DeleteVertexArrays)return ENOSYS;
    gl_api.DepthFunc=(PFNGLDEPTHFUNCPROC)eglGetProcAddress("glDepthFunc");if(!gl_api.DepthFunc)return ENOSYS;
    gl_api.DepthMask=(PFNGLDEPTHMASKPROC)eglGetProcAddress("glDepthMask");if(!gl_api.DepthMask)return ENOSYS;
    gl_api.Disable=(PFNGLDISABLEPROC)eglGetProcAddress("glDisable");if(!gl_api.Disable)return ENOSYS;
    gl_api.DrawElements=(PFNGLDRAWELEMENTSPROC)eglGetProcAddress("glDrawElements");if(!gl_api.DrawElements)return ENOSYS;
    gl_api.Enable=(PFNGLENABLEPROC)eglGetProcAddress("glEnable");if(!gl_api.Enable)return ENOSYS;
    gl_api.EnableVertexAttribArray=(PFNGLENABLEVERTEXATTRIBARRAYPROC)eglGetProcAddress("glEnableVertexAttribArray");if(!gl_api.EnableVertexAttribArray)return ENOSYS;
    gl_api.FenceSync=(PFNGLFENCESYNCPROC)eglGetProcAddress("glFenceSync");if(!gl_api.FenceSync)return ENOSYS;
    gl_api.FramebufferRenderbuffer=(PFNGLFRAMEBUFFERRENDERBUFFERPROC)eglGetProcAddress("glFramebufferRenderbuffer");if(!gl_api.FramebufferRenderbuffer)return ENOSYS;
    gl_api.FramebufferTexture2D=(PFNGLFRAMEBUFFERTEXTURE2DPROC)eglGetProcAddress("glFramebufferTexture2D");if(!gl_api.FramebufferTexture2D)return ENOSYS;
    gl_api.GenBuffers=(PFNGLGENBUFFERSPROC)eglGetProcAddress("glGenBuffers");if(!gl_api.GenBuffers)return ENOSYS;
    gl_api.GenFramebuffers=(PFNGLGENFRAMEBUFFERSPROC)eglGetProcAddress("glGenFramebuffers");if(!gl_api.GenFramebuffers)return ENOSYS;
    gl_api.GenRenderbuffers=(PFNGLGENRENDERBUFFERSPROC)eglGetProcAddress("glGenRenderbuffers");if(!gl_api.GenRenderbuffers)return ENOSYS;
    gl_api.GenTextures=(PFNGLGENTEXTURESPROC)eglGetProcAddress("glGenTextures");if(!gl_api.GenTextures)return ENOSYS;
    gl_api.GenVertexArrays=(PFNGLGENVERTEXARRAYSPROC)eglGetProcAddress("glGenVertexArrays");if(!gl_api.GenVertexArrays)return ENOSYS;
    gl_api.GetError=(PFNGLGETERRORPROC)eglGetProcAddress("glGetError");if(!gl_api.GetError)return ENOSYS;
    gl_api.GetIntegerv=(PFNGLGETINTEGERVPROC)eglGetProcAddress("glGetIntegerv");if(!gl_api.GetIntegerv)return ENOSYS;
    gl_api.GetProgramInfoLog=(PFNGLGETPROGRAMINFOLOGPROC)eglGetProcAddress("glGetProgramInfoLog");if(!gl_api.GetProgramInfoLog)return ENOSYS;
    gl_api.GetProgramiv=(PFNGLGETPROGRAMIVPROC)eglGetProcAddress("glGetProgramiv");if(!gl_api.GetProgramiv)return ENOSYS;
    gl_api.GetShaderInfoLog=(PFNGLGETSHADERINFOLOGPROC)eglGetProcAddress("glGetShaderInfoLog");if(!gl_api.GetShaderInfoLog)return ENOSYS;
    gl_api.GetShaderiv=(PFNGLGETSHADERIVPROC)eglGetProcAddress("glGetShaderiv");if(!gl_api.GetShaderiv)return ENOSYS;
    gl_api.GetString=(PFNGLGETSTRINGPROC)eglGetProcAddress("glGetString");if(!gl_api.GetString)return ENOSYS;
    gl_api.GetUniformLocation=(PFNGLGETUNIFORMLOCATIONPROC)eglGetProcAddress("glGetUniformLocation");if(!gl_api.GetUniformLocation)return ENOSYS;
    gl_api.LinkProgram=(PFNGLLINKPROGRAMPROC)eglGetProcAddress("glLinkProgram");if(!gl_api.LinkProgram)return ENOSYS;
    gl_api.PixelStorei=(PFNGLPIXELSTOREIPROC)eglGetProcAddress("glPixelStorei");if(!gl_api.PixelStorei)return ENOSYS;
    gl_api.ReadPixels=(PFNGLREADPIXELSPROC)eglGetProcAddress("glReadPixels");if(!gl_api.ReadPixels)return ENOSYS;
    gl_api.RenderbufferStorage=(PFNGLRENDERBUFFERSTORAGEPROC)eglGetProcAddress("glRenderbufferStorage");if(!gl_api.RenderbufferStorage)return ENOSYS;
    gl_api.ShaderSource=(PFNGLSHADERSOURCEPROC)eglGetProcAddress("glShaderSource");if(!gl_api.ShaderSource)return ENOSYS;
    gl_api.TexImage2D=(PFNGLTEXIMAGE2DPROC)eglGetProcAddress("glTexImage2D");if(!gl_api.TexImage2D)return ENOSYS;
    gl_api.TexParameteri=(PFNGLTEXPARAMETERIPROC)eglGetProcAddress("glTexParameteri");if(!gl_api.TexParameteri)return ENOSYS;
    gl_api.Uniform1f=(PFNGLUNIFORM1FPROC)eglGetProcAddress("glUniform1f");if(!gl_api.Uniform1f)return ENOSYS;
    gl_api.Uniform1i=(PFNGLUNIFORM1IPROC)eglGetProcAddress("glUniform1i");if(!gl_api.Uniform1i)return ENOSYS;
    gl_api.Uniform4f=(PFNGLUNIFORM4FPROC)eglGetProcAddress("glUniform4f");if(!gl_api.Uniform4f)return ENOSYS;
    gl_api.UseProgram=(PFNGLUSEPROGRAMPROC)eglGetProcAddress("glUseProgram");if(!gl_api.UseProgram)return ENOSYS;
    gl_api.VertexAttribPointer=(PFNGLVERTEXATTRIBPOINTERPROC)eglGetProcAddress("glVertexAttribPointer");if(!gl_api.VertexAttribPointer)return ENOSYS;
    gl_api.Viewport=(PFNGLVIEWPORTPROC)eglGetProcAddress("glViewport");if(!gl_api.Viewport)return ENOSYS;
    return 0;
}
#define glActiveTexture gl_api.ActiveTexture
#define glAttachShader gl_api.AttachShader
#define glBindAttribLocation gl_api.BindAttribLocation
#define glBindBuffer gl_api.BindBuffer
#define glBindFragDataLocation gl_api.BindFragDataLocation
#define glBindFramebuffer gl_api.BindFramebuffer
#define glBindRenderbuffer gl_api.BindRenderbuffer
#define glBindTexture gl_api.BindTexture
#define glBindVertexArray gl_api.BindVertexArray
#define glBufferData gl_api.BufferData
#define glCheckFramebufferStatus gl_api.CheckFramebufferStatus
#define glClear gl_api.Clear
#define glClearColor gl_api.ClearColor
#define glClearDepth gl_api.ClearDepth
#define glClientWaitSync gl_api.ClientWaitSync
#define glCompileShader gl_api.CompileShader
#define glCreateProgram gl_api.CreateProgram
#define glCreateShader gl_api.CreateShader
#define glDeleteBuffers gl_api.DeleteBuffers
#define glDeleteFramebuffers gl_api.DeleteFramebuffers
#define glDeleteProgram gl_api.DeleteProgram
#define glDeleteRenderbuffers gl_api.DeleteRenderbuffers
#define glDeleteShader gl_api.DeleteShader
#define glDeleteSync gl_api.DeleteSync
#define glDeleteTextures gl_api.DeleteTextures
#define glDeleteVertexArrays gl_api.DeleteVertexArrays
#define glDepthFunc gl_api.DepthFunc
#define glDepthMask gl_api.DepthMask
#define glDisable gl_api.Disable
#define glDrawElements gl_api.DrawElements
#define glEnable gl_api.Enable
#define glEnableVertexAttribArray gl_api.EnableVertexAttribArray
#define glFenceSync gl_api.FenceSync
#define glFramebufferRenderbuffer gl_api.FramebufferRenderbuffer
#define glFramebufferTexture2D gl_api.FramebufferTexture2D
#define glGenBuffers gl_api.GenBuffers
#define glGenFramebuffers gl_api.GenFramebuffers
#define glGenRenderbuffers gl_api.GenRenderbuffers
#define glGenTextures gl_api.GenTextures
#define glGenVertexArrays gl_api.GenVertexArrays
#define glGetError gl_api.GetError
#define glGetIntegerv gl_api.GetIntegerv
#define glGetProgramInfoLog gl_api.GetProgramInfoLog
#define glGetProgramiv gl_api.GetProgramiv
#define glGetShaderInfoLog gl_api.GetShaderInfoLog
#define glGetShaderiv gl_api.GetShaderiv
#define glGetString gl_api.GetString
#define glGetUniformLocation gl_api.GetUniformLocation
#define glLinkProgram gl_api.LinkProgram
#define glPixelStorei gl_api.PixelStorei
#define glReadPixels gl_api.ReadPixels
#define glRenderbufferStorage gl_api.RenderbufferStorage
#define glShaderSource gl_api.ShaderSource
#define glTexImage2D gl_api.TexImage2D
#define glTexParameteri gl_api.TexParameteri
#define glUniform1f gl_api.Uniform1f
#define glUniform1i gl_api.Uniform1i
#define glUniform4f gl_api.Uniform4f
#define glUseProgram gl_api.UseProgram
#define glVertexAttribPointer gl_api.VertexAttribPointer
#define glViewport gl_api.Viewport
