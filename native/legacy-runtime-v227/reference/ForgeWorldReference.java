package org.ps4java.legacy.reference;
import java.lang.reflect.*;
import java.util.*;
import org.ps4java.legacy.*;
/** Private host-only integration: authentic Forge, OptiFine and Joypad, isolated owned-local cache. */
public final class ForgeWorldReference {
 private static void task(Class<?> mc,Object game,Runnable r)throws Exception{mc.getMethod("func_152344_a",Runnable.class).invoke(game,r);}
 private static volatile boolean assertionFailed,ownerStopCompleted;
 private static volatile int completedInputSteps;private static volatile long nextInputFrame;
 private static void check(boolean value,String text){if(!value){assertionFailed=true;System.err.println("FORGE_REFERENCE_ASSERTION_FAILED "+text);throw new AssertionError(text);}}
 private static void calibration(ClassLoader l,Class<?> mc,Object game)throws Exception{
  Class<?> gui=Class.forName("net.minecraft.client.gui.GuiScreen",true,l),menuType=Class.forName("com.shiny.joypadmod.minecraftExtensions.JoypadCalibrationMenu",true,l),button=Class.forName("net.minecraft.client.gui.GuiButton",true,l);
  Object original=mc.getField("field_71462_r").get(game),menu=menuType.getConstructor(gui,int.class).newInstance(original,0);mc.getMethod("func_147108_a",gui).invoke(game,menu);
  Field f=menuType.getDeclaredField("calibrationList");f.setAccessible(true);Object list=f.get(menu);Method action=list.getClass().getMethod("actionPerformed",button);
  Class<?> controllers=Class.forName("org.lwjgl.input.Controllers",true,l);Object pad=controllers.getMethod("getController",int.class).invoke(null,0);Class<?> padType=Class.forName("org.lwjgl.input.Controller",true,l);
  for(int axis=0;axis<6;axis++){
   LegacyGamepad.axes[axis]=axis==5?-1:1;
   action.invoke(list,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(axis,0,0,"Auto"));
   check(Math.abs((float)padType.getMethod("getDeadZone",int.class).invoke(pad,axis)-1.15f)<.0001,"Held-axis calibration incorrect");
   action.invoke(list,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(200+axis,0,0,"Clear"));
   action.invoke(list,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(100+axis,0,0,"Decrease"));
   check((float)padType.getMethod("getDeadZone",int.class).invoke(pad,axis)<0,"Decrement below zero not preserved");
   action.invoke(list,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(300+axis,0,0,"Increase"));
   LegacyGamepad.axes[axis]=0;action.invoke(list,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(axis,0,0,"Auto at rest"));
  }
  Method menuAction=menuType.getDeclaredMethod("func_146284_a",button);menuAction.setAccessible(true);
  menuAction.invoke(menu,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(400,0,0,"Save"));
  menuAction.invoke(menu,button.getConstructor(int.class,int.class,int.class,String.class).newInstance(500,0,0,"Done"));
  check(mc.getField("field_71462_r").get(game)==original,"Calibration did not return to parent");
  System.out.println("FORGE_REFERENCE REAL_CALIBRATION_UI all_six_axes_held_rest_clear_decrease_increase_save_close_PASS");
 }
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
 private static void tickIndex(ClassLoader l,Object server)throws Exception{
  Class<?> base=Class.forName("net.minecraft.server.MinecraftServer",true,l);Object world=((Object[])base.getField("field_71305_c").get(server))[0];Class<?> w=Class.forName("net.minecraft.world.WorldServer",true,l);Field ticks=w.getDeclaredField("field_73065_O"),active=w.getDeclaredField("field_94579_S");ticks.setAccessible(true);active.setAccessible(true);
  Object indexed=ticks.get(world);check(indexed instanceof LegacyTickIndex,"Actual world is not using indexed scheduled tick set");Class<?> box=Class.forName("net.minecraft.world.gen.structure.StructureBoundingBox",true,l);Method query=w.getMethod("func_175712_a",box,boolean.class);
  Class<?> entry=Class.forName("net.minecraft.world.NextTickListEntry",true,l);Field position=entry.getField("field_180282_a");Class<?> pos=Class.forName("net.minecraft.util.BlockPos",true,l);Method px=pos.getMethod("func_177958_n"),pz=pos.getMethod("func_177952_p");int tested=0,total=0;
  for(int x=-256;x<=512;x+=128)for(int z=-256;z<=512;z+=128){ArrayList<Object> expected=new ArrayList<>();for(Collection<?> set:List.of((Collection<?>)indexed,(Collection<?>)active.get(world)))for(Object e:set){Object p=position.get(e);int a=(int)px.invoke(p),b=(int)pz.invoke(p);if(a>=x&&a<x+130&&b>=z&&b<z+130)expected.add(e);}
   Object bounds=box.getConstructor(int.class,int.class,int.class,int.class,int.class,int.class).newInstance(x,0,z,x+130,256,z+130);Object actual=query.invoke(world,bounds,false);check(expected.equals(actual==null?Collections.emptyList():actual),"Actual world scheduled save-query order/content differs");tested++;total+=expected.size();
  }
  check(total>0,"Scheduled tick integration did not exercise any entries");System.out.println("FORGE_REFERENCE ACTUAL_WORLD_TICK_INDEX_QUERY_PASS queries="+tested+" matchedEntries="+total);
 }
 private static void enter(ClassLoader loader,Class<?> mc,Object game,boolean fresh)throws Exception{
  Class<?> settings=Class.forName("net.minecraft.world.WorldSettings",true,loader);Object value=null;
  if(fresh){Class<?> kind=Class.forName("net.minecraft.world.WorldSettings$GameType",true,loader),worldType=Class.forName("net.minecraft.world.WorldType",true,loader);Object survival=Enum.valueOf((Class)kind,"SURVIVAL");value=settings.getConstructor(long.class,kind,boolean.class,boolean.class,worldType).newInstance(189223L,survival,true,false,worldType.getField("field_77137_b").get(null));}
  System.out.println("FORGE_REFERENCE original_launchIntegratedServer fresh="+fresh);mc.getMethod("func_71371_a",String.class,String.class,settings).invoke(game,"LegacyControllerReference","Legacy Controller Reference",value);
 }
 public static void observe(LegacyLoader parent)throws Exception{
  ClassLoader loader=null;Class<?> mc=null;Object game=null;int stage=0,entries=0,inputStep=0;long start=System.nanoTime(),then=start,inputThen=start;boolean failure=false,ownerStopRequested=false,quitClicked=false,boundaryArmed=false;
  while(System.nanoTime()-start<160_000_000_000L){Thread.sleep(100);if(LegacyPlatform.presentedFrames()<2)continue;
   if(loader==null){loader=(ClassLoader)Class.forName("net.minecraft.launchwrapper.Launch",false,parent).getField("classLoader").get(null);if(loader==null)continue;mc=Class.forName("net.minecraft.client.Minecraft",false,loader);Field f=mc.getDeclaredField("field_71432_P");f.setAccessible(true);game=f.get(null);if(game==null){loader=null;continue;}}
   Object screen=mc.getField("field_71462_r").get(game),world=mc.getField("field_71441_e").get(game),player=mc.getField("field_71439_g").get(game);boolean menu=screen!=null&&screen.getClass().getName().equals("net.minecraft.client.gui.GuiMainMenu");
   final ClassLoader l=loader;final Class<?> c=mc;final Object g=game;
   if(stage==0&&menu){stage=1;System.out.println("FORGE_REFERENCE ACTUAL_TITLE");task(mc,game,()->{try{
    check("OptiFine_1.8.9_HD_U_M5".equals(Class.forName("Config",true,l).getField("VERSION").get(null)),"M5 absent");Class<?> fml=Class.forName("net.minecraftforge.fml.common.Loader",true,l);check((boolean)fml.getMethod("isModLoaded",String.class).invoke(null,"JoypadSplitscreenMod"),"Genuine Joypad absent");
    if(Boolean.getBoolean("reference.orbisNaming")){Class<?> api=Class.forName("javax.naming.spi.InitialContextFactoryBuilder",true,l);check(api.getClassLoader()==ClassLoader.getPlatformClassLoader(),"JNDI not using real Orbis platform assignment");System.out.println("FORGE_REFERENCE ORBIS_PLATFORM_JNDI_CONFIRMED");}
    if(Boolean.getBoolean("reference.activeController")){Class<?> settings=Class.forName("com.shiny.joypadmod.ControllerSettings",true,l);Field enabled=settings.getDeclaredField("inputEnabled");enabled.setAccessible(true);check(enabled.getBoolean(null)&&settings.getField("joyNo").getInt(null)==0,"Genuine Joypad controller not active");System.out.println("FORGE_REFERENCE GENUINE_JOYPAD_ACTIVE synthetic_native_boundary=true");}
    virtual(l);if(Boolean.getBoolean("reference.activeController"))calibration(l,c,g);enter(l,c,g,true);
   }catch(Exception e){throw new RuntimeException(e);}});}
   if((stage==1||stage==4)&&world!=null&&player!=null){entries++;stage=stage==1?2:5;then=System.nanoTime();nextInputFrame=LegacyPlatform.presentedFrames()+30;System.out.println("FORGE_REFERENCE ACTUAL_WORLD entries="+entries+" elapsedMs="+((then-start)/1000000));}
   // Never queue wall-timed input steps behind a stalled render thread: Minecraft
   // drains scheduled tasks together, which otherwise presses and checks a trigger
   // before its real tick has processed any input. Require completed task + frames.
   if(stage==2&&screen==null&&Boolean.getBoolean("reference.activeController")&&inputStep==completedInputSteps&&LegacyPlatform.presentedFrames()>=nextInputFrame&&inputStep<8){final int step=inputStep++;task(mc,game,()->{try{
    Class<?> mouse=Class.forName("org.lwjgl.input.Mouse",true,l);boolean left=(boolean)mouse.getMethod("isButtonDown",int.class).invoke(null,0),right=(boolean)mouse.getMethod("isButtonDown",int.class).invoke(null,1);
    Object gs=c.getField("field_71474_y").get(g),attack=gs.getClass().getField("field_74312_F").get(gs),use=gs.getClass().getField("field_74313_G").get(gs);
    boolean attackHeld=(boolean)attack.getClass().getMethod("func_151470_d").invoke(attack),useHeld=(boolean)use.getClass().getMethod("func_151470_d").invoke(use);
    check(left==attackHeld&&right==useHeld,"Minecraft attack/use key state diverged from released mouse state");
    if(step==0){check(!left&&!right,"Released triggers auto-activate mouse");LegacyGamepad.axes[5]=-1;}
    if(step==1){check(left,"Genuine Joypad R2 attack not held");LegacyGamepad.axes[5]=0;}
    if(step==2){check(!left,"Genuine Joypad R2 release stuck");LegacyGamepad.axes[4]=1;}
    if(step==3){check(right,"Genuine Joypad L2 use not held");LegacyGamepad.axes[5]=-1;}
    if(step==4){check(left&&right,"Dual triggers not independent");LegacyGamepad.available=false;}
    if(step==5){check(!left&&!right,"Unplug left mouse held");LegacyGamepad.available=true;LegacyGamepad.axes[4]=LegacyGamepad.axes[5]=0;}
    if(step==6)check(!left&&!right,"Reconnect auto-activated mouse");
    if(step==7)System.out.println("FORGE_REFERENCE GENUINE_JOYPAD_R2_L2_PRESS_RELEASE_DUAL_UNPLUG_RECONNECT_PASS minecraft_keybinding_states=true");
    nextInputFrame=LegacyPlatform.presentedFrames()+15;completedInputSteps=step+1;
   }catch(Exception e){throw new RuntimeException(e);}});}
   if(stage==2&&completedInputSteps>=8&&!ownerStopRequested&&System.nanoTime()-then>10_000_000_000L){
    ownerStopRequested=true;Object server=mc.getMethod("func_71401_C").invoke(game);
    server.getClass().getMethod("func_152344_a",Runnable.class).invoke(server,(Runnable)()->{try{
     tickIndex(l,server);System.out.println("FORGE_REFERENCE OWNER_THREAD_ORIGINAL_STOP_BEGIN thread="+Thread.currentThread().getName());
     server.getClass().getMethod("func_71263_m").invoke(server);
     ownerStopCompleted=true;System.out.println("FORGE_REFERENCE OWNER_THREAD_ORIGINAL_STOP_RETURNED");
    }catch(Throwable e){assertionFailed=true;e.printStackTrace();System.err.println("FORGE_REFERENCE_ASSERTION_FAILED owner_stop");}});
   }
   if(stage==5&&System.nanoTime()-then>10_000_000_000L&&Boolean.getBoolean("reference.stopBoundary")&&!boundaryArmed){ServerStopBarrier.arm();boundaryArmed=true;}
   if((stage==2||stage==5)&&(!Boolean.getBoolean("reference.activeController")||completedInputSteps>=8)&&(stage!=2||ownerStopCompleted)&&(!Boolean.getBoolean("reference.stopBoundary")||stage!=5||ServerStopBarrier.entered)&&System.nanoTime()-then>10_000_000_000L){stage=stage==2?3:6;quitClicked=false;task(mc,game,()->{try{Class<?> gui=Class.forName("net.minecraft.client.gui.GuiScreen",true,l),pause=Class.forName("net.minecraft.client.gui.GuiIngameMenu",true,l);c.getMethod("func_147108_a",gui).invoke(g,pause.getConstructor().newInstance());}catch(Exception e){throw new RuntimeException(e);}});}
   // Real UI input runs in Minecraft's normal input tick. Calling Save/Quit from
   // a scheduled Runnable holds Minecraft's task-queue monitor and can deadlock
   // against Netty trying to enqueue a packet while closeChannel waits for it.
   if((stage==3||stage==6)&&!quitClicked&&screen!=null&&screen.getClass().getName().equals("net.minecraft.client.gui.GuiIngameMenu")){
    Class<?> gui=Class.forName("net.minecraft.client.gui.GuiScreen",true,l),button=Class.forName("net.minecraft.client.gui.GuiButton",true,l);Field list=gui.getDeclaredField("field_146292_n");list.setAccessible(true);
    for(Object b:(List<?>)list.get(screen))if(button.getField("field_146127_k").getInt(b)==1){
     int x=button.getField("field_146128_h").getInt(b)+button.getField("field_146120_f").getInt(b)/2,y=button.getField("field_146129_i").getInt(b)+button.getField("field_146121_g").getInt(b)/2;
     int w=gui.getField("field_146294_l").getInt(screen),h=gui.getField("field_146295_m").getInt(screen);
     Method move=LegacyPlatform.class.getDeclaredMethod("cursor",double.class,double.class),click=LegacyPlatform.class.getDeclaredMethod("button",int.class,int.class);move.setAccessible(true);click.setAccessible(true);
     quitClicked=true;System.out.println("FORGE_REFERENCE SAVE_QUIT_BEGIN real_mouse_event_outside_task_queue=true");
     move.invoke(null,(x+.5)*LegacyPlatform.width()/w,(y+.5)*LegacyPlatform.height()/h);click.invoke(null,0,1);Thread.sleep(150);click.invoke(null,0,0);break;
    }
   }
   if(stage==3&&menu&&world==null){System.out.println("FORGE_REFERENCE SAVE_QUIT_RETURNED");stage=4;task(mc,game,()->{try{enter(l,c,g,false);}catch(Exception e){throw new RuntimeException(e);}});}
   if(assertionFailed){mc.getMethod("func_71400_g").invoke(game);return;}
   if(stage==6&&menu&&world==null){System.out.println("FORGE_REFERENCE SAVE_QUIT_RETURNED");System.out.println("FORGE_REFERENCE TWO_WORLD_ENTRIES_SAVE_RELOAD_JOYPAD_OPTIFINE_PASS");mc.getMethod("func_71400_g").invoke(game);return;}
  }
  throw new AssertionError("Forge world reference timed out at stage "+stage);
 }
}
