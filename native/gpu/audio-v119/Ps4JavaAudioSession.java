package org.lwjgl.openal;
/** Execute the existing real AL/ALC fixture on an owned, joined Java worker. */
public final class Ps4JavaAudioSession {
    private static final class Result {String value;Throwable failure;}
    public static String run(String core,String audio) throws Exception {
        Result result=new Result();Thread worker=new Thread(()->{
            try{result.value=Ps4JavaOpenALProbe.run(core,audio);}catch(Throwable failure){result.failure=failure;}
        },"PS4-Java-OpenAL");worker.start();worker.join();
        if(result.failure instanceof Error)throw (Error)result.failure;
        if(result.failure instanceof Exception)throw (Exception)result.failure;
        if(result.failure!=null||result.value==null)throw new AssertionError("OpenAL worker failed");
        return result.value;
    }
}
