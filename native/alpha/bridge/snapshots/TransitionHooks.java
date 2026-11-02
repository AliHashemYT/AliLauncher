package org.ps4java.launch;
/** Constant-cost frame markers; target records native input/presentation without per-frame disk writes. */
public final class TransitionHooks {
    static volatile boolean nativeEvents;
    private static native long screenBegin(int kind);
    private static native void screenAssigned();
    private static native void screenEnd(long token,boolean failed);
    private static native void frameBegin();
    private static native void frameEnd();
    private static long hostGeneration,hostAssigned,hostStart,hostAssignedNs,hostFrameGen;
    private static long hostPresented;
    public static long begin(Object screen){int kind=screen==null?0:switch(FabricNames.name(screen)){case "euw"->1;case "eub"->2;case "eul"->3;case "etx"->4;case "eux"->5;case "euh"->6;default->7;};
        if(nativeEvents)return screenBegin(kind);hostStart=System.nanoTime();return ++hostGeneration;
    }
    public static void assigned(){if(nativeEvents)screenAssigned();else{hostAssigned=hostGeneration;hostAssignedNs=System.nanoTime();}}
    public static void end(long token,boolean failed){if(nativeEvents)screenEnd(token,failed);else System.out.println("TRANSITION_HOST {\"request\":"+token+",\"setScreenNs\":"+(System.nanoTime()-hostStart)+",\"failed\":"+failed+"}");}
    public static void frameStart(){try{StreamTrace.frameStart();}catch(Throwable ignored){}if(nativeEvents)frameBegin();else hostFrameGen=hostAssigned;}
    public static void frameStop(){try{StreamTrace.frameStop();}catch(Throwable ignored){}if(nativeEvents)frameEnd();else if(hostFrameGen!=0&&hostFrameGen!=hostPresented){hostPresented=hostFrameGen;System.out.println("TRANSITION_HOST_FRAME {\"request\":"+hostFrameGen+",\"assignmentToFrameEndNs\":"+(System.nanoTime()-hostAssignedNs)+",\"physicalPresentationVerified\":false}");}}
}
