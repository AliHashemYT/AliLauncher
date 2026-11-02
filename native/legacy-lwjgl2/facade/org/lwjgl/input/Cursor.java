package org.lwjgl.input;
import java.nio.IntBuffer;
import org.lwjgl.LWJGLException;
/** Native scanout has no OS cursor image plane. The existing GL cursor remains available. */
public final class Cursor {
 public static final int CURSOR_ONE_BIT_TRANSPARENCY=1,CURSOR_8_BIT_ALPHA=2,CURSOR_ANIMATION=4;
 public Cursor(int w,int h,int x,int y,int n,IntBuffer images,IntBuffer delays)throws LWJGLException{throw new LWJGLException("Custom native cursor images are not supported on PS4");}
 public static int getMinCursorSize(){return 0;}public static int getMaxCursorSize(){return 0;}public static int getCapabilities(){return 0;}public void destroy(){}
}
