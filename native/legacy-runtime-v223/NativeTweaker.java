package org.ps4java.legacyforge;
import java.io.File;
import java.util.List;
import net.minecraft.launchwrapper.*;
/** A platform image-type adapter, not a gameplay or controller mod. */
public final class NativeTweaker implements ITweaker {
 private LaunchClassLoader loader;
 public void acceptOptions(List<String>a,File g,File assets,String p){}
 public void injectIntoClassLoader(LaunchClassLoader l){loader=l;l.addClassLoaderExclusion("org.ps4java.legacy.");l.registerTransformer("org.ps4java.legacyforge.NativeTransformer");}
 public String getLaunchTarget(){return "net.minecraft.client.main.Main";}
 public String[]getLaunchArguments(){loader.registerTransformer("org.ps4java.legacyforge.NativeFinalTransformer");return new String[0];}
}
