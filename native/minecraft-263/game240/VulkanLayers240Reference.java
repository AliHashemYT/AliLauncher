/* AliLauncher by AliHashemYT. Execute the actual local client layer-query
 * method with genuine Windows LWJGL JNI and an injected typed ICD boundary.
 * This is neither Minecraft startup nor physical PS4/GPU acceptance.
 */
import java.lang.reflect.*;
import java.util.*;
import jdk.internal.misc.Unsafe;
import org.lwjgl.system.MemoryUtil;
import org.lwjgl.vulkan.VK;
public final class VulkanLayers240Reference {
    private static native long address(boolean fixed);
    private static native int nativeChecks();
    public static void main(String[] args)throws Throwable {
        System.setProperty("org.lwjgl.vulkan.explicitInit","true");
        System.load(args[0]);int checks=nativeChecks();if(checks<20)throw new AssertionError("Native boundary checks missing");
        // Use the authentic client's version-resource detection for its static
        // application metadata. No fabricated version or game main is used.
        Class.forName("net.minecraft.SharedConstants").getMethod("tryDetectVersion").invoke(null);
        Class<?> type=Class.forName("com.mojang.renderpearl.backend.vulkan.VulkanInstance");
        Method method=type.getDeclaredMethod("getSupportedValidationLayers");method.setAccessible(true);
        Object original=Unsafe.getUnsafe().allocateInstance(type);boolean reproduced=false;
        for(boolean fixed:new boolean[]{false,true}){
            long pointer=address(fixed);if(pointer==0)throw new AssertionError("Missing GIPA");
            VK.create(name->MemoryUtil.memUTF8(MemoryUtil.memAddress(name)).equals("vkGetInstanceProcAddr")?pointer:0L);
            try {
                try {
                    Object result=method.invoke(original);
                    if(!fixed||!(result instanceof List<?> layers)||!layers.isEmpty())throw new AssertionError("Incorrect actual-client layer result");
                }catch(InvocationTargetException failure){
                    Throwable cause=failure.getCause();
                    if(fixed||!cause.getClass().getName().equals("com.mojang.renderpearl.api.device.BackendCreationException")||!String.valueOf(cause.getMessage()).contains("VK_ERROR_LAYER_NOT_PRESENT"))throw cause;
                    reproduced=true;
                }
            }finally{VK.destroy();}
        }
        if(!reproduced)throw new AssertionError("Physical failure pattern not reproduced");
        System.out.println("VULKAN_LAYERS240_PASSED nativeChecks="+checks+" actualClientLayerMethod=true originalFailureReproduced=true patchedEmptyList=true typedIcdInjected=true PS4=false");
    }
}
