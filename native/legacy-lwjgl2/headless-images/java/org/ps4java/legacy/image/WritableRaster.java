package org.ps4java.legacy.image;
public final class WritableRaster {private final DataBufferInt data;WritableRaster(int[] p){data=new DataBufferInt(p);}public DataBuffer getDataBuffer(){return data;}}
