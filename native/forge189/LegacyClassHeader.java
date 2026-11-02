package org.ps4java.legacy;

/** Parent-loaded ASM9 header reader for Forge's legacy superclass-name metadata only. */
public final class LegacyClassHeader {
    private final org.objectweb.asm.ClassReader reader;
    public LegacyClassHeader(byte[] bytes){reader=new org.objectweb.asm.ClassReader(bytes);}
    public String getSuperName(){return reader.getSuperName();}
    public String[] getInterfaces(){return reader.getInterfaces();}
}
