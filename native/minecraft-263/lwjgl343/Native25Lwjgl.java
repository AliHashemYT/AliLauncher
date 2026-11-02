/* AliLauncher by AliHashemYT. Real LWJGL SDL/Vulkan bootstrap, not Minecraft.
 * The final presentation exercise uses the verified native render-pass helper
 * with the actual window created through LWJGL. Ownership stays in this class.
 */
import org.lwjgl.*;
import org.lwjgl.system.*;
import org.lwjgl.sdl.*;
import org.lwjgl.vulkan.*;
import java.nio.*;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.sdl.SDLInit.*;
import static org.lwjgl.sdl.SDLVideo.*;
import static org.lwjgl.sdl.SDLVulkan.*;
import static org.lwjgl.sdl.SDLError.*;
import static org.lwjgl.sdl.SDLVersion.*;
import static org.lwjgl.vulkan.VK10.*;
import static org.lwjgl.vulkan.VK11.*;
public final class Native25Lwjgl {
    private static native void phase(int value);
    private static native int prepare();
    private static native int present(long window);
    private static native boolean graphicsCleanupSafe();
    private static void require(boolean v,String reason){if(!v)throw new AssertionError(reason);}
    public static long run() throws Exception {
        try{return checked();}catch(Throwable t){t.printStackTrace();throw t;}
    }
    private static long checked() throws Exception {
        phase(301);require(Platform.get().name().equals("ORBIS"),"explicit Orbis platform");
        require(prepare()==0,"native GNM/VideoOut preparation");
        // The same major69 JNI/FFI/memory reference passes on PC. Its execution
        // here is genuinely the separately compiled Orbis native implementation.
        Lwjgl343Reference.main(new String[]{"jni"});phase(302);
        require(PAGE_SIZE==16384,"actual Orbis memory-page query");
        require(SDL_GetVersion()==3004014,"actual SDL3 version");
        require(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMEPAD),"SDL init: "+SDL_GetError());
        long window=0;boolean cleanupSafe=true;
        try{
            phase(303);window=SDL_CreateWindow("AliLauncher by AliHashemYT / Java25 + LWJGL",1280,720,SDL_WINDOW_VULKAN);
            require(window!=0,"LWJGL SDL window: "+SDL_GetError());
            try(MemoryStack stack=MemoryStack.stackPush()){
                IntBuffer w=stack.mallocInt(1),h=stack.mallocInt(1);
                require(SDL_GetWindowSizeInPixels(window,w,h)&&w.get(0)==1280&&h.get(0)==720,"actual pixel extent");
                require(SDL_Vulkan_GetVkGetInstanceProcAddr()!=0,"actual SDL Vulkan dispatch");
                PointerBuffer extensions=SDL_Vulkan_GetInstanceExtensions();require(extensions!=null&&extensions.remaining()>=2,"real WSI extensions");
                phase(304);
                VkApplicationInfo app=VkApplicationInfo.calloc(stack).sType$Default().pApplicationName(stack.UTF8("AliLauncher Java25 LWJGL")).apiVersion(VK_API_VERSION_1_1);
                VkInstanceCreateInfo info=VkInstanceCreateInfo.calloc(stack).sType$Default().pApplicationInfo(app).ppEnabledExtensionNames(extensions);
                PointerBuffer ptr=stack.mallocPointer(1);require(vkCreateInstance(info,null,ptr)==VK_SUCCESS,"real Java Vulkan instance");
                VkInstance instance=new VkInstance(ptr.get(0),info);
                try{
                    IntBuffer n=stack.mallocInt(1);require(vkEnumeratePhysicalDevices(instance,n,null)==VK_SUCCESS&&n.get(0)>0&&n.get(0)<9,"physical Vulkan devices");
                    PointerBuffer devices=stack.mallocPointer(n.get(0));require(vkEnumeratePhysicalDevices(instance,n,devices)==VK_SUCCESS,"device enumeration");
                    boolean amd=false;
                    for(int i=0;i<n.get(0);i++){
                        VkPhysicalDeviceProperties p=VkPhysicalDeviceProperties.calloc(stack);
                        vkGetPhysicalDeviceProperties(new VkPhysicalDevice(devices.get(i),instance),p);
                        if(p.vendorID()==0x1002&&p.deviceType()==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU&&p.deviceNameString().contains("Liverpool"))amd=true;
                    }
                    require(amd,"native AMD Liverpool, no software substitute");phase(305);
                }finally{vkDestroyInstance(instance,null);}
            }
            cleanupSafe=false;
            int presentation=present(window);cleanupSafe=graphicsCleanupSafe();
            require(presentation==0&&cleanupSafe,"native presentation on Java-created SDL window");phase(306);
        }finally{
            // A failed GPU fence must not cause Java to destroy a window whose
            // resources are still in flight. Process exit owns recovery then.
            if(cleanupSafe){if(window!=0)SDL_DestroyWindow(window);SDL_Quit();VK.destroy();}
            else System.err.println("ALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED_TO_PROCESS_EXIT");
        }
        require(org.lwjgl.system.orbis.OrbisLibrary.nstat(2)>10,"actual resolved native entries");
        phase(307);return 0x25_343_301L;
    }
}
