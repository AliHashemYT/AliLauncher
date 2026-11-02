package org.ps4java.legacy.image;
public final class DataBufferInt extends DataBuffer {private final int[] data;DataBufferInt(int[] p){data=p;}public int[] getData(){return data;}public int getSize(){return data.length;}}
