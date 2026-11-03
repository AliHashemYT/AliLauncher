/* AliLauncher by AliHashemYT. Host-only library bootstrap, no PS4 pass. */
import org.lwjgl.opengl.GL;
import org.lwjgl.system.Platform;
import org.lwjgl.system.orbis.OrbisLibrary;
public final class OpenGL238Reference {
    public static void main(String[] args){
        System.load(args[0]);if(Platform.get()!=Platform.ORBIS)throw new AssertionError("Orbis Java branch not used");
        var provider=GL.getFunctionProvider();if(provider==null)throw new AssertionError("Actual provider missing");
        if(provider.getFunctionAddress("glClear")==0||provider.getFunctionAddress("glGetString")==0)throw new AssertionError("Real Windows GL exports missing");
        if(provider.getFunctionAddress("ali238_nonexistent_function")!=0)throw new AssertionError("Unknown address fabricated");
        boolean rejected=false;try{GL.createCapabilities();}catch(IllegalStateException expected){rejected=true;}
        if(!rejected)throw new AssertionError("A nonexistent GL context was advertised");
        rejected=false;try{OrbisLibrary.open("org.lwjgl.opengl","not-ported");}catch(UnsatisfiedLinkError expected){rejected=true;}
        if(!rejected)throw new AssertionError("Unsupported library accepted");
        GL.destroy();System.out.println("OPENGL238_HOST_REFERENCE_PASSED patchedOrbisJava=true genuineWindowsLwjgl=true realGlAddresses=true missingSymbolZero=true noContextRejected=true hostResolverFixture=true PS4=false");
    }
}
