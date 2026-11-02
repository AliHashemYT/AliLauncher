package org.lwjgl.openal;
public final class ALCdevice {
 final long device;private volatile boolean valid=true;
 ALCdevice(long d){device=d;}public boolean isValid(){return valid;}void setInvalid(){valid=false;}
 public boolean equals(Object other){return other instanceof ALCdevice&&device==((ALCdevice)other).device;}public int hashCode(){return Long.hashCode(device);}
}
