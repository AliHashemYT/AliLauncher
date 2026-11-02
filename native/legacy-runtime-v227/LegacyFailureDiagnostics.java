package org.ps4java.legacy;

/** Preserve the first Java error; an unavailable crash-report query must never enter native GL. */
public final class LegacyFailureDiagnostics {
 private LegacyFailureDiagnostics(){}
 public static void record(Throwable failure,String phase){
  System.err.println("LEGACY189_FIRST_FAILURE phase="+phase+" type="+failure.getClass().getName());
  failure.printStackTrace(System.err);
 }
 public static String glString(int name){
  if(LegacyPlatform.window()==0||!LegacyPlatform.isCurrent())throw new IllegalStateException("OpenGL crash-report query unavailable: no current legacy context");
  return org.lwjgl.opengl.GL11.glGetString(name);
 }
}
