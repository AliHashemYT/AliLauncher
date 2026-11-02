package org.ps4java.legacy;

import java.nio.*;
import java.util.concurrent.locks.LockSupport;
import org.lwjgl.glfw.*;
import org.lwjgl.opengl.GL;
import static org.lwjgl.glfw.GLFW.*;
import static org.lwjgl.system.MemoryUtil.NULL;

/** Parent-loaded native platform. Child LWJGL2 facades never redefine LWJGL3 JNI classes. */
public final class LegacyPlatform {
 private LegacyPlatform(){}
 private static long window, nextFrame;
 private static volatile long presentedFrames;
 private static boolean initialized, keyboard, mouse, grabbed, repeat, resized, dirty, clip=true;
 private static double lastX,lastY, wheel;
 private static boolean suppressCharacter;
 private static int dx,dy,scroll;
 private static final boolean[] keys=new boolean[256],buttons=new boolean[8];
 private static final long[][] ke=new long[2048][5],me=new long[2048][8];
 private static int kr,kw,mr,mw;
 private static final int[] legacy=new int[GLFW_KEY_LAST+1];
 private static GLFWKeyCallback keyCallback;
 private static GLFWCharCallback charCallback;
 private static GLFWCursorPosCallback cursorCallback;
 private static GLFWMouseButtonCallback buttonCallback;
 private static GLFWScrollCallback scrollCallback;
 private static GLFWFramebufferSizeCallback sizeCallback;
 private static int width=1280,height=720;
 static {
  // The legacy values are the documented LWJGL2/DirectInput scan codes, not GLFW key numbers.
  int[] letters={30,48,46,32,18,33,34,35,23,36,37,38,50,49,24,25,16,19,31,20,22,47,17,45,21,44};
  for(int i=0;i<26;i++)legacy[GLFW_KEY_A+i]=letters[i];
  for(int i=0;i<9;i++)legacy[GLFW_KEY_1+i]=2+i;legacy[GLFW_KEY_0]=11;
  int[][] map={{GLFW_KEY_ESCAPE,1},{GLFW_KEY_MINUS,12},{GLFW_KEY_EQUAL,13},{GLFW_KEY_BACKSPACE,14},{GLFW_KEY_TAB,15},{GLFW_KEY_LEFT_BRACKET,26},{GLFW_KEY_RIGHT_BRACKET,27},{GLFW_KEY_ENTER,28},{GLFW_KEY_LEFT_CONTROL,29},{GLFW_KEY_SEMICOLON,39},{GLFW_KEY_APOSTROPHE,40},{GLFW_KEY_GRAVE_ACCENT,41},{GLFW_KEY_LEFT_SHIFT,42},{GLFW_KEY_BACKSLASH,43},{GLFW_KEY_COMMA,51},{GLFW_KEY_PERIOD,52},{GLFW_KEY_SLASH,53},{GLFW_KEY_RIGHT_SHIFT,54},{GLFW_KEY_KP_MULTIPLY,55},{GLFW_KEY_LEFT_ALT,56},{GLFW_KEY_SPACE,57},{GLFW_KEY_CAPS_LOCK,58},{GLFW_KEY_NUM_LOCK,69},{GLFW_KEY_SCROLL_LOCK,70},{GLFW_KEY_KP_7,71},{GLFW_KEY_KP_8,72},{GLFW_KEY_KP_9,73},{GLFW_KEY_KP_SUBTRACT,74},{GLFW_KEY_KP_4,75},{GLFW_KEY_KP_5,76},{GLFW_KEY_KP_6,77},{GLFW_KEY_KP_ADD,78},{GLFW_KEY_KP_1,79},{GLFW_KEY_KP_2,80},{GLFW_KEY_KP_3,81},{GLFW_KEY_KP_0,82},{GLFW_KEY_KP_DECIMAL,83},{GLFW_KEY_F11,87},{GLFW_KEY_F12,88},{GLFW_KEY_KP_ENTER,156},{GLFW_KEY_RIGHT_CONTROL,157},{GLFW_KEY_KP_DIVIDE,181},{GLFW_KEY_PRINT_SCREEN,183},{GLFW_KEY_RIGHT_ALT,184},{GLFW_KEY_PAUSE,197},{GLFW_KEY_HOME,199},{GLFW_KEY_UP,200},{GLFW_KEY_PAGE_UP,201},{GLFW_KEY_LEFT,203},{GLFW_KEY_RIGHT,205},{GLFW_KEY_END,207},{GLFW_KEY_DOWN,208},{GLFW_KEY_PAGE_DOWN,209},{GLFW_KEY_INSERT,210},{GLFW_KEY_DELETE,211},{GLFW_KEY_LEFT_SUPER,219},{GLFW_KEY_RIGHT_SUPER,220},{GLFW_KEY_MENU,221}};
  for(int[] m:map)legacy[m[0]]=m[1];for(int i=0;i<10;i++)legacy[GLFW_KEY_F1+i]=59+i;
 }
 public static synchronized void initialize(){if(!initialized){if(!glfwInit())throw new IllegalStateException("Native Orbis GLFW initialization failed");initialized=true;}}
 public static synchronized void create(int w,int h,String title,int alpha,int depth,int stencil,int samples,boolean fullscreen){
  if(window!=0)throw new IllegalStateException("Display is already created");initialize();
  if(!supported(w,h))throw new IllegalArgumentException("Native PS4 display supports 1280x720, 1600x900, 1920x1080");
  glfwDefaultWindowHints();if(Boolean.getBoolean("ps4java.legacy.hidden"))glfwWindowHint(GLFW_VISIBLE,GLFW_FALSE);glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR,3);glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR,2);
  glfwWindowHint(GLFW_OPENGL_PROFILE,GLFW_OPENGL_COMPAT_PROFILE);glfwWindowHint(GLFW_OPENGL_FORWARD_COMPAT,GLFW_FALSE);
  glfwWindowHint(GLFW_ALPHA_BITS,alpha);glfwWindowHint(GLFW_DEPTH_BITS,depth);glfwWindowHint(GLFW_STENCIL_BITS,stencil);glfwWindowHint(GLFW_SAMPLES,samples);
  window=glfwCreateWindow(w,h,title,fullscreen?glfwGetPrimaryMonitor():NULL,NULL);
  if(window==NULL)throw new IllegalStateException("Orbis compatibility OpenGL window creation failed; check native GLFW error log");
  try{
   presentedFrames=0;glfwMakeContextCurrent(window);GL.createCapabilities();int[] x={0},y={0};glfwGetFramebufferSize(window,x,y);width=x[0];height=y[0];
   double[] px={0},py={0};glfwGetCursorPos(window,px,py);lastX=px[0];lastY=py[0];
   keyCallback=glfwSetKeyCallback(window,(win,key,scan,action,mods)->key(key,action));
   charCallback=glfwSetCharCallback(window,(win,cp)->character(cp));
   cursorCallback=glfwSetCursorPosCallback(window,(win,cx,cy)->cursor(cx,cy));
   buttonCallback=glfwSetMouseButtonCallback(window,(win,b,action,mods)->button(b,action));
   scrollCallback=glfwSetScrollCallback(window,(win,sx,sy)->wheel(sy));
   sizeCallback=glfwSetFramebufferSizeCallback(window,(win,nw,nh)->{width=nw;height=nh;resized=dirty=true;});
   glfwSwapInterval(1);keyboard=mouse=true;resized=dirty=true;
   System.out.println("ORBIS_LEGACY_DISPLAY context="+org.lwjgl.opengl.GL11.glGetString(org.lwjgl.opengl.GL11.GL_VERSION)+" renderer="+org.lwjgl.opengl.GL11.glGetString(org.lwjgl.opengl.GL11.GL_RENDERER)+" framebuffer="+width+"x"+height);
  }catch(Throwable failure){destroy();throw failure;}
 }
 public static boolean supported(int w,int h){return w==1280&&h==720||w==1600&&h==900||w==1920&&h==1080;}
 private static synchronized void key(int key,int action){if(!keyboard||key<0||key>=legacy.length)return;int k=legacy[key];if(k==0)return;keys[k]=action!=GLFW_RELEASE;suppressCharacter=action==GLFW_REPEAT&&!repeat;if(suppressCharacter)return;long[] e=ke[kw];e[0]=k;e[1]=action==GLFW_RELEASE?0:1;e[2]=0;e[3]=System.nanoTime();e[4]=action==GLFW_REPEAT?1:0;kw=(kw+1)%ke.length;if(kw==kr)kr=(kr+1)%ke.length;}
 private static synchronized void character(int cp){if(!keyboard||suppressCharacter)return;char[] chars=Character.toChars(cp);for(char c:chars){int last=(kw-1+ke.length)%ke.length;if(kw!=kr&&ke[last][1]==1&&ke[last][2]==0){ke[last][2]=c;continue;}long[]e=ke[kw];e[0]=0;e[1]=1;e[2]=c;e[3]=System.nanoTime();e[4]=0;kw=(kw+1)%ke.length;if(kw==kr)kr=(kr+1)%ke.length;}}
 private static synchronized void mouseEvent(int button,boolean pressed,int mx,int my,int wx){long[]e=me[mw];e[0]=button;e[1]=pressed?1:0;e[2]=mx;e[3]=my;e[4]=Math.round(lastX);e[5]=Math.round(height-1-lastY);e[6]=wx;e[7]=System.nanoTime();mw=(mw+1)%me.length;if(mw==mr)mr=(mr+1)%me.length;}
 private static synchronized void cursor(double x,double y){int mx=(int)Math.round(x-lastX),my=(int)Math.round(lastY-y);lastX=x;lastY=y;if(mouse){dx+=mx;dy+=my;mouseEvent(-1,false,mx,my,0);}}
 private static synchronized void button(int b,int action){if(!mouse||b<0||b>=buttons.length)return;buttons[b]=action!=GLFW_RELEASE;mouseEvent(b,buttons[b],0,0,0);}
 private static synchronized void wheel(double y){if(!mouse)return;wheel+=y*120;int n=(int)wheel;wheel-=n;scroll+=n;mouseEvent(-1,false,0,0,n);}
 public static synchronized long[] nextKey(){if(kr==kw)return null;long[]e=ke[kr].clone();kr=(kr+1)%ke.length;return e;}
 public static synchronized long[] nextMouse(){if(mr==mw)return null;long[]e=me[mr].clone();mr=(mr+1)%me.length;return e;}
 public static synchronized int keyEvents(){return (kw-kr+ke.length)%ke.length;}
 public static synchronized boolean keyDown(int k){return k>=0&&k<keys.length&&keys[k];}
 public static synchronized boolean buttonDown(int b){return b>=0&&b<buttons.length&&buttons[b];}
 public static synchronized int takeDX(){int x=dx;dx=0;return x;}public static synchronized int takeDY(){int y=dy;dy=0;return y;}public static synchronized int takeWheel(){int s=scroll;scroll=0;return s;}
 public static synchronized int mouseX(){int x=(int)Math.round(lastX);return clip&&!grabbed?Math.max(0,Math.min(width-1,x)):x;}
 public static synchronized int mouseY(){int y=(int)Math.round(height-1-lastY);return clip&&!grabbed?Math.max(0,Math.min(height-1,y)):y;}
 public static void mousePosition(int x,int y){requireWindow();glfwSetCursorPos(window,x,height-1-y);lastX=x;lastY=height-1-y;}
 public static void grabbed(boolean b){requireWindow();glfwSetInputMode(window,GLFW_CURSOR,b?GLFW_CURSOR_DISABLED:GLFW_CURSOR_NORMAL);grabbed=b;dx=dy=0;}
 public static boolean grabbed(){return grabbed;}public static void clip(boolean b){clip=b;}public static boolean clip(){return clip;}
 public static void repeat(boolean b){repeat=b;}public static boolean repeat(){return repeat;}
 public static boolean keyboard(){return keyboard;}public static boolean mouse(){return mouse;}
 public static synchronized void keyboard(boolean b){keyboard=b;kr=kw=0;java.util.Arrays.fill(keys,false);}
 public static synchronized void mouse(boolean b){mouse=b;mr=mw=0;dx=dy=scroll=0;java.util.Arrays.fill(buttons,false);}
 private static void requireWindow(){if(window==0)throw new IllegalStateException("Display has not been created");}
 public static long window(){return window;}public static int width(){return width;}public static int height(){return height;}
 public static void resize(int w,int h,boolean full){requireWindow();if(!supported(w,h))throw new IllegalArgumentException("Unsupported console display size");glfwSetWindowMonitor(window,full?glfwGetPrimaryMonitor():NULL,0,0,w,h,60);int[]x={0},y={0};glfwGetFramebufferSize(window,x,y);width=x[0];height=y[0];}
 public static boolean fullscreen(){return window!=0&&glfwGetWindowMonitor(window)!=NULL;}
 public static void title(String s){if(window!=0)glfwSetWindowTitle(window,s);}
 public static boolean closeRequested(){return window!=0&&glfwWindowShouldClose(window);}
 public static boolean active(){return window!=0&&glfwGetWindowAttrib(window,GLFW_FOCUSED)==GLFW_TRUE;}
 public static boolean visible(){return window!=0&&glfwGetWindowAttrib(window,GLFW_ICONIFIED)==GLFW_FALSE;}
 public static boolean dirty(){boolean b=dirty;dirty=false;return b;}
 public static boolean resized(){boolean b=resized;resized=false;return b;}
 public static void poll(){requireWindow();glfwPollEvents();}
 public static void swap(){requireWindow();glfwSwapBuffers(window);presentedFrames++;}
 public static long presentedFrames(){return presentedFrames;}
 public static void current(){requireWindow();glfwMakeContextCurrent(window);GL.createCapabilities();}
 public static boolean isCurrent(){return window!=0&&glfwGetCurrentContext()==window;}
 public static void release(){glfwMakeContextCurrent(NULL);GL.setCapabilities(null);}
 public static void interval(int i){requireWindow();glfwSwapInterval(i);}
 public static String clipboard(){if(window==0)return null;return glfwGetClipboardString(window);}
 public static void sync(int fps){if(fps<=0){nextFrame=0;return;}long now=System.nanoTime(),period=1_000_000_000L/fps;if(nextFrame==0||now-nextFrame>period*4)nextFrame=now;nextFrame+=period;for(long left;(left=nextFrame-System.nanoTime())>0;)LockSupport.parkNanos(left);}
 public static synchronized void destroy(){if(window==0)return;Callbacks.glfwFreeCallbacks(window);glfwDestroyWindow(window);window=0;GL.setCapabilities(null);keyCallback=null;charCallback=null;cursorCallback=null;buttonCallback=null;scrollCallback=null;sizeCallback=null;keyboard(false);mouse(false);grabbed=false;nextFrame=0;}
}
