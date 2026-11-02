package org.ps4java.legacy;
import org.ps4java.legacy.headless.Dimension;
import java.io.*;
import java.nio.*;
import org.lwjgl.stb.STBImage;

/** Texture dimensions from the same linked STB decoder used by the legacy texture adapter. */
public final class LegacyOptiFineImages {
 private LegacyOptiFineImages(){}
 public static Object scale(Object source,int width)throws ReflectiveOperationException {
  Class<?> type=source.getClass();int sw=(Integer)type.getMethod("getWidth").invoke(source),sh=(Integer)type.getMethod("getHeight").invoke(source),height=Math.toIntExact((long)sh*width/sw);
  try{ImageCodec.dimensions(width,height);}catch(IOException e){throw new IllegalArgumentException(e);}
  int[] input=(int[])type.getMethod("getRGB",int.class,int.class,int.class,int.class,int[].class,int.class,int.class).invoke(source,0,0,sw,sh,null,0,sw),output=new int[width*height];
  boolean nearest=width>=sw&&width%sw==0;
  for(int y=0;y<height;y++)for(int x=0;x<width;x++){
   if(nearest){output[y*width+x]=input[Math.min(sh-1,y*sh/height)*sw+Math.min(sw-1,x*sw/width)];continue;}
   double px=(x+.5)*sw/width-.5,py=(y+.5)*sh/height-.5;int ix=(int)Math.floor(px),iy=(int)Math.floor(py);double fx=px-ix,fy=py-iy;double alpha=0,red=0,green=0,blue=0;
   for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){int c=input[Math.max(0,Math.min(sh-1,iy+dy))*sw+Math.max(0,Math.min(sw-1,ix+dx))];double weight=(dx==0?1-fx:fx)*(dy==0?1-fy:fy),a=(c>>>24)*weight;alpha+=a;red+=(c>>>16&255)*a;green+=(c>>>8&255)*a;blue+=(c&255)*a;}
   output[y*width+x]=alpha==0?0:(int)Math.round(alpha)<<24|(int)Math.round(red/alpha)<<16|(int)Math.round(green/alpha)<<8|(int)Math.round(blue/alpha);
  }
  Object result=type.getConstructor(int.class,int.class,int.class).newInstance(width,height,2);type.getMethod("setRGB",int.class,int.class,int.class,int.class,int[].class,int.class,int.class).invoke(result,0,0,width,height,output,0,width);return result;
 }
 public static Object texture(String name,Object source)throws ReflectiveOperationException {
  Class<?> type=source.getClass();int w=(Integer)type.getMethod("getWidth").invoke(source),h=(Integer)type.getMethod("getHeight").invoke(source);
  if(!(name.startsWith("/mob/zombie")||name.startsWith("/mob/pigzombie"))||w!=h*2)return source;
  Object result=type.getConstructor(int.class,int.class,int.class).newInstance(w,h*2,2);int[] pixels=(int[])type.getMethod("getRGB",int.class,int.class,int.class,int.class,int[].class,int.class,int.class).invoke(source,0,0,w,h,null,0,w);type.getMethod("setRGB",int.class,int.class,int.class,int.class,int[].class,int.class,int.class).invoke(result,0,0,w,h,pixels,0,w);return result;
 }
 public static Dimension size(InputStream input,String suffix)throws IOException {
  if(input==null)return null;
  byte[] bytes=input.readNBytes(ImageCodec.MAX_BYTES+1);if(bytes.length==0||bytes.length>ImageCodec.MAX_BYTES)throw new IOException("OptiFine texture size limit");
  ByteBuffer encoded=ByteBuffer.allocateDirect(bytes.length);encoded.put(bytes).flip();
  IntBuffer w=ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder()).asIntBuffer(),h=ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder()).asIntBuffer(),c=ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder()).asIntBuffer();
  if(!STBImage.stbi_info_from_memory(encoded,w,h,c))return null;
  ImageCodec.dimensions(w.get(0),h.get(0));return new Dimension(w.get(0),h.get(0));
 }
}
