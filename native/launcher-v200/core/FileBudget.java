package org.ps4java.launch;
/** Stage-bound descriptor telemetry, never per-frame and never filename/token content. */
public final class FileBudget {
 private static native String snapshot(int stage);
 public static void capture(int stage){
  try{System.out.println("ORBIS_FILE_BUDGET "+snapshot(stage));}
  catch(UnsatisfiedLinkError host){System.out.println("ORBIS_FILE_BUDGET native_unavailable physicalPS4=false");}
 }
}
