import org.ps4java.launch.FramebufferGuard;
import org.ps4java.launch.GpuStorage;
import org.lwjgl.opengl.GL15C;
import org.lwjgl.opengl.GL11C;
import org.lwjgl.glfw.GLFW;
import java.util.*;

/** Deliberately uses separate GL/GLFW boundary fixtures, never packaged in the application. */
public final class GraphicsBoundaryReference {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 static class Target implements FramebufferGuard.Target {
  int[] state={1280,720,1280,720,1,2,3,9728};int creates,deletes;boolean fail;final Set<Integer> released=new HashSet<>();
  public int[] orbiscraft$state(){return state.clone();}
  public void orbiscraft$state(int[] s){state=s.clone();}
  public void orbiscraft$create(int w,int h,boolean check){creates++;state=new int[]{w,h,w,h,10+creates*3,11+creates*3,12+creates*3,9728};if(fail)throw new RuntimeException("GL_FRAMEBUFFER_UNSUPPORTED");}
  public void orbiscraft$delete(){deletes++;check(released.add(state[4]),"Framebuffer deleted twice");state[4]=state[5]=state[6]=-1;}
  public void orbiscraft$unbind(){}
 }
 public static void main(String[] args){
  Target t=new Target();enn.target=t;int[] old=t.orbiscraft$state();
  FramebufferGuard.resize(t,1280,720,false);check(t.creates==0&&t.deletes==0&&Arrays.equals(old,t.state),"Fullscreen same-size reallocated framebuffer");
  t.fail=true;FramebufferGuard.resize(t,1920,1080,false);check(Arrays.equals(t.state,old)&&t.deletes==1&&!t.released.contains(old[4]),"Failed main framebuffer lost old attachments");check(GLFW.rollbacks==1&&GLFW.width==1280&&GLFW.height==720,"Window rollback not requested");
  Target secondary=new Target();secondary.fail=true;try{FramebufferGuard.resize(secondary,640,360,false);throw new AssertionError("Secondary failure hidden");}catch(RuntimeException expected){check(expected.getMessage().equals("GL_FRAMEBUFFER_UNSUPPORTED"),"Wrong secondary error");}
  check(secondary.state[4]==1&&GLFW.rollbacks==1,"Secondary target resized console or lost old attachments");
  t.fail=false;FramebufferGuard.resize(t,1920,1080,false);check(t.state[0]==1920&&t.state[1]==1080&&t.released.contains(1)&&t.state[4]>=0,"Replacement was not committed");
  GL15C.failures=1;GpuStorage.allocate(34962,4096,35044);check(GL15C.size==4096&&GL11C.finishes==1,"Pressure retry did not validate actual storage");
  GL15C.size=0;GL15C.failures=2;try{GpuStorage.allocate(34962,8192,35044);throw new AssertionError("Zero-sized GL store accepted");}catch(IllegalStateException expected){check(expected.getMessage().contains("requested=8192 actual=0"),"Lost allocation sizes");}
  check(GL11C.finishes==2,"Wait introduced on normal allocations");GpuStorage.allocate(34962,8192,35044);check(GL11C.finishes==2,"Unnecessary wait on successful allocation");
  var bytes=java.nio.ByteBuffer.allocateDirect(128);bytes.position(13);bytes.limit(99);GL15C.failures=1;
  GpuStorage.upload(34962,bytes,35044);check(bytes.position()==13&&bytes.limit()==99&&GL15C.size==86&&GL11C.finishes==3,"Staging retry changed byte range");
  GL15C.size=0;GL15C.failures=2;try{GpuStorage.upload(34962,bytes,35044);throw new AssertionError("Missing staging store accepted");}catch(IllegalStateException expected){check(expected.getMessage().contains("staging allocation failed"),"Lost staging failure");}
  System.out.println("GRAPHICS_BOUNDARY_REFERENCE_PASS sameSizeRetained=true replacementBeforeDelete=true failureRestoresOld=true secondaryFailureNotHidden=true rollbackRequested=true zeroSizedBufferRejected=true boundedPressureRetry=true actualOpenGL=false physicalPs4=false");
 }
}
