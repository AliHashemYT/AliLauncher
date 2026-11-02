package org.ps4java.legacy.image;
import org.ps4java.legacy.ImageCodec;
public final class BufferedImage extends Image implements RenderedImage {
 public static final int TYPE_CUSTOM=0,TYPE_INT_RGB=1,TYPE_INT_ARGB=2;
 private final int width,height,type;private final int[] data;
 public BufferedImage(int width,int height,int type){try{ImageCodec.dimensions(width,height);}catch(java.io.IOException e){throw new IllegalArgumentException(e.getMessage(),e);}if(type!=TYPE_INT_RGB&&type!=TYPE_INT_ARGB)throw new IllegalArgumentException("Unsupported legacy image type "+type);this.width=width;this.height=height;this.type=type;data=new int[width*height];if(type==TYPE_INT_RGB)java.util.Arrays.fill(data,0xff000000);}
 public int getWidth(){return width;}public int getHeight(){return height;}public int getType(){return type;}public Graphics getGraphics(){return new Graphics(this);}public WritableRaster getRaster(){return new WritableRaster(data);}
 public int getRGB(int x,int y){range(x,y,1,1);int c=data[y*width+x];return type==TYPE_INT_RGB?c|0xff000000:c;}
 public void setRGB(int x,int y,int value){range(x,y,1,1);data[y*width+x]=type==TYPE_INT_RGB?value|0xff000000:value;}
 public int[] getRGB(int x,int y,int w,int h,int[] out,int offset,int stride){range(x,y,w,h);if(out==null){if(stride<0)throw new IllegalArgumentException("Negative stride requires a supplied array");out=new int[Math.max(0,offset+(h==0?0:(h-1)*stride+w))];}array(out,offset,stride,w,h);for(int row=0;row<h;row++)for(int col=0;col<w;col++)out[offset+row*stride+col]=getRGB(x+col,y+row);return out;}
 public void setRGB(int x,int y,int w,int h,int[] input,int offset,int stride){range(x,y,w,h);array(input,offset,stride,w,h);for(int row=0;row<h;row++)for(int col=0;col<w;col++)setRGB(x+col,y+row,input[offset+row*stride+col]);}
 int[] pixels(){return data;}
 private void range(int x,int y,int w,int h){if(x<0||y<0||w<0||h<0||(long)x+w>width||(long)y+h>height)throw new ArrayIndexOutOfBoundsException("Image rectangle outside raster");}
 private static void array(int[] a,int offset,int stride,int w,int h){if(a==null)throw new NullPointerException("pixels");if(h==0||w==0)return;long last=(long)offset+(h-1L)*stride,min=Math.min(offset,last),max=Math.max(offset,last)+w;if(min<0||max>a.length)throw new ArrayIndexOutOfBoundsException("Image scanline array outside bounds");}
}
