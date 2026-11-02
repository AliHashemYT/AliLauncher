package org.lwjgl.input;
import org.lwjgl.LWJGLException;
import org.ps4java.legacy.LegacyGamepad;
import org.ps4java.legacy.LegacyPlatform;
/** LWJGL 2 event API over a reusable native gamepad snapshot; no JInput/desktop native library. */
public final class Controllers {
 private static boolean created;private static final Pad pad=new Pad();private static long frame=Long.MIN_VALUE;
 private static final boolean[] oldButtons=new boolean[10];private static final float[] oldAxes=new float[6];private static float oldX,oldY;
 private static final int CAP=256;private static final int[] types=new int[CAP],indices=new int[CAP];private static final float[] values=new float[CAP];private static final long[] times=new long[CAP];private static int read,write,type,index;private static float value;private static long time;
 private Controllers(){}
 public static void create()throws LWJGLException{if(created)return;created=true;poll();}
 public static boolean isCreated(){return created;}public static void destroy(){created=false;clearEvents();java.util.Arrays.fill(oldButtons,false);java.util.Arrays.fill(oldAxes,0);frame=Long.MIN_VALUE;}
 private static void require(){if(!created)throw new IllegalStateException("Controllers not created");}
 public static int getControllerCount(){require();poll();return LegacyGamepad.seen()?1:0;}
 public static Controller getController(int i){require();if(i!=0||!LegacyGamepad.seen())throw new IndexOutOfBoundsException("controller");return pad;}
 private static void event(int t,int i,float v){int next=(write+1)%CAP;if(next==read)read=(read+1)%CAP;types[write]=t;indices[write]=i;values[write]=v;times[write]=System.nanoTime();write=next;}
 public static void poll(){require();long f=LegacyPlatform.presentedFrames();if(f==frame)return;frame=f;LegacyGamepad.sample();
  for(int i=0;i<10;i++){boolean v=LegacyGamepad.button(i);if(v!=oldButtons[i]){event(1,i,v?1:0);oldButtons[i]=v;}}
  for(int i=0;i<6;i++){float v=pad.getAxisValue(i);if(v!=oldAxes[i]){event(2,i,v);oldAxes[i]=v;}}
  float x=LegacyGamepad.povX(),y=LegacyGamepad.povY();if(x!=oldX){event(3,-1,x);oldX=x;}if(y!=oldY){event(4,-1,y);oldY=y;}
 }
 public static void clearEvents(){read=write=0;type=0;}public static boolean next(){require();poll();if(read==write){type=0;return false;}type=types[read];index=indices[read];value=values[read];time=times[read];read=(read+1)%CAP;return true;}
 public static Controller getEventSource(){return type==0?null:pad;}public static int getEventControlIndex(){return index;}public static long getEventNanoseconds(){return time;}
 public static boolean isEventButton(){return type==1;}public static boolean isEventAxis(){return type==2;}public static boolean isEventXAxis(){return type==2&&index==1;}public static boolean isEventYAxis(){return type==2&&index==0;}public static boolean isEventPovX(){return type==3;}public static boolean isEventPovY(){return type==4;}
 public static boolean getEventButtonState(){return type==1&&value!=0;}public static float getEventXAxisValue(){return pad.getXAxisValue();}public static float getEventYAxisValue(){return pad.getYAxisValue();}
 private static final class Pad implements Controller {
  private final float[] dead={.12f,.12f,.12f,.12f,0,0};
  private void axisIndex(int i){if(i<0||i>=6)throw new IndexOutOfBoundsException("axis");}
  public String getName(){return LegacyGamepad.name();}public int getIndex(){return 0;}public int getButtonCount(){return 10;}
  public String getButtonName(int i){return new String[]{"Cross","Circle","Square","Triangle","L1","R1","Share","Options","L3","R3"}[i];}
  public boolean isButtonPressed(int i){if(i<0||i>=10)throw new IndexOutOfBoundsException("button");return LegacyGamepad.button(i);}public void poll(){Controllers.poll();}
  public float getPovX(){return LegacyGamepad.povX();}public float getPovY(){return LegacyGamepad.povY();}public float getDeadZone(int i){axisIndex(i);return dead[i];}
  // LWJGL/JInput stores finite dead zones without a [0,1] restriction. Joypad
  // auto-calibration adds .15 to the magnitude; its decrement UI can go below 0.
  public void setDeadZone(int i,float v){axisIndex(i);if(!Float.isFinite(v))throw new IllegalArgumentException("dead zone");dead[i]=v;}
  public int getAxisCount(){return 6;}public String getAxisName(int i){return new String[]{"Left Y","Left X","Right Y","Right X","L2","R2"}[i];}
  public float getAxisValue(int i){axisIndex(i);float v=LegacyGamepad.axis(i);return Math.abs(v)<dead[i]?0:v;}
  public float getXAxisValue(){return getAxisValue(1);}public float getXAxisDeadZone(){return getDeadZone(1);}public void setXAxisDeadZone(float v){setDeadZone(1,v);}
  public float getYAxisValue(){return getAxisValue(0);}public float getYAxisDeadZone(){return getDeadZone(0);}public void setYAxisDeadZone(float v){setDeadZone(0,v);}
  public float getZAxisValue(){return getAxisValue(4);}public float getZAxisDeadZone(){return getDeadZone(4);}public void setZAxisDeadZone(float v){setDeadZone(4,v);}
  public float getRXAxisValue(){return getAxisValue(3);}public float getRXAxisDeadZone(){return getDeadZone(3);}public void setRXAxisDeadZone(float v){setDeadZone(3,v);}
  public float getRYAxisValue(){return getAxisValue(2);}public float getRYAxisDeadZone(){return getDeadZone(2);}public void setRYAxisDeadZone(float v){setDeadZone(2,v);}
  public float getRZAxisValue(){return getAxisValue(5);}public float getRZAxisDeadZone(){return getDeadZone(5);}public void setRZAxisDeadZone(float v){setDeadZone(5,v);}
  public int getRumblerCount(){return 0;}public String getRumblerName(int i){throw new IndexOutOfBoundsException("Rumble unavailable");}public void setRumblerStrength(int i,float s){throw new UnsupportedOperationException("Legacy rumble is not implemented on Orbis");}
 }
}
