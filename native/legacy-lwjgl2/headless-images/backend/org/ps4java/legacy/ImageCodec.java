package org.ps4java.legacy;
import java.io.*;
import java.nio.*;
import org.lwjgl.stb.*;
import org.lwjgl.system.MemoryUtil;
/** Actual STB3 image codec using the already linked PS4 STB implementation. */
public final class ImageCodec {
 public static final int MAX_PIXELS=16777216,MAX_BYTES=67108864;
 private ImageCodec(){}
 public static int[] decode(byte[] bytes)throws IOException{
  if(bytes.length==0||bytes.length>MAX_BYTES)throw new IOException("Image encoded size is outside the supported bound");ByteBuffer encoded=ByteBuffer.allocateDirect(bytes.length);encoded.put(bytes).flip();IntBuffer x=directInt(),y=directInt(),c=directInt();
  if(!STBImage.stbi_info_from_memory(encoded,x,y,c))throw new IOException("Unsupported or malformed image: "+STBImage.stbi_failure_reason());int w=x.get(0),h=y.get(0);dimensions(w,h);ByteBuffer rgba=STBImage.stbi_load_from_memory(encoded,x,y,c,4);if(rgba==null)throw new IOException("Image decoding failed: "+STBImage.stbi_failure_reason());
  try{if(x.get(0)!=w||y.get(0)!=h)throw new IOException("Image dimensions changed during decoding");int[] out=new int[w*h+2];out[0]=w;out[1]=h;for(int i=0;i<w*h;i++){int p=i*4;out[i+2]=(rgba.get(p+3)&255)<<24|(rgba.get(p)&255)<<16|(rgba.get(p+1)&255)<<8|(rgba.get(p+2)&255);}return out;}finally{STBImage.stbi_image_free(rgba);}
 }
 public static void png(int w,int h,int[] argb,OutputStream output)throws IOException{
  dimensions(w,h);if(argb.length!=(long)w*h)throw new IOException("Image pixel count mismatch");ByteBuffer rgba=ByteBuffer.allocateDirect(w*h*4);for(int v:argb)rgba.put((byte)(v>>>16)).put((byte)(v>>>8)).put((byte)v).put((byte)(v>>>24));rgba.flip();final IOException[] failure={null};
  try(STBIWriteCallback callback=STBIWriteCallback.create((context,data,size)->{if(failure[0]!=null)return;try{ByteBuffer source=MemoryUtil.memByteBuffer(data,size);byte[] block=new byte[Math.min(8192,size)];while(source.hasRemaining()){int n=Math.min(source.remaining(),block.length);source.get(block,0,n);output.write(block,0,n);}}catch(IOException e){failure[0]=e;}})){
   boolean ok=STBImageWrite.stbi_write_png_to_func(callback,0,w,h,4,rgba,w*4);if(failure[0]!=null)throw failure[0];if(!ok)throw new IOException("STB PNG encoding failed");
  }
 }
 public static void dimensions(int w,int h)throws IOException{if(w<1||h<1||w>16384||h>16384||(long)w*h>MAX_PIXELS)throw new IOException("Image dimensions exceed the verified image adapter limit: "+w+"x"+h);}
 private static IntBuffer directInt(){return ByteBuffer.allocateDirect(4).order(ByteOrder.nativeOrder()).asIntBuffer();}
}
