package org.ps4java.legacy;
import java.nio.*;
import static org.lwjgl.opengl.GL11.*;
import static org.lwjgl.opengl.GL15.*;
/** Genuine fixed-function GL readback; a missing capability is a failure, not an advertised pass. */
public final class LegacyCompatibilityProbe {
 private LegacyCompatibilityProbe(){}
 public static void main(String[]args){System.setProperty("ps4java.legacy.hidden","true");run();}
 public static void run(){
  int texture=0,list=0,vbo=0;long begin=System.nanoTime();
  try{
   LegacyPlatform.create(1280,720,"OrbisCraft legacy graphics validation",8,24,8,0,false);
   int mask=glGetInteger(0x9126);if((mask&2)==0)throw new IllegalStateException("Actual OpenGL context lacks compatibility profile: mask="+mask);
   glViewport(0,0,LegacyPlatform.width(),LegacyPlatform.height());glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
   glMatrixMode(GL_PROJECTION);glLoadIdentity();glOrtho(0,1,0,1,-1,1);glMatrixMode(GL_MODELVIEW);glLoadIdentity();glDisable(GL_DEPTH_TEST);glDisable(GL_LIGHTING);glDisable(GL_CULL_FACE);glDisable(GL_BLEND);
   glEnable(GL_ALPHA_TEST);glAlphaFunc(GL_GREATER,.5f);glEnable(GL_TEXTURE_2D);glColor4f(1,1,1,1);
   ByteBuffer pixels=ByteBuffer.allocateDirect(16).order(ByteOrder.nativeOrder());
   pixels.put(new byte[]{(byte)255,0,0,(byte)255,0,(byte)255,0,(byte)255,0,0,(byte)255,(byte)255,(byte)255,(byte)255,(byte)255,(byte)255}).flip();
   texture=glGenTextures();glBindTexture(GL_TEXTURE_2D,texture);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,2,2,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
   list=glGenLists(1);if(list==0)throw new IllegalStateException("No GL display-list allocation");glNewList(list,GL_COMPILE);glBegin(GL_QUADS);glTexCoord2f(0,0);glVertex2f(0,0);glTexCoord2f(1,0);glVertex2f(1,0);glTexCoord2f(1,1);glVertex2f(1,1);glTexCoord2f(0,1);glVertex2f(0,1);glEnd();glEndList();glCallList(list);
   check(1,1,255,0,0);check(LegacyPlatform.width()-2,1,0,255,0);check(1,LegacyPlatform.height()-2,0,0,255);check(LegacyPlatform.width()-2,LegacyPlatform.height()-2,255,255,255);
   // The 1.8.9 renderer mixes fixed-function vertex arrays with buffer objects.
   glDisable(GL_TEXTURE_2D);glDisable(GL_ALPHA_TEST);glClear(GL_COLOR_BUFFER_BIT);glColor3f(1,0,1);
   FloatBuffer vertices=ByteBuffer.allocateDirect(6*4).order(ByteOrder.nativeOrder()).asFloatBuffer();vertices.put(new float[]{0,0,1,0,0,1}).flip();vbo=glGenBuffers();glBindBuffer(GL_ARRAY_BUFFER,vbo);glBufferData(GL_ARRAY_BUFFER,vertices,GL_STATIC_DRAW);glEnableClientState(GL_VERTEX_ARRAY);glVertexPointer(2,GL_FLOAT,0,0L);glDrawArrays(GL_TRIANGLES,0,3);glDisableClientState(GL_VERTEX_ARRAY);glBindBuffer(GL_ARRAY_BUFFER,0);check(1,1,255,0,255);
   int error=glGetError();if(error!=GL_NO_ERROR)throw new IllegalStateException("Fixed-function OpenGL error "+error);
   LegacyPlatform.swap();LegacyPlatform.poll();
   System.out.println("ORBIS_LEGACY_FIXED_FUNCTION_PASS matrix=true alpha=true texture=true displayList=true vboClientArray=true pixelSamples=5 elapsedMs="+((System.nanoTime()-begin)/1_000_000));
  }finally{if(LegacyPlatform.isCurrent()){if(vbo!=0)glDeleteBuffers(vbo);if(list!=0)glDeleteLists(list,1);if(texture!=0)glDeleteTextures(texture);}LegacyPlatform.destroy();}
 }
 private static void check(int x,int y,int r,int g,int b){ByteBuffer pixel=ByteBuffer.allocateDirect(4);glReadPixels(x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);int[] actual={pixel.get(0)&255,pixel.get(1)&255,pixel.get(2)&255};int[] expected={r,g,b};for(int i=0;i<3;i++)if(Math.abs(actual[i]-expected[i])>4)throw new IllegalStateException("Fixed-function readback mismatch x="+x+" y="+y+" actual="+java.util.Arrays.toString(actual)+" expected="+java.util.Arrays.toString(expected));}
}
