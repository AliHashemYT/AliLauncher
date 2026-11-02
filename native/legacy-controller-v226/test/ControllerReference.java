import org.lwjgl.glfw.GLFW;
import org.lwjgl.input.Controller;
import org.lwjgl.input.Controllers;
import org.ps4java.legacy.LegacyPlatform;
public final class ControllerReference {
 private static void check(boolean v){if(!v)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  Controllers.create();check(Controllers.getControllerCount()==1);Controller p=Controllers.getController(0);check(p.getName().equals("Orbis DualShock 4"));check(p.getButtonCount()==10&&p.getAxisCount()==6);
  check(p.getAxisValue(4)==0&&p.getAxisValue(5)==0);
  long polls=GLFW.reads;for(int n=0;n<10000;n++){p.getAxisValue(n%6);p.isButtonPressed(n%10);p.getPovX();p.getPovY();}check(GLFW.reads==polls);
  GLFW.buttons[0]=1;GLFW.buttons[9]=1;GLFW.buttons[11]=1;GLFW.axes[0]=.6f;GLFW.axes[1]=-.8f;GLFW.axes[4]=1;LegacyPlatform.frame++;
  check(p.isButtonPressed(0)&&p.isButtonPressed(8));check(p.getAxisValue(1)==.6f&&p.getAxisValue(0)==-.8f&&p.getAxisValue(4)==1);check(p.getPovY()==-1);
  Controllers.poll();boolean pressed=false,axis=false;while(Controllers.next()){if(Controllers.isEventButton()&&Controllers.getEventControlIndex()==0)pressed=Controllers.getEventButtonState();if(Controllers.isEventXAxis())axis=true;}check(pressed&&axis);
  GLFW.axes[5]=1;LegacyPlatform.frame++;Controllers.poll();check(p.getAxisValue(5)==-1);p.setDeadZone(5,1.15f);check(p.getDeadZone(5)==1.15f&&p.getAxisValue(5)==0);p.setDeadZone(5,-.01f);check(p.getAxisValue(5)==-1);p.setDeadZone(5,.2f);
  GLFW.axes[4]=GLFW.axes[5]=-1;LegacyPlatform.frame++;Controllers.poll();check(p.getAxisValue(4)==0&&p.getAxisValue(5)==0);
  GLFW.present=false;LegacyPlatform.frame++;Controllers.poll();check(!p.isButtonPressed(0)&&!p.isButtonPressed(8)&&p.getPovY()==0&&p.getAxisValue(4)==0&&p.getAxisValue(5)==0&&Controllers.getControllerCount()==1);
  boolean released=false;while(Controllers.next())if(Controllers.isEventButton()&&Controllers.getEventControlIndex()==0)released=!Controllers.getEventButtonState();check(released);
  check(p.getRumblerCount()==0);boolean rejects=false;try{p.setDeadZone(0,Float.NaN);}catch(IllegalArgumentException expected){rejects=true;}check(rejects);
  // Reconnect uses real discovery throttling, then remains one native snapshot per frame.
  Thread.sleep(1050);GLFW.present=true;java.util.Arrays.fill(GLFW.buttons,(byte)0);LegacyPlatform.frame++;Controllers.poll();check(!p.isButtonPressed(0));
  for(int f=0;f<1000;f++){LegacyPlatform.frame++;GLFW.buttons[0]=(byte)(f%2);Controllers.poll();for(int n=0;n<100;n++)p.getAxisValue(n%6);}
  int events=0;while(Controllers.next()){events++;check(events<256);}check(GLFW.reads<1100);
  System.out.println("CONTROLLER_REFERENCE_PASS cached_native_polling=100000_getters bounded_events=true axis_button_pov_mapping=true unplug_release=true reconnect=true physicalPS4=false");
 }
}
