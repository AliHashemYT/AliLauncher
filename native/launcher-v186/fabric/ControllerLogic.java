package org.orbiscraft.controller;
/** Pure, allocation-free frame mapping; physical input merging is performed by the adapter. */
public final class ControllerLogic {
 public static final int FORWARD=0,BACK=1,LEFT=2,RIGHT=3,JUMP=4,SNEAK=5,SPRINT=6,ATTACK=7,USE=8,INVENTORY=9;
 public final boolean[] held=new boolean[10],pressed=new boolean[15],released=new boolean[15];
 private final boolean[] previous=new boolean[15];
 public double lookX,lookY;private long last;
 public void update(boolean connected,float[] axes,byte[] buttons,long now){
  double seconds=last==0?1.0/60:Math.max(0,Math.min(0.05,(now-last)*1e-9));last=now;
  for(int i=0;i<15;i++){boolean down=connected&&buttons[i]!=0;pressed[i]=down&&!previous[i];released[i]=!down&&previous[i];previous[i]=down;}
  for(int i=0;i<held.length;i++)held[i]=false;
  if(!connected){lookX=lookY=0;return;}
  held[FORWARD]=axes[1]<-0.25f;held[BACK]=axes[1]>0.25f;held[LEFT]=axes[0]<-0.25f;held[RIGHT]=axes[0]>0.25f;
  held[JUMP]=buttons[0]!=0;held[SNEAK]=buttons[1]!=0;held[SPRINT]=buttons[9]!=0;
  held[ATTACK]=axes[5]>-0.25f;held[USE]=axes[4]>-0.25f;held[INVENTORY]=buttons[3]!=0;
  lookX=deadzone(axes[2])*150.0*seconds;lookY=deadzone(axes[3])*150.0*seconds;
 }
 static float deadzone(float value){float magnitude=Math.abs(value);return magnitude<=0.18f?0:Math.copySign((magnitude-0.18f)/0.82f,value);}
}
