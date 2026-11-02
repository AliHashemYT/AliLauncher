package org.ps4java.legacy.reference;
import java.lang.reflect.*;
import java.util.*;
import org.ps4java.legacy.*;
/** Private host-only integration: authentic Forge, OptiFine and Joypad, isolated owned-local cache. */
public final class ForgeWorldReference {
 private static void task(Class<?> mc,Object game,Runnable r)throws Exception{mc.getMethod("func_152344_a",Runnable.class).invoke(game,r);}
 private static void check(boolean value,String text){if(!value)throw new AssertionError(text);}
 private static void virtual(ClassLoader loader)throws Exception{
  Class<?> key=Class.forName("org.lwjgl.input.Keyboard",true,loader),vkey=Class.forName("com.shiny.joypadmod.lwjglVirtualInput.VirtualKeyboard",true,loader);
  vkey.getMethod("create").invoke(null);vkey.getMethod("pressKey",int.class).invoke(null,32);check((boolean)key.getMethod("isKeyDown",int.class).invoke(null,32),"Actual Joypad key hold absent");
  check((boolean)key.getMethod("next").invoke(null),"Actual Joypad key event absent");check((int)key.getMethod("getEventKey").invoke(null)==32,"Wrong Joypad key");
  vkey.getMethod("releaseKey",int.class,boolean.class).invoke(null,32,true);check(!(boolean)key.getMethod("isKeyDown",int.class).invoke(null,32),"Joypad key stuck");while((boolean)key.getMethod("next").invoke(null)){}
  Class<?> mouse=Class.forName("org.lwjgl.input.Mouse",true,loader),vm=Class.forName("com.shiny.joypadmod.lwjglVirtualInput.VirtualMouse",true,loader);
  vm.getMethod("create").invoke(null);vm.getMethod("setXY",int.class,int.class).invoke(null,350,230);
  check((int)mouse.getMethod("getX").invoke(null)==350&&(int)mouse.getMethod("getY").invoke(null)==230,"Joypad cursor position lost");
  vm.getMethod("holdMouseButton",int.class,boolean.class).invoke(null,0,true);check((boolean)mouse.getMethod("isButtonDown",int.class).invoke(null,0),"Joypad mouse hold absent");
  vm.getMethod("unpressAllButtons").invoke(null);check(!(boolean)mouse.getMethod("isButtonDown",int.class).invoke(null,0),"Joypad mouse stuck");
  vm.getMethod("moveMouse",int.class,int.class).invoke(null,4,-3);check((int)mouse.getMethod("getDX").invoke(null)==4&&(int)mouse.getMethod("getDY").invoke(null)==-3,"Joypad camera deltas lost");while((boolean)mouse.getMethod("next").invoke(null)){}
  System.out.println("FORGE_REFERENCE genuine_Joypad_virtual_key_mouse_events_hold_release_cursor_camera_PASS");
 }
 private static void enter(ClassLoader loader,Class<?> mc,Object game,boolean fresh)throws Exception{
  Class<?> settings=Class.forName("net.minecraft.world.WorldSettings",true,loader);Object value=null;
  if(fresh){Class<?> kind=Class.forName("net.minecraft.world.WorldSettings$GameType",true,loader),worldType=Class.forName("net.minecraft.world.WorldType",true,loader);Object survival=Enum.valueOf((Class)kind,"SURVIVAL");value=settings.getConstructor(long.class,kind,boolean.class,boolean.class,worldType).newInstance(189223L,survival,true,false,worldType.getField("field_77137_b").get(null));}
  System.out.println("FORGE_REFERENCE original_launchIntegratedServer fresh="+fresh);mc.getMethod("func_71371_a",String.class,String.class,settings).invoke(game,"LegacyControllerReference","Legacy Controller Reference",value);
 }
 public static void observe(LegacyLoader parent)throws Exception{
  ClassLoader loader=null;Class<?> mc=null;Object game=null;int stage=0,entries=0;long start=System.nanoTime(),then=start;boolean failure=false;
  while(System.nanoTime()-start<160_000_000_000L){Thread.sleep(100);if(LegacyPlatform.presentedFrames()<2)continue;
   if(loader==null){loader=(ClassLoader)Class.forName("net.minecraft.launchwrapper.Launch",false,parent).getField("classLoader").get(null);if(loader==null)continue;mc=Class.forName("net.minecraft.client.Minecraft",false,loader);Field f=mc.getDeclaredField("field_71432_P");f.setAccessible(true);game=f.get(null);if(game==null){loader=null;continue;}}
   Object screen=mc.getField("field_71462_r").get(game),world=mc.getField("field_71441_e").get(game),player=mc.getField("field_71439_g").get(game);boolean menu=screen!=null&&screen.getClass().getName().equals("net.minecraft.client.gui.GuiMainMenu");
   final ClassLoader l=loader;final Class<?> c=mc;final Object g=game;
   if(stage==0&&menu){stage=1;System.out.println("FORGE_REFERENCE ACTUAL_TITLE");task(mc,game,()->{try{
    check("OptiFine_1.8.9_HD_U_M5".equals(Class.forName("Config",true,l).getField("VERSION").get(null)),"M5 absent");Class<?> fml=Class.forName("net.minecraftforge.fml.common.Loader",true,l);check((boolean)fml.getMethod("isModLoaded",String.class).invoke(null,"JoypadSplitscreenMod"),"Genuine Joypad absent");
    if(Boolean.getBoolean("reference.orbisNaming")){Class<?> api=Class.forName("javax.naming.spi.InitialContextFactoryBuilder",true,l);check(api.getClassLoader()==ClassLoader.getPlatformClassLoader(),"JNDI not using real Orbis platform assignment");System.out.println("FORGE_REFERENCE ORBIS_PLATFORM_JNDI_CONFIRMED");}
    if(Boolean.getBoolean("reference.activeController")){Class<?> settings=Class.forName("com.shiny.joypadmod.ControllerSettings",true,l);Field enabled=settings.getDeclaredField("inputEnabled");enabled.setAccessible(true);check(enabled.getBoolean(null)&&settings.getField("joyNo").getInt(null)==0,"Genuine Joypad controller not active");System.out.println("FORGE_REFERENCE GENUINE_JOYPAD_ACTIVE synthetic_native_boundary=true");}
    virtual(l);enter(l,c,g,true);
   }catch(Exception e){throw new RuntimeException(e);}});}
   if((stage==1||stage==4)&&world!=null&&player!=null){entries++;stage=stage==1?2:5;then=System.nanoTime();System.out.println("FORGE_REFERENCE ACTUAL_WORLD entries="+entries+" elapsedMs="+((then-start)/1000000));}
   if((stage==2||stage==5)&&System.nanoTime()-then>4_000_000_000L){stage=stage==2?3:6;task(mc,game,()->{try{Class<?> gui=Class.forName("net.minecraft.client.gui.GuiScreen",true,l),pause=Class.forName("net.minecraft.client.gui.GuiIngameMenu",true,l);Object p=pause.getConstructor().newInstance();c.getMethod("func_147108_a",gui).invoke(g,p);Field list=gui.getDeclaredField("field_146292_n");list.setAccessible(true);Class<?> button=Class.forName("net.minecraft.client.gui.GuiButton",true,l);Method action=pause.getDeclaredMethod("func_146284_a",button);action.setAccessible(true);for(Object b:(List<?>)list.get(p))if(button.getField("field_146127_k").getInt(b)==1){System.out.println("FORGE_REFERENCE SAVE_QUIT_BEGIN");action.invoke(p,b);System.out.println("FORGE_REFERENCE SAVE_QUIT_RETURNED");return;}throw new AssertionError("Pause quit missing");}catch(Exception e){throw new RuntimeException(e);}});}
   if(stage==3&&menu&&world==null){stage=4;task(mc,game,()->{try{enter(l,c,g,false);}catch(Exception e){throw new RuntimeException(e);}});}
   if(stage==6&&menu&&world==null){System.out.println("FORGE_REFERENCE TWO_WORLD_ENTRIES_SAVE_RELOAD_JOYPAD_OPTIFINE_PASS");mc.getMethod("func_71400_g").invoke(game);return;}
  }
  throw new AssertionError("Forge world reference timed out at stage "+stage);
 }
}
