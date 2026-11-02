package org.ps4java.legacy.image;
/** Headless nearest-neighbor image transfer with default Java2D SrcOver alpha semantics. */
public final class Graphics {
 private BufferedImage target;Graphics(BufferedImage image){target=image;}
 public void dispose(){target=null;}
 public boolean drawImage(Image source,int x,int y,ImageObserver observer){return drawImage(source,x,y,x+source.getWidth(),y+source.getHeight(),0,0,source.getWidth(),source.getHeight(),observer);}
 public boolean drawImage(Image source,int dx1,int dy1,int dx2,int dy2,int sx1,int sy1,int sx2,int sy2,ImageObserver observer){
  if(target==null)throw new IllegalStateException("Image graphics was disposed");if(!(source instanceof BufferedImage))throw new IllegalArgumentException("Unsupported image implementation");BufferedImage s=(BufferedImage)source;
  if(dx1==dx2||dy1==dy2||sx1==sx2||sy1==sy2)return true;int x0=Math.max(0,Math.min(dx1,dx2)),x1=Math.min(target.getWidth(),Math.max(dx1,dx2)),y0=Math.max(0,Math.min(dy1,dy2)),y1=Math.min(target.getHeight(),Math.max(dy1,dy2));
  int[] sourcePixels=s==target?s.pixels().clone():s.pixels();
  for(int y=y0;y<y1;y++){int sy=(int)Math.floor(sy1+(y+.5-dy1)/(dy2-dy1)*(sy2-sy1));if(sy<0||sy>=s.getHeight())continue;for(int x=x0;x<x1;x++){int sx=(int)Math.floor(sx1+(x+.5-dx1)/(dx2-dx1)*(sx2-sx1));if(sx<0||sx>=s.getWidth())continue;int src=sourcePixels[sy*s.getWidth()+sx];if(s.getType()==BufferedImage.TYPE_INT_RGB)src|=0xff000000;target.setRGB(x,y,over(src,target.getRGB(x,y)));}}
  return true;
 }
 private static int over(int s,int d){int sa=s>>>24;if(sa==255)return s;if(sa==0)return d;int da=d>>>24,inv=255-sa,a=sa+(da*inv+127)/255;if(a==0)return 0;int result=a<<24;for(int shift=16;shift>=0;shift-=8){int sc=s>>>shift&255,dc=d>>>shift&255,c=(sc*sa*255+dc*da*inv+a*127)/(a*255);result|=Math.min(255,c)<<shift;}return result;}
}
