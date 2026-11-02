package org.lwjgl.input;
import org.lwjgl.LWJGLException;
import org.ps4java.legacy.LegacyPlatform;
public final class Mouse {
 public static final int EVENT_SIZE=22;private static long[] event;private static Cursor cursor;
 private Mouse(){}
 public static Cursor getNativeCursor(){return cursor;}public static Cursor setNativeCursor(Cursor c)throws LWJGLException{if(c!=null)throw new LWJGLException("Custom OS cursor images are unsupported; the Orbis renderer supplies its visible cursor");Cursor old=cursor;cursor=c;return old;}
 public static boolean isClipMouseCoordinatesToWindow(){return LegacyPlatform.clip();}public static void setClipMouseCoordinatesToWindow(boolean b){LegacyPlatform.clip(b);}public static void setCursorPosition(int x,int y){LegacyPlatform.mousePosition(x,y);}
 public static void create()throws LWJGLException{if(LegacyPlatform.window()==0)throw new LWJGLException("Create Display before Mouse");LegacyPlatform.mouse(true);}public static boolean isCreated(){return LegacyPlatform.mouse();}public static void destroy(){LegacyPlatform.mouse(false);event=null;}
 public static void poll(){if(!isCreated())throw new IllegalStateException("Mouse is not created");}public static boolean isButtonDown(int b){return LegacyPlatform.buttonDown(b);}
 public static String getButtonName(int b){return b>=0&&b<getButtonCount()?"BUTTON"+b:null;}public static int getButtonIndex(String s){try{return s!=null&&s.startsWith("BUTTON")?Integer.parseInt(s.substring(6)):-1;}catch(NumberFormatException e){return -1;}}
 public static boolean next(){event=LegacyPlatform.nextMouse();return event!=null;}private static long e(int n){if(event==null)throw new IllegalStateException("No current mouse event");return event[n];}
 public static int getEventButton(){return (int)e(0);}public static boolean getEventButtonState(){return e(1)!=0;}public static int getEventDX(){return (int)e(2);}public static int getEventDY(){return (int)e(3);}public static int getEventX(){return (int)e(4);}public static int getEventY(){return (int)e(5);}public static int getEventDWheel(){return (int)e(6);}public static long getEventNanoseconds(){return e(7);}
 public static int getX(){return LegacyPlatform.mouseX();}public static int getY(){return LegacyPlatform.mouseY();}public static int getDX(){return LegacyPlatform.takeDX();}public static int getDY(){return LegacyPlatform.takeDY();}public static int getDWheel(){return LegacyPlatform.takeWheel();}public static int getButtonCount(){return 5;}public static boolean hasWheel(){return true;}
 public static boolean isGrabbed(){return LegacyPlatform.grabbed();}public static void setGrabbed(boolean b){LegacyPlatform.grabbed(b);}public static void updateCursor(){}public static boolean isInsideWindow(){return LegacyPlatform.active();}
}
