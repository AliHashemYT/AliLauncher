package org.ps4java.legacy.image;
public abstract class Image {
 public abstract int getWidth();public abstract int getHeight();
 public int getWidth(ImageObserver observer){return getWidth();}public int getHeight(ImageObserver observer){return getHeight();}
 public abstract Graphics getGraphics();public void flush(){}
}
