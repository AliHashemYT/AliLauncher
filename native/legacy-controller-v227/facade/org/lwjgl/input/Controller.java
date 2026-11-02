package org.lwjgl.input;
/** LWJGL 2 public controller contract consumed by genuine Joypad. */
public interface Controller {
 String getName();int getIndex();int getButtonCount();String getButtonName(int i);boolean isButtonPressed(int i);void poll();
 float getPovX();float getPovY();float getDeadZone(int i);void setDeadZone(int i,float value);int getAxisCount();String getAxisName(int i);float getAxisValue(int i);
 float getXAxisValue();float getXAxisDeadZone();void setXAxisDeadZone(float v);float getYAxisValue();float getYAxisDeadZone();void setYAxisDeadZone(float v);
 float getZAxisValue();float getZAxisDeadZone();void setZAxisDeadZone(float v);float getRXAxisValue();float getRXAxisDeadZone();void setRXAxisDeadZone(float v);
 float getRYAxisValue();float getRYAxisDeadZone();void setRYAxisDeadZone(float v);float getRZAxisValue();float getRZAxisDeadZone();void setRZAxisDeadZone(float v);
 int getRumblerCount();String getRumblerName(int i);void setRumblerStrength(int i,float strength);
}
