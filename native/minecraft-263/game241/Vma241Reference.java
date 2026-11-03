/* AliLauncher by AliHashemYT. Actual host Vulkan/VMA + client allocator unit.
 * Not a PS4 test or a Minecraft title/world launch. No ICD/GPU is simulated.
 */
import java.lang.reflect.*;
import java.nio.*;
import java.nio.file.*;
import org.lwjgl.*;
import org.lwjgl.system.*;
import org.lwjgl.vulkan.*;
import org.lwjgl.util.vma.*;
import static org.lwjgl.vulkan.VK10.*;
import static org.lwjgl.vulkan.VK12.*;
import static org.lwjgl.util.vma.Vma.*;
public final class Vma241Reference {
    static int checks;
    static void require(boolean v,String message){checks++;if(!v)throw new AssertionError(message);}
    static void check(int v,String message){require(v==VK_SUCCESS,message+" code="+v);}
    public static void main(String[] args)throws Throwable {
        boolean patched=args[0].equals("patched");byte[] raw=Files.readAllBytes(Path.of(args[1]));LongBuffer layout=ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
        require(layout.get()==VmaVulkanFunctions.SIZEOF&&layout.get()==VmaVulkanFunctions.ALIGNOF,"function struct ABI");
        for(String name:Files.readAllLines(Path.of(args[2])))require(layout.get()==VmaVulkanFunctions.class.getField(name.toUpperCase(java.util.Locale.ROOT)).getInt(null),"native/Java offset "+name);
        require(layout.get()==VmaAllocatorCreateInfo.SIZEOF&&layout.get()==VmaAllocatorCreateInfo.ALIGNOF,"allocator struct ABI");
        for(String name:new String[]{"INSTANCE","DEVICE","PHYSICALDEVICE","PVULKANFUNCTIONS","VULKANAPIVERSION"})require(layout.get()==VmaAllocatorCreateInfo.class.getField(name).getInt(null),"allocator offset "+name);
        require(!layout.hasRemaining(),"all native fields checked");
        VkInstance instance=null;VkDevice device=null;long allocator=0;
        try(MemoryStack stack=MemoryStack.stackPush()){
            VkApplicationInfo app=VkApplicationInfo.calloc(stack).sType$Default().pApplicationName(stack.UTF8("AliLauncher VMA241 host reference")).apiVersion(VK_API_VERSION_1_2);
            VkInstanceCreateInfo info=VkInstanceCreateInfo.calloc(stack).sType$Default().pApplicationInfo(app);PointerBuffer out=stack.callocPointer(1);check(vkCreateInstance(info,null,out),"host instance");instance=new VkInstance(out.get(0),info);
            IntBuffer count=stack.callocInt(1);check(vkEnumeratePhysicalDevices(instance,count,null),"physical count");require(count.get(0)>0,"host GPU exists");PointerBuffer devices=stack.mallocPointer(count.get(0));check(vkEnumeratePhysicalDevices(instance,count,devices),"physical list");VkPhysicalDevice physical=new VkPhysicalDevice(devices.get(0),instance);
            vkGetPhysicalDeviceQueueFamilyProperties(physical,count,null);VkQueueFamilyProperties.Buffer families=VkQueueFamilyProperties.calloc(count.get(0),stack);vkGetPhysicalDeviceQueueFamilyProperties(physical,count,families);int family=-1;for(int i=0;i<count.get(0);i++)if(families.get(i).queueCount()>0&&(families.get(i).queueFlags()&VK_QUEUE_GRAPHICS_BIT)!=0){family=i;break;}require(family>=0,"graphics queue");
            VkDeviceQueueCreateInfo.Buffer queue=VkDeviceQueueCreateInfo.calloc(1,stack);queue.get(0).sType$Default().queueFamilyIndex(family).pQueuePriorities(stack.floats(1f));VkDeviceCreateInfo di=VkDeviceCreateInfo.calloc(stack).sType$Default().pQueueCreateInfos(queue);check(vkCreateDevice(physical,di,null,out),"host device");device=new VkDevice(out.get(0),physical,di);
            VmaVulkanFunctions functions=VmaVulkanFunctions.calloc(stack).set(instance,device);VKCapabilitiesInstance cap=instance.getCapabilities();long expected=cap.vkGetPhysicalDeviceProperties2!=0?cap.vkGetPhysicalDeviceProperties2:cap.vkGetPhysicalDeviceProperties2KHR;require(expected!=0,"real host properties2 pointer");
            require(functions.vkGetPhysicalDeviceMemoryProperties2KHR()!=0,"memory properties2 present");
            if(!patched){require(functions.vkGetPhysicalDeviceProperties2KHR()==0,"original missing-pointer reproduction");System.out.println("VMA241_ORIGINAL_NULL_REPRODUCED checks="+checks+" nativeAbortNotInvoked=true");return;}
            require(functions.vkGetPhysicalDeviceProperties2KHR()==expected,"exact genuine properties2 pointer");
            // Execute the authentic client's allocator-creation method, not a
            // replacement game implementation or a manually repaired table.
            Class.forName("net.minecraft.SharedConstants").getMethod("tryDetectVersion").invoke(null);Class<?> backend=Class.forName("com.mojang.renderpearl.backend.vulkan.VulkanBackend");Method create=backend.getDeclaredMethod("createVma",VkDevice.class);create.setAccessible(true);
            try{allocator=(Long)create.invoke(null,device);}catch(InvocationTargetException failure){throw failure.getCause();}require(allocator!=0,"actual client created native allocator");
            for(int bytes:new int[]{4096,65536,262144}){
                LongBuffer buffer=stack.callocLong(1);PointerBuffer allocation=stack.callocPointer(1);VkBufferCreateInfo bi=VkBufferCreateInfo.calloc(stack).sType$Default().size(bytes).usage(VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_VERTEX_BUFFER_BIT).sharingMode(VK_SHARING_MODE_EXCLUSIVE);
                VmaAllocationCreateInfo ai=VmaAllocationCreateInfo.calloc(stack).usage(VMA_MEMORY_USAGE_AUTO).flags(VMA_ALLOCATION_CREATE_HOST_ACCESS_SEQUENTIAL_WRITE_BIT).requiredFlags(VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
                check(vmaCreateBuffer(allocator,bi,ai,buffer,allocation,null),"real VMA buffer");boolean mapped=false;
                try{check(vmaMapMemory(allocator,allocation.get(0),out),"real VMA mapping");mapped=true;long address=out.get(0);require(address!=0,"mapped storage");MemoryUtil.memPutInt(address,0x241abcd);MemoryUtil.memPutInt(address+bytes-4,~0x241abcd);vmaFlushAllocation(allocator,allocation.get(0),0,bytes);vmaInvalidateAllocation(allocator,allocation.get(0),0,bytes);require(MemoryUtil.memGetInt(address)==0x241abcd&&MemoryUtil.memGetInt(address+bytes-4)==~0x241abcd,"mapped buffer round trip");}
                finally{if(mapped)vmaUnmapMemory(allocator,allocation.get(0));vmaDestroyBuffer(allocator,buffer.get(0),allocation.get(0));}
            }
            System.out.println("VMA241_PATCHED_NATIVE_ALLOCATOR_PASSED checks="+checks+" actualClientCreateVma=true buffers=3 bytes=331776 simulatedGpu=false PS4=false");
        }finally{if(allocator!=0)vmaDestroyAllocator(allocator);if(device!=null)vkDestroyDevice(device,null);if(instance!=null)vkDestroyInstance(instance,null);}
    }
}
