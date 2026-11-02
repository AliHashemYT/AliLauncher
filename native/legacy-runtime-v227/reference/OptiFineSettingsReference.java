package org.ps4java.legacy.reference;
import java.lang.reflect.*;
import java.util.*;
import org.ps4java.legacy.LegacyLoader;
/** Host-only calls into authentic M5 screens, never shipped as runtime bytecode. */
public final class OptiFineSettingsReference {
 static Field field(Class<?> type,String name)throws Exception {for(Class<?> c=type;c!=null;c=c.getSuperclass())try{Field f=c.getDeclaredField(name);f.setAccessible(true);return f;}catch(NoSuchFieldException ignored){}throw new NoSuchFieldException(name);}
 public static void menus(LegacyLoader loader,Object game)throws Exception {
  Class<?> mc=game.getClass(),base=loader.loadClass("axu"),settingsType=loader.loadClass("avh");Object settings=mc.getField("t").get(game),parent=mc.getField("m").get(game);int hovered=0;
  for(String name:new String[]{"ayb","net.optifine.gui.GuiDetailSettingsOF","net.optifine.gui.GuiQualitySettingsOF","net.optifine.gui.GuiPerformanceSettingsOF","net.optifine.gui.GuiAnimationSettingsOF","net.optifine.gui.GuiOtherSettingsOF"}){
   Class<?> type=loader.loadClass(name);Object screen=type.getConstructor(base,settingsType).newInstance(parent,settings);mc.getMethod("a",base).invoke(game,screen);
   Object manager=null;for(Class<?> c=type;c!=null;c=c.getSuperclass())for(Field f:c.getDeclaredFields())if(f.getType().getName().equals("net.optifine.gui.TooltipManager")){f.setAccessible(true);manager=f.get(screen);}
   if(manager==null&&!name.equals("net.optifine.gui.GuiAnimationSettingsOF"))throw new AssertionError("Unexpected absence of genuine tooltip manager in "+name);
   Method draw=type.getMethod("a",int.class,int.class,float.class);
   for(Object button:new ArrayList<>((List<?>)field(base,"n").get(screen))){int x=field(button.getClass(),"h").getInt(button)+6,y=field(button.getClass(),"i").getInt(button)+6;
    if(manager!=null){field(manager.getClass(),"lastMouseX").setInt(manager,x);field(manager.getClass(),"lastMouseY").setInt(manager,y);field(manager.getClass(),"mouseStillTime").setLong(manager,0L);}
    draw.invoke(screen,x,y,0f);hovered++;
   }
   System.out.println("SETTINGS_FIXTURE ACTUAL_M5_TOOLTIP_SCREEN_PASS class="+name+" genuineTooltipManager="+(manager!=null));
  }
  mc.getMethod("a",base).invoke(game,parent);System.out.println("SETTINGS_FIXTURE ALL_SIX_SCREENS_PASS hoveredButtons="+hovered);
 }
 @SuppressWarnings({"rawtypes","unchecked"}) public static void distance(LegacyLoader loader,Object game,int chunks)throws Exception {
  Object settings=game.getClass().getField("t").get(game);Class option=loader.loadClass("avh$a");Object key=Enum.valueOf(option,"RENDER_DISTANCE");settings.getClass().getMethod("a",option,float.class).invoke(settings,key,(float)chunks);
  if(settings.getClass().getField("c").getInt(settings)!=chunks)throw new AssertionError("Distance setter mismatch");
  System.out.println("SETTINGS_FIXTURE ACTUAL_DISTANCE_SET chunks="+chunks);
 }
}
