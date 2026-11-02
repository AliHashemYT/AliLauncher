/* AliLauncher — created and maintained by AliHashemYT.
 * Original integration probe. LWJGL, SDL, Mesa and OpenJDK retain their notices.
 * Java owns every Vulkan draw/present/resource call. Native callbacks only
 * prepare Orbis services, observe actual VideoOut ACKs and write bounded logs.
 * This deliberately tests no Minecraft files, accounts or worlds.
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
import static org.lwjgl.sdl.SDLEvents.*;
import static org.lwjgl.vulkan.VK10.*;
import static org.lwjgl.vulkan.VK11.*;
import static org.lwjgl.vulkan.KHRSurface.*;
import static org.lwjgl.vulkan.KHRSwapchain.*;

public final class Native25Lwjgl {
    private static native void phase(int value);
    private static native void marker(String stage,int value,int code);
    private static native int prepare();
    private static native int waitFrames(int count);
    private static native int finish(int code,int vendor,int frames,int draws,long elapsedUs,boolean cleanup);
    private static native boolean graphicsCleanupSafe();
    private static void require(boolean v,String reason){if(!v)throw new AssertionError(reason);}
    private static void check(int code,String call){
        if(code!=VK_SUCCESS)marker("Vulkan-call-failed",0,code);
        require(code==VK_SUCCESS,call+" VkResult="+code);
    }
    // currentExtent UINT32_MAX/UINT32_MAX delegates size selection to the
    // application. Keep unsigned Vulkan bounds intact instead of assuming a
    // fixed desktop surface. No native calls: the same selector is PC-tested.
    static int[] chooseExtent(int currentW,int currentH,int minW,int minH,int maxW,int maxH,int requestedW,int requestedH){
        boolean variableW=currentW==-1,variableH=currentH==-1;
        require(variableW==variableH,"WSI mixed undefined extent sentinel");
        long loW=Integer.toUnsignedLong(minW),loH=Integer.toUnsignedLong(minH);
        long hiW=Integer.toUnsignedLong(maxW),hiH=Integer.toUnsignedLong(maxH);
        require(loW>0&&loH>0&&loW<=hiW&&loH<=hiH,"WSI invalid extent limits");
        int chosenW=variableW?requestedW:currentW,chosenH=variableH?requestedH:currentH;
        long width=Integer.toUnsignedLong(chosenW),height=Integer.toUnsignedLong(chosenH);
        require(width>0&&height>0&&width!=0xffffffffL&&height!=0xffffffffL,"WSI invalid chosen extent");
        require(width>=loW&&height>=loH&&width<=hiW&&height<=hiH,"WSI requested/fixed extent outside advertised limits");
        return new int[]{chosenW,chosenH};
    }
    private static final int W=1280,H=720;
    private VkInstance instance;
    private VkPhysicalDevice physical;
    private VkDevice device;
    private VkQueue queue;
    private VkCommandBuffer command;
    private long surface,swap,pass,pool,acquire,fence,layout,pipeline,vertexShader,fragmentShader,buffer,memory;
    private long[] images,views,frames,rendered;
    private int vendor,presented,draws;
    private boolean gpuTouched,acquisitionPending,commandPending,presentPending,cleanup=true;

    public static long run() throws Exception {
        try{return new Native25Lwjgl().checked();}catch(Throwable t){t.printStackTrace();throw t;}
    }
    private long checked() throws Exception {
        phase(301);require(Platform.get().name().equals("ORBIS"),"explicit Orbis platform");
        require(prepare()==0,"native GNM/VideoOut preparation");
        Lwjgl343Reference.main(new String[]{"jni"});phase(302);
        require(PAGE_SIZE==16384,"actual Orbis page size");
        require(SDL_GetVersion()==3004014,"actual SDL3 version");
        require(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_GAMEPAD),"SDL init: "+SDL_GetError());
        long window=0,began=System.nanoTime();int code=1;Throwable firstFailure=null;
        try {
            phase(303);window=SDL_CreateWindow("AliLauncher by AliHashemYT / Java Vulkan",W,H,SDL_WINDOW_VULKAN);
            require(window!=0,"LWJGL SDL window: "+SDL_GetError());
            try(MemoryStack s=MemoryStack.stackPush()) {
                IntBuffer w=s.mallocInt(1),h=s.mallocInt(1);
                require(SDL_GetWindowSizeInPixels(window,w,h)&&w.get(0)==W&&h.get(0)==H,"actual window extent");
                marker("SDL-pixel-width",w.get(0),0);marker("SDL-pixel-height",h.get(0),0);
                phase(304);initialize(s,window,w.get(0),h.get(0));phase(305);resources(s);
            }
            phase(306);drawLoop();code=0;
        } catch(Throwable failure) {
            firstFailure=failure;throw failure;
        } finally {
            try {
                destroy();
                if(cleanup) {
                    if(window!=0)SDL_DestroyWindow(window);
                    SDL_Quit();VK.destroy();
                } else System.err.println("ALI25_LWJGL_UNSAFE_GPU_CLEANUP_DEFERRED");
                int observed=finish(code,vendor,presented,draws,(System.nanoTime()-began)/1000,cleanup);
                require(observed==0&&cleanup&&graphicsCleanupSafe(),"Java Vulkan/VideoOut completion code="+observed);
            } catch(Throwable cleanupFailure) {
                if(firstFailure!=null)firstFailure.addSuppressed(cleanupFailure);
                else throw cleanupFailure;
            }
        }
        phase(307);
        System.out.println("ALI25_JAVA_VULKAN_DRAW_OK frames="+presented+" draws="+draws+" cleanup=1");
        return 0x25_343_301L;
    }
    private void initialize(MemoryStack s,long window,int pixelW,int pixelH) {
        marker("Vulkan-bootstrap-begin",0,0);
        require(SDL_Vulkan_GetVkGetInstanceProcAddr()!=0,"SDL Vulkan dispatch");
        PointerBuffer extensions=SDL_Vulkan_GetInstanceExtensions();
        require(extensions!=null&&extensions.remaining()>=2,"real WSI extensions");
        VkApplicationInfo app=VkApplicationInfo.calloc(s).sType$Default().pApplicationName(s.UTF8("AliLauncher Java Vulkan")).apiVersion(VK_API_VERSION_1_1);
        VkInstanceCreateInfo info=VkInstanceCreateInfo.calloc(s).sType$Default().pApplicationInfo(app).ppEnabledExtensionNames(extensions);
        marker("Vulkan-instance-begin",0,0);
        PointerBuffer ptr=s.mallocPointer(1);check(vkCreateInstance(info,null,ptr),"vkCreateInstance");instance=new VkInstance(ptr.get(0),info);
        marker("Vulkan-instance-created",0,0);
        marker("Vulkan-surface-begin",0,0);
        LongBuffer out=s.mallocLong(1);require(SDL_Vulkan_CreateSurface(window,instance,null,out),"SDL surface: "+SDL_GetError());surface=out.get(0);
        marker("Vulkan-surface-created",0,0);
        IntBuffer n=s.mallocInt(1);check(vkEnumeratePhysicalDevices(instance,n,null),"count physical devices");require(n.get(0)>0&&n.get(0)<9,"device count");
        PointerBuffer devices=s.mallocPointer(n.get(0));check(vkEnumeratePhysicalDevices(instance,n,devices),"enumerate devices");
        for(int i=0;i<devices.remaining();i++) {
            VkPhysicalDevice d=new VkPhysicalDevice(devices.get(i),instance);
            VkPhysicalDeviceProperties p=VkPhysicalDeviceProperties.calloc(s);vkGetPhysicalDeviceProperties(d,p);
            if(p.vendorID()==0x1002&&p.deviceType()==VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU&&p.deviceNameString().contains("LIVERPOOL")){physical=d;vendor=p.vendorID();break;}
        }
        require(physical!=null,"actual AMD Liverpool GPU");marker("Vulkan-physical-device-selected",vendor,0);
        vkGetPhysicalDeviceQueueFamilyProperties(physical,n,null);require(n.get(0)>0&&n.get(0)<=32,"queue family count");
        VkQueueFamilyProperties.Buffer families=VkQueueFamilyProperties.calloc(n.get(0),s);vkGetPhysicalDeviceQueueFamilyProperties(physical,n,families);
        int family=-1;
        for(int i=0;i<n.get(0);i++) {
            IntBuffer supported=s.callocInt(1);check(vkGetPhysicalDeviceSurfaceSupportKHR(physical,i,surface,supported),"surface support");
            if((families.get(i).queueFlags()&VK_QUEUE_GRAPHICS_BIT)!=0&&supported.get(0)!=0){family=i;break;}
        }
        require(family>=0,"graphics/present queue");
        VkDeviceQueueCreateInfo.Buffer queues=VkDeviceQueueCreateInfo.calloc(1,s).sType$Default().queueFamilyIndex(family).pQueuePriorities(s.floats(1));
        VkDeviceCreateInfo di=VkDeviceCreateInfo.calloc(s).sType$Default().pQueueCreateInfos(queues).ppEnabledExtensionNames(s.pointers(s.UTF8(VK_KHR_SWAPCHAIN_EXTENSION_NAME)));
        marker("Vulkan-device-begin",family,0);
        check(vkCreateDevice(physical,di,null,ptr),"vkCreateDevice");device=new VkDevice(ptr.get(0),physical,di);
        marker("Vulkan-device-created",family,0);
        vkGetDeviceQueue(device,family,0,ptr);queue=new VkQueue(ptr.get(0),device);
        marker("Vulkan-surface-capabilities-begin",0,0);
        VkSurfaceCapabilitiesKHR caps=VkSurfaceCapabilitiesKHR.calloc(s);check(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(physical,surface,caps),"surface capabilities");
        int cw=caps.currentExtent().width(),ch=caps.currentExtent().height();
        int minW=caps.minImageExtent().width(),minH=caps.minImageExtent().height();
        int maxW=caps.maxImageExtent().width(),maxH=caps.maxImageExtent().height();
        marker("WSI-current-width",cw,0);marker("WSI-current-height",ch,0);
        marker("WSI-min-width",minW,0);marker("WSI-min-height",minH,0);
        marker("WSI-max-width",maxW,0);marker("WSI-max-height",maxH,0);
        System.out.println("ALI25_WSI_CAPS current="+Integer.toUnsignedString(cw)+"x"+Integer.toUnsignedString(ch)
            +" min="+Integer.toUnsignedString(minW)+"x"+Integer.toUnsignedString(minH)
            +" max="+Integer.toUnsignedString(maxW)+"x"+Integer.toUnsignedString(maxH)
            +" requested="+pixelW+"x"+pixelH);
        int[] selected=chooseExtent(cw,ch,minW,minH,maxW,maxH,pixelW,pixelH);
        marker("WSI-chosen-width",selected[0],0);marker("WSI-chosen-height",selected[1],0);
        require(selected[0]==W&&selected[1]==H,"WSI chosen extent differs from the isolated 1280x720 probe; no swapchain created");
        System.out.println("ALI25_WSI_SELECTED "+selected[0]+"x"+selected[1]+" variable="+(cw==-1&&ch==-1));
        require((caps.supportedUsageFlags()&VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT)!=0,"color attachment support");
        check(vkGetPhysicalDeviceSurfaceFormatsKHR(physical,surface,n,null),"count formats");require(n.get(0)>0&&n.get(0)<=64,"format count");
        VkSurfaceFormatKHR.Buffer formats=VkSurfaceFormatKHR.calloc(n.get(0),s);check(vkGetPhysicalDeviceSurfaceFormatsKHR(physical,surface,n,formats),"surface formats");
        int format=formats.get(0).format(),space=formats.get(0).colorSpace();
        for(int i=0;i<n.get(0);i++)if(formats.get(i).format()==VK_FORMAT_R8G8B8A8_SRGB){format=formats.get(i).format();space=formats.get(i).colorSpace();break;}
        if(format==VK_FORMAT_UNDEFINED)format=VK_FORMAT_R8G8B8A8_SRGB;
        int count=Math.max(2,caps.minImageCount());if(caps.maxImageCount()!=0)count=Math.min(count,caps.maxImageCount());
        int alpha=0;for(int bit:new int[]{VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR,VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR})if((caps.supportedCompositeAlpha()&bit)!=0){alpha=bit;break;}
        require(alpha!=0,"composite alpha");
        VkSwapchainCreateInfoKHR sc=VkSwapchainCreateInfoKHR.calloc(s).sType$Default().surface(surface).minImageCount(count).imageFormat(format).imageColorSpace(space)
            .imageExtent(e->e.set(W,H)).imageArrayLayers(1).imageUsage(VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT).imageSharingMode(VK_SHARING_MODE_EXCLUSIVE)
            .preTransform(caps.currentTransform()).compositeAlpha(alpha).presentMode(VK_PRESENT_MODE_FIFO_KHR).clipped(true);
        marker("Vulkan-swapchain-begin",count,0);
        check(vkCreateSwapchainKHR(device,sc,null,out),"vkCreateSwapchainKHR");swap=out.get(0);
        marker("Vulkan-swapchain-created",count,0);
        check(vkGetSwapchainImagesKHR(device,swap,n,null),"count images");require(n.get(0)>=2&&n.get(0)<=8,"swapchain image count");
        LongBuffer imgs=s.mallocLong(n.get(0));check(vkGetSwapchainImagesKHR(device,swap,n,imgs),"swapchain images");
        images=new long[n.get(0)];imgs.get(images);views=new long[images.length];frames=new long[images.length];rendered=new long[images.length];
        marker("Vulkan-swapchain-image-count",images.length,0);
        System.out.println("ALI25_SWAPCHAIN images="+images.length+" extent="+sc.imageExtent().width()+"x"+sc.imageExtent().height());
        VkAttachmentDescription.Buffer attachment=VkAttachmentDescription.calloc(1,s).format(format).samples(VK_SAMPLE_COUNT_1_BIT).loadOp(VK_ATTACHMENT_LOAD_OP_CLEAR).storeOp(VK_ATTACHMENT_STORE_OP_STORE)
            .stencilLoadOp(VK_ATTACHMENT_LOAD_OP_DONT_CARE).stencilStoreOp(VK_ATTACHMENT_STORE_OP_DONT_CARE).initialLayout(VK_IMAGE_LAYOUT_UNDEFINED).finalLayout(VK_IMAGE_LAYOUT_PRESENT_SRC_KHR);
        VkAttachmentReference.Buffer ref=VkAttachmentReference.calloc(1,s).attachment(0).layout(VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL);
        VkSubpassDescription.Buffer sub=VkSubpassDescription.calloc(1,s).pipelineBindPoint(VK_PIPELINE_BIND_POINT_GRAPHICS).colorAttachmentCount(1).pColorAttachments(ref);
        VkSubpassDependency.Buffer dep=VkSubpassDependency.calloc(1,s).srcSubpass(VK_SUBPASS_EXTERNAL).dstSubpass(0).srcStageMask(VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT)
            .dstStageMask(VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT).dstAccessMask(VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT);
        check(vkCreateRenderPass(device,VkRenderPassCreateInfo.calloc(s).sType$Default().pAttachments(attachment).pSubpasses(sub).pDependencies(dep),null,out),"render pass");pass=out.get(0);
        for(int i=0;i<images.length;i++) {
            VkImageViewCreateInfo vi=VkImageViewCreateInfo.calloc(s).sType$Default().image(images[i]).viewType(VK_IMAGE_VIEW_TYPE_2D).format(format)
                .subresourceRange(r->r.aspectMask(VK_IMAGE_ASPECT_COLOR_BIT).baseMipLevel(0).levelCount(1).baseArrayLayer(0).layerCount(1));
            check(vkCreateImageView(device,vi,null,out),"image view");views[i]=out.get(0);
            check(vkCreateFramebuffer(device,VkFramebufferCreateInfo.calloc(s).sType$Default().renderPass(pass).pAttachments(s.longs(views[i])).width(W).height(H).layers(1),null,out),"framebuffer");frames[i]=out.get(0);
        }
        check(vkCreateCommandPool(device,VkCommandPoolCreateInfo.calloc(s).sType$Default().queueFamilyIndex(family).flags(VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT),null,out),"command pool");pool=out.get(0);
        check(vkAllocateCommandBuffers(device,VkCommandBufferAllocateInfo.calloc(s).sType$Default().commandPool(pool).level(VK_COMMAND_BUFFER_LEVEL_PRIMARY).commandBufferCount(1),ptr),"command buffer");command=new VkCommandBuffer(ptr.get(0),device);
        VkSemaphoreCreateInfo si=VkSemaphoreCreateInfo.calloc(s).sType$Default();check(vkCreateSemaphore(device,si,null,out),"acquire semaphore");acquire=out.get(0);
        // Per-image present semaphores: reacquisition protects their reuse.
        // A rendering fence alone does not retire presentation's semaphore wait.
        for(int i=0;i<rendered.length;i++){check(vkCreateSemaphore(device,si,null,out),"rendered semaphore");rendered[i]=out.get(0);}
        check(vkCreateFence(device,VkFenceCreateInfo.calloc(s).sType$Default(),null,out),"fence");fence=out.get(0);
    }
    private long shader(MemoryStack s,int[] words) {
        ByteBuffer code=s.malloc(words.length*4);code.asIntBuffer().put(words);
        LongBuffer out=s.mallocLong(1);check(vkCreateShaderModule(device,VkShaderModuleCreateInfo.calloc(s).sType$Default().pCode(code),null,out),"SPIR-V shader module");return out.get(0);
    }
    private void resources(MemoryStack s) {
        marker("Vulkan-pipeline-begin",0,0);
        vertexShader=shader(s,ShaderWords.VERTEX);fragmentShader=shader(s,ShaderWords.FRAGMENT);
        LongBuffer out=s.mallocLong(1);check(vkCreatePipelineLayout(device,VkPipelineLayoutCreateInfo.calloc(s).sType$Default(),null,out),"pipeline layout");layout=out.get(0);
        VkPipelineShaderStageCreateInfo.Buffer stages=VkPipelineShaderStageCreateInfo.calloc(2,s);
        stages.get(0).sType$Default().stage(VK_SHADER_STAGE_VERTEX_BIT).module(vertexShader).pName(s.UTF8("main"));
        stages.get(1).sType$Default().stage(VK_SHADER_STAGE_FRAGMENT_BIT).module(fragmentShader).pName(s.UTF8("main"));
        VkVertexInputBindingDescription.Buffer binding=VkVertexInputBindingDescription.calloc(1,s).binding(0).stride(20).inputRate(VK_VERTEX_INPUT_RATE_VERTEX);
        VkVertexInputAttributeDescription.Buffer attrs=VkVertexInputAttributeDescription.calloc(2,s);
        attrs.get(0).location(0).binding(0).format(VK_FORMAT_R32G32_SFLOAT).offset(0);
        attrs.get(1).location(1).binding(0).format(VK_FORMAT_R32G32B32_SFLOAT).offset(8);
        VkPipelineVertexInputStateCreateInfo vi=VkPipelineVertexInputStateCreateInfo.calloc(s).sType$Default().pVertexBindingDescriptions(binding).pVertexAttributeDescriptions(attrs);
        VkPipelineInputAssemblyStateCreateInfo ia=VkPipelineInputAssemblyStateCreateInfo.calloc(s).sType$Default().topology(VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST);
        VkViewport.Buffer viewport=VkViewport.calloc(1,s).x(0).y(0).width(W).height(H).minDepth(0).maxDepth(1);
        VkRect2D.Buffer scissor=VkRect2D.calloc(1,s);scissor.get(0).offset(o->o.set(0,0)).extent(e->e.set(W,H));
        VkPipelineViewportStateCreateInfo vp=VkPipelineViewportStateCreateInfo.calloc(s).sType$Default().pViewports(viewport).pScissors(scissor);
        VkPipelineRasterizationStateCreateInfo raster=VkPipelineRasterizationStateCreateInfo.calloc(s).sType$Default().polygonMode(VK_POLYGON_MODE_FILL).cullMode(VK_CULL_MODE_NONE).frontFace(VK_FRONT_FACE_COUNTER_CLOCKWISE).lineWidth(1);
        VkPipelineMultisampleStateCreateInfo samples=VkPipelineMultisampleStateCreateInfo.calloc(s).sType$Default().rasterizationSamples(VK_SAMPLE_COUNT_1_BIT);
        VkPipelineColorBlendAttachmentState.Buffer color=VkPipelineColorBlendAttachmentState.calloc(1,s).colorWriteMask(VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT);
        VkPipelineColorBlendStateCreateInfo blend=VkPipelineColorBlendStateCreateInfo.calloc(s).sType$Default().pAttachments(color);
        VkGraphicsPipelineCreateInfo.Buffer pi=VkGraphicsPipelineCreateInfo.calloc(1,s).sType$Default().pStages(stages).pVertexInputState(vi).pInputAssemblyState(ia)
            .pViewportState(vp).pRasterizationState(raster).pMultisampleState(samples).pColorBlendState(blend).layout(layout).renderPass(pass).subpass(0);
        check(vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,pi,null,out),"graphics pipeline");pipeline=out.get(0);
        marker("Vulkan-pipeline-created",0,0);
        check(vkCreateBuffer(device,VkBufferCreateInfo.calloc(s).sType$Default().size(60).usage(VK_BUFFER_USAGE_VERTEX_BUFFER_BIT).sharingMode(VK_SHARING_MODE_EXCLUSIVE),null,out),"vertex buffer");buffer=out.get(0);
        VkMemoryRequirements req=VkMemoryRequirements.calloc(s);vkGetBufferMemoryRequirements(device,buffer,req);
        VkPhysicalDeviceMemoryProperties properties=VkPhysicalDeviceMemoryProperties.calloc(s);vkGetPhysicalDeviceMemoryProperties(physical,properties);
        int type=-1,flags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
        for(int i=0;i<properties.memoryTypeCount();i++)if((req.memoryTypeBits()&(1<<i))!=0&&(properties.memoryTypes(i).propertyFlags()&flags)==flags){type=i;break;}
        require(type>=0,"host coherent vertex allocation");check(vkAllocateMemory(device,VkMemoryAllocateInfo.calloc(s).sType$Default().allocationSize(req.size()).memoryTypeIndex(type),null,out),"vertex memory");memory=out.get(0);
        check(vkBindBufferMemory(device,buffer,memory,0),"bind vertex memory");PointerBuffer mapped=s.mallocPointer(1);check(vkMapMemory(device,memory,0,60,0,mapped),"map vertex memory");
        try {memFloatBuffer(mapped.get(0),15).put(new float[]{-.65f,.65f,0,1,.45f, .65f,.65f,0,.75f,1, 0,-.65f,1,1,1});}finally{vkUnmapMemory(device,memory);}
        marker("Vulkan-vertex-upload-complete",60,0);
    }
    private void drawLoop() {
        long began=System.nanoTime();
        do {
            try(MemoryStack s=MemoryStack.stackPush()) {
                SDL_PumpEvents();IntBuffer index=s.mallocInt(1);
                if(presented==0)marker("Vulkan-first-acquire-begin",0,0);
                acquisitionPending=true;
                check(vkAcquireNextImageKHR(device,swap,2_000_000_000L,acquire,VK_NULL_HANDLE,index),"acquire image");require(index.get(0)>=0&&index.get(0)<frames.length,"acquired index");
                check(vkResetCommandBuffer(command,0),"reset command buffer");check(vkBeginCommandBuffer(command,VkCommandBufferBeginInfo.calloc(s).sType$Default().flags(VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT)),"begin commands");
                int phase=(int)((System.nanoTime()-began)/2_000_000_000L)%4;
                VkClearValue.Buffer clear=VkClearValue.calloc(1,s);clear.get(0).color().float32(0,phase==0?.65f:.025f).float32(1,phase==1?.65f:.04f).float32(2,phase==2?.65f:.08f).float32(3,1);
                VkRenderPassBeginInfo rp=VkRenderPassBeginInfo.calloc(s).sType$Default().renderPass(pass).framebuffer(frames[index.get(0)]).renderArea(r->r.offset(o->o.set(0,0)).extent(e->e.set(W,H))).pClearValues(clear);
                vkCmdBeginRenderPass(command,rp,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(command,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);
                vkCmdBindVertexBuffers(command,0,s.longs(buffer),s.longs(0));vkCmdDraw(command,3,1,0,0);vkCmdEndRenderPass(command);check(vkEndCommandBuffer(command),"end commands");
                VkSubmitInfo.Buffer submit=VkSubmitInfo.calloc(1,s).sType$Default().pWaitSemaphores(s.longs(acquire)).pWaitDstStageMask(s.ints(VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT)).pCommandBuffers(s.pointers(command.address())).pSignalSemaphores(s.longs(rendered[index.get(0)]));
                if(presented==0)marker("Vulkan-first-submit-begin",0,0);
                gpuTouched=true;commandPending=true;
                check(vkQueueSubmit(queue,submit,fence),"submit Java draw");check(vkWaitForFences(device,fence,true,2_000_000_000L),"wait draw fence");
                acquisitionPending=false;commandPending=false;
                if(presented==0)marker("Vulkan-first-draw-completed",0,0);
                VkPresentInfoKHR present=VkPresentInfoKHR.calloc(s).sType$Default().pWaitSemaphores(s.longs(rendered[index.get(0)])).swapchainCount(1).pSwapchains(s.longs(swap)).pImageIndices(index);
                if(presented==0)marker("Vulkan-first-present-begin",0,0);
                presentPending=true;check(vkQueuePresentKHR(queue,present),"present Java draw");presented++;draws++;
                require(waitFrames(presented)==0,"real PS4 VideoOut acknowledgement");
                presentPending=false;
                if(presented==1)marker("VideoOut-first-present-acknowledged",1,0);
                check(vkResetFences(device,fence),"reset draw fence");
            }
        } while(System.nanoTime()-began<12_000_000_000L);
        require(presented>=4&&draws==presented,"multiple real Java draws");
    }
    private void destroy() {
        marker("Java-graphics-cleanup-begin",presented,0);
        // The JVM process will own resources until exit if completion is unsafe.
        // Never destroy a swapchain or free GPU memory after an uncertain wait.
        if(acquisitionPending||commandPending||presentPending){cleanup=false;return;}
        if(device!=null&&gpuTouched&&vkDeviceWaitIdle(device)!=VK_SUCCESS){cleanup=false;return;}
        if(device!=null) {
            if(fence!=0)vkDestroyFence(device,fence,null);if(rendered!=null)for(long semaphore:rendered)if(semaphore!=0)vkDestroySemaphore(device,semaphore,null);if(acquire!=0)vkDestroySemaphore(device,acquire,null);
            if(pool!=0)vkDestroyCommandPool(device,pool,null);
            if(pipeline!=0)vkDestroyPipeline(device,pipeline,null);if(layout!=0)vkDestroyPipelineLayout(device,layout,null);
            if(vertexShader!=0)vkDestroyShaderModule(device,vertexShader,null);if(fragmentShader!=0)vkDestroyShaderModule(device,fragmentShader,null);
            if(buffer!=0)vkDestroyBuffer(device,buffer,null);if(memory!=0)vkFreeMemory(device,memory,null);
            if(frames!=null)for(long f:frames)if(f!=0)vkDestroyFramebuffer(device,f,null);
            if(views!=null)for(long v:views)if(v!=0)vkDestroyImageView(device,v,null);
            if(pass!=0)vkDestroyRenderPass(device,pass,null);if(swap!=0)vkDestroySwapchainKHR(device,swap,null);vkDestroyDevice(device,null);
        }
        if(surface!=0)SDL_Vulkan_DestroySurface(instance,surface,null);if(instance!=null)vkDestroyInstance(instance,null);
        marker("Java-graphics-cleanup-complete",presented,0);
    }
}
