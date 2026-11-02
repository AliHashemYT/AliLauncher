package org.orbiscraft.controller;
public final class ControllerLogicReference {
 public static void main(String[] args){
  ControllerLogic logic=new ControllerLogic();float[] axes={0,0,0,0,-1,-1};byte[] buttons=new byte[15];
  logic.update(true,axes,buttons,1_000_000L);for(boolean b:logic.held)if(b)throw new AssertionError("Neutral input");
  axes[1]=-1;axes[2]=1;buttons[0]=1;logic.update(true,axes,buttons,17_000_000L);
  if(!logic.held[0]||!logic.held[4]||!logic.pressed[0]||logic.lookX<=0)throw new AssertionError("Movement and edge");
  logic.update(true,axes,buttons,32_000_000L);if(logic.pressed[0])throw new AssertionError("Duplicate press");
  logic.update(false,axes,buttons,50_000_000L);for(boolean b:logic.held)if(b)throw new AssertionError("Stuck on disconnect");if(!logic.released[0]||logic.lookX!=0)throw new AssertionError("Disconnect edge");
  logic.update(true,axes,buttons,10_000_000_000L);if(!logic.pressed[0]||logic.lookX>7.5001)throw new AssertionError("Reconnect/time clamp");
  axes[2]=0.15f;logic.update(true,axes,buttons,10_016_000_000L);if(logic.lookX!=0)throw new AssertionError("Deadzone");
  System.out.println("CONTROLLER_LOGIC_REFERENCE_PASS neutral_edges_release_reconnect_deadzone_time_clamp noPhysicalPs4Claim");
 }
}
