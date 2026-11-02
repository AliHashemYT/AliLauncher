package org.orbiscraft.controller;
import java.lang.reflect.*;
import net.fabricmc.api.ClientModInitializer;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.glfw.GLFWGamepadState;
import org.ps4java.launch.FabricNames;
/** First-party Orbis controller adapter. Uses the existing ScePad-backed GLFW mapping;
 * no SDL/HID desktop native library is downloaded or loaded. Physical certification pending. */
public final class OrbisController implements ClientModInitializer {
 private static boolean enabled,reportedConnection,failed;
 private static final ControllerLogic input=new ControllerLogic();
 private static final GLFWGamepadState state=GLFWGamepadState.create();
 private static final float[] axes=new float[6];private static final byte[] buttons=new byte[15];
 private static final String[] optionKeys={"x","z","y","A","B","C","D","I","H","E"};
 private static Object[] bindings;private static final boolean[] lastHeld=new boolean[10];
 private static Method setDown;private static Field currentKey,clickCount;
 private static Object previousScreen;private static long window;private static boolean pointerMode;
 private static final boolean[] menuMouseDown=new boolean[2];
 private static Object get(Object object,String name)throws Exception{return FabricNames.getField(object.getClass(),name).get(object);}
 private static Object declared(Object object,String name)throws Exception{Field f=FabricNames.getDeclaredField(object.getClass(),name);f.setAccessible(true);return f.get(object);}
 private static Object call(Object object,String name,Class<?>[] types,Object... values)throws Exception{return FabricNames.getMethod(object.getClass(),name,types).invoke(object,values);}
 public void onInitializeClient(){enabled=true;System.out.println("ORBIS_CONTROLLER initialized version=0.1.0 backend=existing-Orbis-GLFW gamepadPhysicsVerified=false SDLrequired=false keyboardMousePreserved=true");}
 private static boolean physical(Object binding)throws Exception{
  Object key=currentKey.get(binding);int value=(Integer)call(key,"b",new Class<?>[0]);String type=((Enum<?>)call(key,"a",new Class<?>[0])).name();
  if(value<0)return false;
  if(type.equals("MOUSE"))return value<=GLFW.GLFW_MOUSE_BUTTON_LAST&&GLFW.glfwGetMouseButton(window,value)==GLFW.GLFW_PRESS;
  return type.equals("KEYSYM")&&value<=GLFW.GLFW_KEY_LAST&&GLFW.glfwGetKey(window,value)==GLFW.GLFW_PRESS;
 }
 private static void bindings(Object client)throws Exception{
  if(bindings!=null)return;Object options=get(client,"m");Object[] prepared=new Object[10];for(int i=0;i<prepared.length;i++)prepared[i]=get(options,optionKeys[i]);
  Class<?> type=prepared[0].getClass();setDown=FabricNames.getMethod(type,"a",boolean.class);currentKey=FabricNames.getDeclaredField(type,"o");currentKey.setAccessible(true);clickCount=FabricNames.getDeclaredField(type,"q");clickCount.setAccessible(true);bindings=prepared;
 }
 private static void apply(boolean gameplay)throws Exception{
  if(bindings==null)return;
  for(int i=0;i<bindings.length;i++){boolean down=gameplay&&input.held[i];setDown.invoke(bindings[i],down||physical(bindings[i]));if(down&&!lastHeld[i])clickCount.setInt(bindings[i],Math.min(32,clickCount.getInt(bindings[i])+1));lastHeld[i]=down;}
 }
 private static void key(Object client,int code)throws Exception{
  if(GLFW.glfwGetKey(window,code)==GLFW.GLFW_PRESS)return;
  Object keyboard=get(client,"o");Method press=FabricNames.getMethod(keyboard.getClass(),"a",long.class,int.class,int.class,int.class,int.class);
  press.invoke(keyboard,window,code,0,GLFW.GLFW_PRESS,0);press.invoke(keyboard,window,code,0,GLFW.GLFW_RELEASE,0);
 }
 private static void releaseMenuMouse(Object client)throws Exception{
  Object mouse=get(client,"n");Method click=FabricNames.getDeclaredMethod(mouse.getClass(),"a",long.class,int.class,int.class,int.class);click.setAccessible(true);
  for(int i=0;i<menuMouseDown.length;i++)if(menuMouseDown[i]){menuMouseDown[i]=false;if(GLFW.glfwGetMouseButton(window,i)!=GLFW.GLFW_PRESS)click.invoke(mouse,window,i,GLFW.GLFW_RELEASE,0);}
 }
 public static void frame(Object client){
  if(!enabled||failed)return;
  try{
   Object w=call(client,"aM",new Class<?>[0]);window=(Long)call(w,"i",new Class<?>[0]);bindings(client);
   boolean connected=GLFW.glfwJoystickIsGamepad(GLFW.GLFW_JOYSTICK_1)&&GLFW.glfwGetGamepadState(GLFW.GLFW_JOYSTICK_1,state);
   for(int i=0;i<axes.length;i++)axes[i]=connected?state.axes(i):(i<4?0:-1);for(int i=0;i<buttons.length;i++)buttons[i]=connected?state.buttons(i):0;
   input.update(connected,axes,buttons,System.nanoTime());
   if(connected!=reportedConnection){reportedConnection=connected;System.out.println("ORBIS_CONTROLLER "+(connected?"connected":"disconnected_released")+" backend=GLFW_Orbis");}
   Object screen=get(client,"z"),player=get(client,"t");boolean gameplay=screen==null&&player!=null;apply(gameplay);
   if(!connected){releaseMenuMouse(client);previousScreen=screen;return;}
   if(screen!=previousScreen)releaseMenuMouse(client);
   if(input.pressed[7])key(client,GLFW.GLFW_KEY_ESCAPE);
   if(gameplay){if(input.lookX!=0||input.lookY!=0)call(player,"b",new Class<?>[]{double.class,double.class},input.lookX/0.15,input.lookY/0.15);}
   else if(screen!=null){
    // Standard menu keys remain vanilla; the right stick is a real GUI pointer and X/Square
    // invoke Minecraft's existing mouse handlers, so inventory/menu clicks are not decorative.
    if(input.pressed[11]||input.pressed[12]||input.pressed[13]||input.pressed[14])pointerMode=false;
    if(input.pressed[11])key(client,GLFW.GLFW_KEY_UP);if(input.pressed[12])key(client,GLFW.GLFW_KEY_RIGHT);if(input.pressed[13])key(client,GLFW.GLFW_KEY_DOWN);if(input.pressed[14])key(client,GLFW.GLFW_KEY_LEFT);
    if(input.pressed[1])key(client,GLFW.GLFW_KEY_ESCAPE);
    Object mouse=get(client,"n");
    if(input.lookX!=0||input.lookY!=0){
     pointerMode=true;
     double x=(Double)call(mouse,"e",new Class<?>[0]),y=(Double)call(mouse,"f",new Class<?>[0]);int width=(Integer)call(w,"k",new Class<?>[0]),height=(Integer)call(w,"l",new Class<?>[0]);
     x=Math.max(0,Math.min(width-1,x+input.lookX*5));y=Math.max(0,Math.min(height-1,y+input.lookY*5));
     GLFW.glfwSetCursorPos(window,x,y);
     Method move=FabricNames.getDeclaredMethod(mouse.getClass(),"b",long.class,double.class,double.class);move.setAccessible(true);move.invoke(mouse,window,x,y);
    }
    Method click=FabricNames.getDeclaredMethod(mouse.getClass(),"a",long.class,int.class,int.class,int.class);click.setAccessible(true);
    for(int i:new int[]{0,2})if(input.pressed[i]||input.released[i]){
     int button=i==0?0:1;
     if(pointerMode||menuMouseDown[button]){
      if(input.pressed[i]){menuMouseDown[button]=true;click.invoke(mouse,window,button,GLFW.GLFW_PRESS,0);}
      else{menuMouseDown[button]=false;if(GLFW.glfwGetMouseButton(window,button)!=GLFW.GLFW_PRESS)click.invoke(mouse,window,button,GLFW.GLFW_RELEASE,0);}
     }else if(input.pressed[i])key(client,i==0?GLFW.GLFW_KEY_ENTER:GLFW.GLFW_KEY_TAB);
    }
   }
   if(input.pressed[4]||input.pressed[5]){
    Object mouse=get(client,"n");Method scroll=FabricNames.getDeclaredMethod(mouse.getClass(),"a",long.class,double.class,double.class);scroll.setAccessible(true);scroll.invoke(mouse,window,0.0,input.pressed[4]?1.0:-1.0);
   }
   previousScreen=screen;
  }catch(Throwable problem){
   failed=true;try{input.update(false,axes,buttons,System.nanoTime());apply(false);releaseMenuMouse(client);}catch(Throwable ignored){}
   System.err.println("ORBIS_CONTROLLER disabled_after_error_keyboard_mouse_and_launcher_preserved "+problem);problem.printStackTrace(System.err);
  }
 }
}
