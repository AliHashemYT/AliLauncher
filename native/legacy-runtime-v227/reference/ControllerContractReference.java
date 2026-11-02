import org.lwjgl.input.*;
import org.lwjgl.glfw.GLFW;
import org.ps4java.legacy.LegacyPlatform;
/** Reproduces the real Joypad-default contract violation on the delivered old adapter. */
public final class ControllerContractReference {
 private static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception{
  boolean old=args[0].equals("old");Controllers.create();Controller p=Controllers.getController(0);
  boolean releasedR2LooksPressed=p.getAxisValue(old?4:5)<=-.7f; // Actual release combined-axis default; repaired split RT default.
  boolean rejected=false;try{p.setDeadZone(5,1.15f);}catch(IllegalArgumentException expected){rejected=true;}
  check(releasedR2LooksPressed==old&&rejected==old);
  if(!old){
   check(p.getAxisValue(4)==0&&p.getAxisValue(5)==0);
   p.setDeadZone(5,0);GLFW.axes[5]=1;LegacyPlatform.frame++;check(p.getAxisValue(5)<=-.7f);
   p.setDeadZone(5,1.15f);check(p.getAxisValue(5)==0);p.setDeadZone(5,-.01f);check(p.getAxisValue(5)==-1);
   GLFW.axes[5]=-1;LegacyPlatform.frame++;check(p.getAxisValue(5)==0);
   GLFW.present=false;LegacyPlatform.frame++;check(p.getAxisValue(4)==0&&p.getAxisValue(5)==0);
  }
  System.out.println(old?"OLD_224_REPRODUCED idle_R2_matches_attack=true calibration_1_15_throws=true":"CONTROLLER_225_CONTRACT_PASS idle_neutral=true R2_press_release=true unplug_neutral=true finite_calibration_UI_range=true");
 }
}
