package org.ps4java.legacy.image;
import java.io.*;
import org.ps4java.legacy.ImageCodec;
/** PNG and texture image I/O backed by the genuine native STB codec; no AWT initialization. */
public final class ImageIO {
 private ImageIO(){}public static void setUseCache(boolean cache){} // Images are decoded in memory and never use ImageIO disk caches.
 public static BufferedImage read(File file)throws IOException{try(InputStream in=new FileInputStream(file)){return read(in);}}
 public static BufferedImage read(InputStream input)throws IOException{if(input==null)throw new IllegalArgumentException("input == null");ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] block=new byte[8192];for(int n;(n=input.read(block))!=-1;){if(n==0)continue;if((long)out.size()+n>ImageCodec.MAX_BYTES)throw new IOException("Image encoded size exceeds supported limit");out.write(block,0,n);}int[] decoded=ImageCodec.decode(out.toByteArray());BufferedImage image=new BufferedImage(decoded[0],decoded[1],BufferedImage.TYPE_INT_ARGB);System.arraycopy(decoded,2,image.pixels(),0,image.pixels().length);return image;}
 public static boolean write(RenderedImage image,String format,File file)throws IOException{if(!png(format))return false;try(OutputStream out=new FileOutputStream(file)){return write(image,format,out);}}
 public static boolean write(RenderedImage image,String format,OutputStream output)throws IOException{if(!png(format))return false;if(!(image instanceof BufferedImage))throw new IllegalArgumentException("Unsupported rendered image");BufferedImage b=(BufferedImage)image;int[] pixels=b.pixels();if(b.getType()==BufferedImage.TYPE_INT_RGB){pixels=pixels.clone();for(int i=0;i<pixels.length;i++)pixels[i]|=0xff000000;}ImageCodec.png(b.getWidth(),b.getHeight(),pixels,output);return true;}
 private static boolean png(String format){if(format==null)throw new IllegalArgumentException("format == null");return format.equalsIgnoreCase("png");}
}
