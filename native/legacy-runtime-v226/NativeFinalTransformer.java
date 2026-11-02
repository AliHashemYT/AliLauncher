package org.ps4java.legacyforge;
import net.minecraft.launchwrapper.IClassTransformer;
/** Register after OptiFine's cascading tweaker so replacement classes retain the same image ABI. */
public final class NativeFinalTransformer implements IClassTransformer {
 public byte[]transform(String n,String t,byte[]b){return b==null?null:org.ps4java.legacy.LegacyClassMapping.transformForgeTypes(b);}
}
