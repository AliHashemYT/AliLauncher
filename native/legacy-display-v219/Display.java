package org.lwjgl.opengl;
import java.awt.Canvas;
import java.nio.ByteBuffer;
import org.lwjgl.LWJGLException;
import org.lwjgl.PointerBuffer;
import org.ps4java.legacy.LegacyPlatform;

/** LWJGL2 Display contract backed by the parent-loaded, genuine Orbis GLFW port. */
public final class Display {
 private static DisplayMode mode=new DisplayMode(Integer.getInteger("ps4java.legacy.width",1920),Integer.getInteger("ps4java.legacy.height",1080)),desktop=new DisplayMode(Integer.getInteger("ps4java.legacy.width",1920),Integer.getInteger("ps4java.legacy.height",1080),32,60);
 private static String title="Minecraft";private static boolean full,resizable;
 private static final Drawable drawable=new Drawable(){
  public boolean isCurrent(){return LegacyPlatform.isCurrent();}public void makeCurrent(){LegacyPlatform.current();}public void releaseContext(){LegacyPlatform.release();}public void destroy(){Display.destroy();}
  public void setCLSharingProperties(PointerBuffer p)throws LWJGLException{throw new LWJGLException("OpenCL sharing is not supported by the native PS4 runtime");}
 };
 private Display(){}
 public static Drawable getDrawable(){return drawable;}
 public static DisplayMode[] getAvailableDisplayModes(){return new DisplayMode[]{new DisplayMode(1280,720,32,60),new DisplayMode(1600,900,32,60),new DisplayMode(1920,1080,32,60)};}
 public static DisplayMode getDesktopDisplayMode(){return desktop;}public static DisplayMode getDisplayMode(){return mode;}
 public static void setDisplayMode(DisplayMode m)throws LWJGLException{if(m==null)throw new NullPointerException("mode");int w=m.getWidth(),h=m.getHeight();if(!LegacyPlatform.supported(w,h)){w=1280;h=720;System.out.println("ORBIS_LEGACY_DISPLAY requested="+m+" mappedToConsole=1280x720");}mode=new DisplayMode(w,h,32,60);if(isCreated()){try{LegacyPlatform.resize(w,h,full);mode=new DisplayMode(getWidth(),getHeight(),32,60);}catch(RuntimeException e){throw new LWJGLException("Console display resize failed",e);}}}
 public static void setDisplayConfiguration(float gamma,float brightness,float contrast)throws LWJGLException{if(gamma!=1||brightness!=0||contrast!=1)throw new LWJGLException("Console gamma ramps are not exposed; use Minecraft brightness settings");}
 public static void sync(int fps){LegacyPlatform.sync(fps);}public static String getTitle(){return title;}
 public static Canvas getParent(){return null;}public static void setParent(Canvas c)throws LWJGLException{if(c!=null)throw new LWJGLException("AWT embedded windows are unsupported on native PS4");}
 public static void setFullscreen(boolean f)throws LWJGLException{full=f;if(isCreated())setDisplayMode(mode);}
 public static void setDisplayModeAndFullscreen(DisplayMode m)throws LWJGLException{full=m.isFullscreenCapable();setDisplayMode(m);}
 public static boolean isFullscreen(){return isCreated()?LegacyPlatform.fullscreen():full;}
 public static void setTitle(String t){title=t==null?"":t;LegacyPlatform.title(title);}
 public static boolean isCloseRequested(){return LegacyPlatform.closeRequested();}public static boolean isVisible(){return LegacyPlatform.visible();}public static boolean isActive(){return LegacyPlatform.active();}public static boolean isDirty(){return LegacyPlatform.dirty();}
 public static void processMessages(){LegacyPlatform.poll();}public static void swapBuffers(){LegacyPlatform.swap();}public static void update(){update(true);}public static void update(boolean process){swapBuffers();if(process)processMessages();}
 public static void releaseContext(){LegacyPlatform.release();}public static boolean isCurrent(){return LegacyPlatform.isCurrent();}public static void makeCurrent(){LegacyPlatform.current();}
 public static void create()throws LWJGLException{create(new PixelFormat());}public static void create(PixelFormat p)throws LWJGLException{create(p,(Drawable)null,(ContextAttribs)null);}public static void create(PixelFormat p,Drawable d)throws LWJGLException{create(p,d,(ContextAttribs)null);}public static void create(PixelFormat p,ContextAttribs c)throws LWJGLException{create(p,null,c);}
 public static void create(PixelFormat p,Drawable d,ContextAttribs c)throws LWJGLException{
  if(d!=null)throw new LWJGLException("Shared GL contexts are not supported on native PS4");
  if(p==null)throw new NullPointerException("pixel format");if(p.isStereo()||p.isFloatingPoint()||p.getAuxBuffers()!=0||p.getAccumulationBitsPerPixel()!=0||p.isSRGB())throw new LWJGLException("Requested legacy framebuffer format is not supported");
  if(c!=null&&(c.isProfileCore()||c.isProfileES()||c.isForwardCompatible()||c.getLayerPlane()!=0))throw new LWJGLException("Minecraft 1.8.9 requires the compatibility OpenGL context on native PS4");
  try{LegacyPlatform.create(mode.getWidth(),mode.getHeight(),title,p.getAlphaBits(),p.getDepthBits(),p.getStencilBits(),p.getSamples(),full);mode=new DisplayMode(getWidth(),getHeight(),32,60);}catch(RuntimeException e){throw new LWJGLException("Native PS4 legacy display creation failed",e);}
 }
 public static void create(PixelFormatLWJGL p)throws LWJGLException{if(!(p instanceof PixelFormat))throw new LWJGLException("OpenGL ES framebuffer is unsupported");create((PixelFormat)p);}
 public static void create(PixelFormatLWJGL p,Drawable d)throws LWJGLException{if(!(p instanceof PixelFormat))throw new LWJGLException("OpenGL ES framebuffer is unsupported");create((PixelFormat)p,d);}
 public static void create(PixelFormatLWJGL p,org.lwjgl.opengles.ContextAttribs c)throws LWJGLException{throw new LWJGLException("OpenGL ES contexts are unsupported by this desktop Minecraft port");}
 public static void create(PixelFormatLWJGL p,Drawable d,org.lwjgl.opengles.ContextAttribs c)throws LWJGLException{throw new LWJGLException("OpenGL ES contexts are unsupported by this desktop Minecraft port");}
 public static void setInitialBackground(float r,float g,float b){LegacyDisplayBackground.set(r,g,b);}
 public static void destroy(){LegacyPlatform.destroy();}public static boolean isCreated(){return LegacyPlatform.window()!=0;}
 public static void setSwapInterval(int i){if(isCreated())LegacyPlatform.interval(i);}public static void setVSyncEnabled(boolean b){setSwapInterval(b?1:0);}
 public static void setLocation(int x,int y){if(x>0||y>0)throw new UnsupportedOperationException("A console scanout has no desktop location");}
 public static String getAdapter(){return "Orbis Mesa/Zink/RADV";}public static String getVersion(){return org.lwjgl.Sys.getVersion();}
 public static int setIcon(ByteBuffer[] icons){return 0;} // No operating-system window icon exists for console scanout.
 public static void setResizable(boolean b){resizable=b;}public static boolean isResizable(){return resizable;}public static boolean wasResized(){return LegacyPlatform.resized();}
 public static int getX(){return 0;}public static int getY(){return 0;}public static int getWidth(){return isCreated()?LegacyPlatform.width():mode.getWidth();}public static int getHeight(){return isCreated()?LegacyPlatform.height():mode.getHeight();}public static float getPixelScaleFactor(){return 1;}
 static boolean getPrivilegedBoolean(String s){return Boolean.getBoolean(s);}static String getPrivilegedString(String s){return System.getProperty(s);}
}
final class LegacyDisplayBackground {static float r,g,b;static void set(float a,float c,float d){r=a;g=c;b=d;}}
