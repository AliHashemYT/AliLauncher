package org.lwjgl.opengl;

/** Finish the GL worker (and its LWJGL TLS cleanup) before DestroyJavaVM. */
public final class Ps4JavaGLSession {
    private static final class Result { int value; Throwable failure; }
    public static int run(String coreJar,String glJar) throws Exception {
        Result result=new Result();
        Thread worker=new Thread(()->{
            try { result.value=Ps4JavaGLProbe.runGL(coreJar,glJar); }
            catch(Throwable failure) { result.failure=failure; }
        },"PS4-Java-GL");
        worker.start(); worker.join();
        if(result.failure instanceof Error) throw (Error)result.failure;
        if(result.failure instanceof Exception) throw (Exception)result.failure;
        if(result.failure!=null) throw new AssertionError("GL worker failure");
        if(result.value!=511) throw new AssertionError("Partial GL worker result");
        return result.value;
    }
}
