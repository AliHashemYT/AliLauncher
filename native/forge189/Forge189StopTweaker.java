package org.ps4java.forge189;

import java.io.File;
import java.util.*;
import net.minecraft.launchwrapper.*;

/** PC reference only. Chooses a non-game target after the complete upstream Forge tweak chain. */
public final class Forge189StopTweaker implements ITweaker {
    public void acceptOptions(List<String> args,File game,File assets,String profile){}
    public void injectIntoClassLoader(LaunchClassLoader loader){loader.addClassLoaderExclusion("org.ps4java.legacy.");}
    public String getLaunchTarget(){return Target.class.getName();}
    public String[] getLaunchArguments(){return new String[0];}
    public static final class Target {
        public static void main(String[] args)throws Exception{
            java.lang.reflect.Field field=LaunchClassLoader.class.getDeclaredField("transformers");field.setAccessible(true);
            List<?> actual=(List<?>)field.get(Launch.classLoader);List<String> names=new ArrayList<>();for(Object t:actual)names.add(t.getClass().getName());
            System.out.println("FORGE189_PREFLIGHT REGISTERED_TRANSFORMERS "+String.join(",",names));
            for(String expected:List.of("PatchingTransformer","DeobfuscationTransformer","ModAccessTransformer","ItemStackTransformer"))if(names.stream().noneMatch(n->n.endsWith("."+expected)))throw new IllegalStateException("Forge transformer missing: "+expected);
            Class.forName("net.minecraft.client.main.Main",false,Launch.classLoader);
            System.out.println("FORGE189_PREFLIGHT ALL_CASCADING_TWEAKERS_AND_MINECRAFT_ENTRY_TRANSFORM_PASS_NO_GAME_EXECUTION");
            System.out.println("FORGE189_PREFLIGHT STOPPED_BEFORE_MINECRAFT_MAIN_PHYSICAL_PS4_UNVERIFIED");
        }
    }
}
