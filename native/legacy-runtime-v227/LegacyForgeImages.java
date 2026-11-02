package org.ps4java.legacy;
import org.ps4java.legacy.image.BufferedImage;
/** Exact Forge white-texture operation; does not advertise desktop Graphics2D support. */
public final class LegacyForgeImages {
 private LegacyForgeImages(){}
 public static void white(BufferedImage image){
  if(image.getWidth()!=16||image.getHeight()!=16)throw new IllegalArgumentException("Unexpected Forge white texture");
  int[] pixels=new int[256];java.util.Arrays.fill(pixels,0xffffffff);image.setRGB(0,0,16,16,pixels,0,16);
 }
}
