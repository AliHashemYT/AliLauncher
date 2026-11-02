package org.ps4java.legacyforge;
import net.minecraft.launchwrapper.IClassTransformer;
public final class NativeTransformer implements IClassTransformer {
 public byte[]transform(String n,String t,byte[]b){return b==null?null:org.ps4java.legacy.LegacyForgePatches.transform(t,b);}
}
