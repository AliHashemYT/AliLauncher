package org.lwjgl.glfw;
public final class Ps4JavaGlfwSession {
    private static final class Result {int value;Throwable failure;}
    public static int run(String jar) throws Exception {
        Result result=new Result();Thread worker=new Thread(()->{
            try{result.value=Ps4JavaGlfwProbe.run(jar);}catch(Throwable failure){result.failure=failure;}
        },"PS4-Java-GLFW");worker.start();worker.join();
        if(result.failure instanceof Error)throw (Error)result.failure;
        if(result.failure instanceof Exception)throw (Exception)result.failure;
        if(result.failure!=null || result.value!=511)throw new AssertionError("GLFW worker failed");
        return result.value;
    }
}
