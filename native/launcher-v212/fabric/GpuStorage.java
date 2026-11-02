package org.ps4java.launch;

import org.lwjgl.opengl.GL11C;
import org.lwjgl.opengl.GL15C;
import java.nio.ByteBuffer;

/** Check the actual store, never infer allocation success from requested Java metadata. */
public final class GpuStorage {
 private static long allocations,retries,failures;
 public static void allocate(int target,long bytes,int usage) {
  allocations++;
  GL15C.glBufferData(target,bytes,usage);
  long actual=GL15C.glGetBufferParameteri(target,GL15C.GL_BUFFER_SIZE);
  if(actual==bytes)return;
  // Pressure path only. Drain outstanding copies/deletions before one retry;
  // no fence is skipped and normal uploads never acquire this global wait.
  int allocationError=GL11C.glGetError();
  if(allocationError!=0&&allocationError!=GL11C.GL_OUT_OF_MEMORY)throw new IllegalStateException("Orbis GPU buffer allocation failed with GL error="+allocationError+" requested="+bytes+" actual="+actual);
  retries++;GL11C.glFinish();GL15C.glBufferData(target,bytes,usage);
  actual=GL15C.glGetBufferParameteri(target,GL15C.GL_BUFFER_SIZE);
  if(actual==bytes)return;
  failures++;
  throw new IllegalStateException("Orbis GPU buffer allocation failed: requested="+bytes+" actual="+actual+". Existing mesh buffer retained; no zero-storage copy permitted.");
 }
 public static void upload(int target,ByteBuffer data,int usage) {
  allocations++;long bytes=data.remaining();
  GL15C.glBufferData(target,data,usage);
  long actual=GL15C.glGetBufferParameteri(target,GL15C.GL_BUFFER_SIZE);
  if(actual==bytes)return;
  int error=GL11C.glGetError();
  if(error!=0&&error!=GL11C.GL_OUT_OF_MEMORY)throw new IllegalStateException("Orbis staging allocation failed with GL error="+error+" requested="+bytes+" actual="+actual);
  retries++;GL11C.glFinish();GL15C.glBufferData(target,data,usage);
  actual=GL15C.glGetBufferParameteri(target,GL15C.GL_BUFFER_SIZE);
  if(actual==bytes)return;
  failures++;throw new IllegalStateException("Orbis GPU staging allocation failed: requested="+bytes+" actual="+actual+"; no invalid copy permitted.");
 }
 public static String snapshot(){return "{\"allocations\":"+allocations+",\"pressureRetries\":"+retries+",\"failures\":"+failures+",\"framebuffer\":"+FramebufferGuard.snapshot()+",\"mesh\":"+SodiumArena.snapshot()+"}";}
}
