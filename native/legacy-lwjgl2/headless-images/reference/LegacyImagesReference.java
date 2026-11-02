package org.ps4java.legacy;
import java.io.*;
import java.util.Arrays;
import org.ps4java.legacy.image.*;
public final class LegacyImagesReference {
 private static int checks;private static void check(boolean value,String why){checks++;if(!value)throw new AssertionError(why);}
 public static void main(String[]args)throws Exception{
  BufferedImage b=new BufferedImage(2,2,BufferedImage.TYPE_INT_ARGB);int[] input={0xffff0000,0x8000ff00,0xff0000ff,0x00ffffff};b.setRGB(0,0,2,2,input,0,2);ByteArrayOutputStream png=new ByteArrayOutputStream();check(ImageIO.write(b,"png",png),"Actual PNG encoder");byte[] encoded=png.toByteArray();check(encoded.length>30&&encoded[0]==(byte)137&&encoded[1]==80,"PNG signature");BufferedImage decoded=ImageIO.read(new ByteArrayInputStream(encoded));check(decoded.getWidth()==2&&decoded.getHeight()==2,"PNG dimensions");check(Arrays.equals(input,decoded.getRGB(0,0,2,2,null,0,2)),"Exact ARGB round trip including alpha");
  BufferedImage target=new BufferedImage(4,4,BufferedImage.TYPE_INT_ARGB);Graphics g=target.getGraphics();g.drawImage(b,0,0,4,4,0,0,2,2,null);check(target.getRGB(0,0)==0xffff0000&&target.getRGB(3,0)==0x8000ff00&&target.getRGB(0,3)==0xff0000ff,"Nearest-neighbor scaling");g.dispose();
  BufferedImage mirror=new BufferedImage(2,2,BufferedImage.TYPE_INT_ARGB);g=mirror.getGraphics();g.drawImage(b,0,0,2,2,2,0,0,2,null);g.dispose();check(mirror.getRGB(1,0)==0xffff0000&&mirror.getRGB(0,0)==0x8000ff00,"Mirrored skin rectangles");
  BufferedImage rgb=new BufferedImage(2,2,BufferedImage.TYPE_INT_RGB);rgb.setRGB(0,0,0xff0000ff);g=rgb.getGraphics();BufferedImage over=new BufferedImage(1,1,BufferedImage.TYPE_INT_ARGB);over.setRGB(0,0,0x80ff0000);g.drawImage(over,0,0,null);g.dispose();int mixed=rgb.getRGB(0,0);check(Math.abs((mixed>>16&255)-128)<=1&&Math.abs((mixed&255)-127)<=1&&(mixed>>>24)==255,"SrcOver alpha over opaque RGB");
  int[] data=((DataBufferInt)rgb.getRaster().getDataBuffer()).getData();data[3]=0xff123456;check(rgb.getRGB(1,1)==0xff123456,"Raster shares the actual integer storage");
  int[] flipped=new int[4];b.getRGB(0,0,2,2,flipped,2,-2);check(flipped[0]==input[2]&&flipped[2]==input[0],"Negative bulk scanline stride");
  try{ImageIO.read(new ByteArrayInputStream(new byte[]{1,2,3}));throw new AssertionError("Malformed accepted");}catch(IOException expected){checks++;}
  try{new BufferedImage(Integer.MAX_VALUE,2,2);throw new AssertionError("Overflow accepted");}catch(IllegalArgumentException expected){checks++;}
  try{ImageIO.write(b,"png",new OutputStream(){public void write(int v)throws IOException{throw new IOException("Expected sink failure");}public void write(byte[]v,int o,int n)throws IOException{throw new IOException("Expected sink failure");}});throw new AssertionError("Sink failure ignored");}catch(IOException expected){check(expected.getMessage().equals("Expected sink failure"),"Native callback preserves IO failure");}
  check(!ImageIO.write(b,"unsupported-format",new ByteArrayOutputStream()),"Unimplemented formats report false");
  System.out.println("ORBIS_LEGACY_IMAGES_REFERENCE_PASS checks="+checks+" actualNativeSTB=true awtNativeUsed=false physicalPS4=false");
 }
}
