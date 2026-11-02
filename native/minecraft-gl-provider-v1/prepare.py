"""Create a fresh game bridge revision; never alter accepted sources."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
source=(ROOT/'native/minecraft-launch-v4/RealMinecraftStart.java').read_text()
addition='''    // Use the real GLFW resolver, as in the existing GPU window tests.
    private static AutoCloseable openGlProvider(ClassLoader loader) throws ReflectiveOperationException {
        Class<?> gl = Class.forName("org.lwjgl.opengl.GL", true, loader);
        Method current = gl.getMethod("getFunctionProvider");
        if (current.invoke(null) != null) return () -> {};
        Class<?> providerType = Class.forName("org.lwjgl.system.FunctionProvider", true, loader);
        Class<?> glfw = Class.forName("org.lwjgl.glfw.GLFW", true, loader);
        Object provider = Proxy.newProxyInstance(loader, new Class<?>[]{providerType}, (proxy, method, arguments) -> {
            if (method.getDeclaringClass() == Object.class) {
                if (method.getName().equals("equals")) return proxy == arguments[0];
                if (method.getName().equals("hashCode")) return System.identityHashCode(proxy);
                return "PS4 Java GLFW OpenGL provider";
            }
            if (!method.getName().equals("getFunctionAddress") || method.getParameterCount() != 1)
                throw new UnsupportedOperationException(method.toString());
            try { return glfw.getMethod("glfwGetProcAddress", method.getParameterTypes()).invoke(null, arguments); }
            catch (InvocationTargetException error) { throw error.getCause(); }
        });
        gl.getMethod("create", providerType).invoke(null, provider);
        if (current.invoke(null) != provider) throw new IllegalStateException("OpenGL provider ownership");
        event("real_glfw_opengl_provider_installed", 0);
        return () -> {
            if (current.invoke(null) == provider) {
                gl.getMethod("setCapabilities", Class.forName("org.lwjgl.opengl.GLCapabilities", false, loader)).invoke(null, new Object[]{null});
                gl.getMethod("destroy").invoke(null);
                event("owned_glfw_opengl_provider_released", 0);
            }
        };
    }
'''
marker='    public static int run(String configuration, String log, boolean events) throws Throwable {'
assert source.count(marker)==1
source=source.replace(marker,addition+marker)
a='            try {\n                Class<?> main = Class.forName("net.minecraft.client.main.Main", true, loader);'
b='            try (AutoCloseable provider = openGlProvider(loader)) {\n                Class<?> main = Class.forName("net.minecraft.client.main.Main", true, loader);'
assert source.count(a)==1
source=source.replace(a,b)
dest=HERE/'RealMinecraftStart.java';assert not dest.exists();dest.write_text(source)
builder=(ROOT/'native/minecraft-launch-v4/build-reference.py').read_text().replace('minecraft-real-launch-reference-v4','minecraft-real-launch-reference-v5').replace('simulationDistance:4','simulationDistance:5')
builder=builder.replace("'-Dio.netty.noUnsafe=true'","'-Dorg.lwjgl.opengl.explicitInit=true','-Dio.netty.noUnsafe=true'")
builder=builder.replace("    assert 'REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in text","    assert 'REAL_MINECRAFT real_glfw_opengl_provider_installed' in text\n    assert 'REAL_MINECRAFT actual_title_screen_stable_no_loading_overlay' in text")
dest=HERE/'build-reference.py';assert not dest.exists();dest.write_text(builder)
