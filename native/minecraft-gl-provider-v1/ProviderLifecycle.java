import java.lang.reflect.Method;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.GL;
import org.lwjgl.opengl.GL11;
import org.lwjgl.system.FunctionProvider;

/** Exercise actual LWJGL/GLFW and the production bridge scope on a desktop GPU. */
public final class ProviderLifecycle {
    static int checks;
    static void check(boolean value) { if (!value) throw new AssertionError(checks); ++checks; }
    static AutoCloseable open() throws Exception {
        Method method=Class.forName("org.ps4java.launch.RealMinecraftStart").getDeclaredMethod("openGlProvider", ClassLoader.class);
        method.setAccessible(true);
        return (AutoCloseable)method.invoke(null,ProviderLifecycle.class.getClassLoader());
    }
    public static void main(String[] args) throws Exception {
        check(GL.getFunctionProvider()==null);
        check(GLFW.glfwInit());
        GLFW.glfwWindowHint(GLFW.GLFW_VISIBLE,GLFW.GLFW_FALSE);
        long window=GLFW.glfwCreateWindow(64,64,"Provider reference",0,0);check(window!=0);
        GLFW.glfwMakeContextCurrent(window);
        try {
            AutoCloseable owned=open();FunctionProvider first=GL.getFunctionProvider();check(first!=null);
            check(first.getFunctionAddress("glGetString")==GLFW.glfwGetProcAddress("glGetString"));
            check(first.getFunctionAddress("glGetString")!=0);
            check(first.equals(first));check(!first.equals(new Object()));
            check(GL.createCapabilities().OpenGL32);check(GL11.glGetString(GL11.GL_VERSION)!=null);
            AutoCloseable borrowed=open();check(GL.getFunctionProvider()==first);
            borrowed.close();check(GL.getFunctionProvider()==first);
            owned.close();check(GL.getFunctionProvider()==null);
            owned.close();check(GL.getFunctionProvider()==null);
            FunctionProvider external=GLFW::glfwGetProcAddress;GL.create(external);
            try(AutoCloseable scope=open()){check(GL.getFunctionProvider()==external);}
            check(GL.getFunctionProvider()==external);GL.destroy();
            try(AutoCloseable scope=open()){check(GL.getFunctionProvider()!=null);throw new java.io.IOException("injected body failure");}
            catch(java.io.IOException expected){check(GL.getFunctionProvider()==null);}
            AutoCloseable replaced=open();GL.destroy();GL.create(external);replaced.close();check(GL.getFunctionProvider()==external);GL.destroy();
            check(GL.getFunctionProvider()==null);
            System.out.println("PROVIDER_LIFECYCLE_CHECKS="+checks);
        } finally {GL.destroy();GLFW.glfwDestroyWindow(window);GLFW.glfwTerminate();}
    }
}
