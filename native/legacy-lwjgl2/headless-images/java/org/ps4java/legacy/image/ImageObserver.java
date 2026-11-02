package org.ps4java.legacy.image;
public interface ImageObserver {int WIDTH=1,HEIGHT=2,PROPERTIES=4,SOMEBITS=8,FRAMEBITS=16,ALLBITS=32,ERROR=64,ABORT=128;boolean imageUpdate(Image image,int flags,int x,int y,int width,int height);}
