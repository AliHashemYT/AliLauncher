/* Original hardware-only Vulkan probe. Draw/readback stays separate from Java. */
#include "../probe.h"
#include "trace.h"
#include "probe_shaders.h"
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define W 64
#define H 64
int ps4java_gpu_hardware_identity(const VkPhysicalDeviceProperties* p){
    if(!p || p->vendorID!=0x1002 || p->deviceType!=VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU ||
       !memchr(p->deviceName,0,sizeof(p->deviceName)) || !strstr(p->deviceName,"Liverpool"))return 0;
    if(strstr(p->deviceName,"llvmpipe") || strstr(p->deviceName,"softpipe") || strstr(p->deviceName,"lavapipe") ||
       strstr(p->deviceName,"LLVM") || strstr(p->deviceName,"Software"))return 0;
    return p->apiVersion>=VK_API_VERSION_1_0;
}
static int memory_type(const VkPhysicalDeviceMemoryProperties* p,uint32_t bits,VkMemoryPropertyFlags flags){
    for(uint32_t i=0;i<p->memoryTypeCount;++i)if((bits&(1U<<i)) && (p->memoryTypes[i].propertyFlags&flags)==flags)return (int)i;
    return -1;
}
int ps4java_gpu_probe(Ps4JavaGpuReport* report){
    if(!report)return EINVAL;memset(report,0,sizeof(*report));report->code=ENOSYS;
#if !defined(__ORBIS__) || !defined(__PS4__)
    /* A desktop AMD GPU is not this native PS4 test. No host fallback. */
    report->software_rejected=1;return report->code;
#else
    report->native_build=1;ps4java_gpu_trace("probe-entered",0,0);VkResult code=VK_SUCCESS;VkInstance instance=VK_NULL_HANDLE;VkDevice device=VK_NULL_HANDLE;
    VkPhysicalDevice physical=VK_NULL_HANDLE;VkQueue queue=VK_NULL_HANDLE;VkImage image=VK_NULL_HANDLE;VkDeviceMemory image_memory=VK_NULL_HANDLE;
    VkBuffer vertex=VK_NULL_HANDLE,readback=VK_NULL_HANDLE;VkDeviceMemory vertex_memory=VK_NULL_HANDLE,readback_memory=VK_NULL_HANDLE;
    VkImageView view=VK_NULL_HANDLE;VkRenderPass renderpass=VK_NULL_HANDLE;VkFramebuffer framebuffer=VK_NULL_HANDLE;
    VkShaderModule vs=VK_NULL_HANDLE,fs=VK_NULL_HANDLE;VkPipelineLayout layout=VK_NULL_HANDLE;VkPipeline pipeline=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE;VkCommandBuffer commands=VK_NULL_HANDLE;VkFence fence=VK_NULL_HANDLE;void* mapped=NULL;
    VkExtensionProperties* extension_rows=NULL;
    VkPhysicalDeviceMemoryProperties memory;memset(&memory,0,sizeof(memory));uint32_t family=UINT32_MAX;
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PS4 Java native GPU probe",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo create={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    report->stage=1;ps4java_gpu_trace("before-vkCreateInstance",report->stage,code);code=vkCreateInstance(&create,NULL,&instance);ps4java_gpu_trace("after-vkCreateInstance",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    uint32_t count=0;ps4java_gpu_trace("before-vkEnumeratePhysicalDevices-count",report->stage,code);code=vkEnumeratePhysicalDevices(instance,&count,NULL);ps4java_gpu_trace("after-vkEnumeratePhysicalDevices-count",report->stage,code);if(code!=VK_SUCCESS || count<1 || count>8){code=VK_ERROR_INITIALIZATION_FAILED;goto cleanup;}
    VkPhysicalDevice choices[8];ps4java_gpu_trace("before-vkEnumeratePhysicalDevices-list",report->stage,code);code=vkEnumeratePhysicalDevices(instance,&count,choices);ps4java_gpu_trace("after-vkEnumeratePhysicalDevices-list",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    for(uint32_t i=0;i<count;++i){VkPhysicalDeviceProperties p;memset(&p,0,sizeof(p));ps4java_gpu_trace("before-vkGetPhysicalDeviceProperties",report->stage,code);vkGetPhysicalDeviceProperties(choices[i],&p);ps4java_gpu_trace("after-vkGetPhysicalDeviceProperties",report->stage,code);
        if(!ps4java_gpu_hardware_identity(&p))continue;physical=choices[i];report->device_selected=1;report->api_version=p.apiVersion;
        report->vendor_id=p.vendorID;report->device_id=p.deviceID;report->device_type=p.deviceType;memcpy(report->device_name,p.deviceName,sizeof(report->device_name));break;}
    if(!physical){report->software_rejected=1;code=VK_ERROR_INCOMPATIBLE_DRIVER;goto cleanup;}
    uint32_t extensions=0;ps4java_gpu_trace("before-vkEnumerateDeviceExtensions-count",report->stage,code);code=vkEnumerateDeviceExtensionProperties(physical,NULL,&extensions,NULL);ps4java_gpu_trace("after-vkEnumerateDeviceExtensions-count",report->stage,code);if(code!=VK_SUCCESS || extensions>512){code=VK_ERROR_INITIALIZATION_FAILED;goto cleanup;}
    extension_rows=(VkExtensionProperties*)calloc(extensions?extensions:1,sizeof(*extension_rows));
    if(!extension_rows){code=VK_ERROR_OUT_OF_HOST_MEMORY;goto cleanup;}
    ps4java_gpu_trace("before-vkEnumerateDeviceExtensions-list",report->stage,code);code=vkEnumerateDeviceExtensionProperties(physical,NULL,&extensions,extension_rows);ps4java_gpu_trace("after-vkEnumerateDeviceExtensions-list",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    for(uint32_t i=0;i<extensions;++i){const char* s=extension_rows[i].extensionName;
        if(!strcmp(s,"VK_EXT_transform_feedback"))report->zink_extension_mask|=1;
        if(!strcmp(s,"VK_EXT_conditional_rendering"))report->zink_extension_mask|=2;
        if(!strcmp(s,"VK_EXT_depth_clip_enable"))report->zink_extension_mask|=4;}
    uint32_t families=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&families,NULL);if(families<1 || families>16){code=VK_ERROR_INITIALIZATION_FAILED;goto cleanup;}
    VkQueueFamilyProperties queues[16];vkGetPhysicalDeviceQueueFamilyProperties(physical,&families,queues);
    for(uint32_t i=0;i<families;++i)if(queues[i].queueCount && (queues[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}
    if(family==UINT32_MAX){code=VK_ERROR_FEATURE_NOT_PRESENT;goto cleanup;}
    float priority=1.0f;VkDeviceQueueCreateInfo queue_info={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo device_info={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&queue_info};
    report->stage=2;ps4java_gpu_trace("before-vkCreateDevice",report->stage,code);code=vkCreateDevice(physical,&device_info,NULL,&device);ps4java_gpu_trace("after-vkCreateDevice",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    vkGetDeviceQueue(device,family,0,&queue);vkGetPhysicalDeviceMemoryProperties(physical,&memory);
    VkImageCreateInfo image_info={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,
        .extent={W,H,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_OPTIMAL,
        .usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
    report->stage=3;ps4java_gpu_trace("before-vkCreateImage",report->stage,code);code=vkCreateImage(device,&image_info,NULL,&image);ps4java_gpu_trace("after-vkCreateImage",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    VkMemoryRequirements requirement;vkGetImageMemoryRequirements(device,image,&requirement);int type=memory_type(&memory,requirement.memoryTypeBits,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    if(type<0){code=VK_ERROR_FEATURE_NOT_PRESENT;goto cleanup;}
    VkMemoryAllocateInfo allocation={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=requirement.size,.memoryTypeIndex=(uint32_t)type};
    code=vkAllocateMemory(device,&allocation,NULL,&image_memory);if(code!=VK_SUCCESS)goto cleanup;code=vkBindImageMemory(device,image,image_memory,0);if(code!=VK_SUCCESS)goto cleanup;
    VkImageViewCreateInfo view_info={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,
        .subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
    code=vkCreateImageView(device,&view_info,NULL,&view);if(code!=VK_SUCCESS)goto cleanup;
    const float vertices[15]={-1.f,-1.f,1.f,0.f,0.f, 3.f,-1.f,1.f,0.f,0.f, -1.f,3.f,1.f,0.f,0.f};
    VkBufferCreateInfo buffer={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=sizeof(vertices),.usage=VK_BUFFER_USAGE_VERTEX_BUFFER_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    code=vkCreateBuffer(device,&buffer,NULL,&vertex);if(code!=VK_SUCCESS)goto cleanup;vkGetBufferMemoryRequirements(device,vertex,&requirement);
    type=memory_type(&memory,requirement.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    if(type<0){code=VK_ERROR_FEATURE_NOT_PRESENT;goto cleanup;}allocation.allocationSize=requirement.size;allocation.memoryTypeIndex=(uint32_t)type;
    code=vkAllocateMemory(device,&allocation,NULL,&vertex_memory);if(code!=VK_SUCCESS)goto cleanup;code=vkBindBufferMemory(device,vertex,vertex_memory,0);if(code!=VK_SUCCESS)goto cleanup;
    code=vkMapMemory(device,vertex_memory,0,sizeof(vertices),0,&mapped);if(code!=VK_SUCCESS)goto cleanup;memcpy(mapped,vertices,sizeof(vertices));vkUnmapMemory(device,vertex_memory);mapped=NULL;
    buffer.size=W*H*4;buffer.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;code=vkCreateBuffer(device,&buffer,NULL,&readback);if(code!=VK_SUCCESS)goto cleanup;
    vkGetBufferMemoryRequirements(device,readback,&requirement);type=memory_type(&memory,requirement.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    if(type<0){code=VK_ERROR_FEATURE_NOT_PRESENT;goto cleanup;}allocation.allocationSize=requirement.size;allocation.memoryTypeIndex=(uint32_t)type;
    code=vkAllocateMemory(device,&allocation,NULL,&readback_memory);if(code!=VK_SUCCESS)goto cleanup;code=vkBindBufferMemory(device,readback,readback_memory,0);if(code!=VK_SUCCESS)goto cleanup;
    VkAttachmentDescription attachment={.format=VK_FORMAT_R8G8B8A8_UNORM,.samples=VK_SAMPLE_COUNT_1_BIT,.loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL};
    VkAttachmentReference color={0,VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};VkSubpassDescription subpass={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,.colorAttachmentCount=1,.pColorAttachments=&color};
    VkSubpassDependency dependency={.srcSubpass=0,.dstSubpass=VK_SUBPASS_EXTERNAL,.srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT,
        .srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT};
    VkRenderPassCreateInfo render_info={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,.attachmentCount=1,.pAttachments=&attachment,.subpassCount=1,.pSubpasses=&subpass,.dependencyCount=1,.pDependencies=&dependency};
    code=vkCreateRenderPass(device,&render_info,NULL,&renderpass);if(code!=VK_SUCCESS)goto cleanup;
    VkFramebufferCreateInfo frame_info={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,.renderPass=renderpass,.attachmentCount=1,.pAttachments=&view,.width=W,.height=H,.layers=1};
    code=vkCreateFramebuffer(device,&frame_info,NULL,&framebuffer);if(code!=VK_SUCCESS)goto cleanup;
    VkShaderModuleCreateInfo shader_info={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,.codeSize=sizeof(ps4java_gpu_vertex),.pCode=ps4java_gpu_vertex};
    report->stage=4;code=vkCreateShaderModule(device,&shader_info,NULL,&vs);if(code!=VK_SUCCESS)goto cleanup;shader_info.codeSize=sizeof(ps4java_gpu_fragment);shader_info.pCode=ps4java_gpu_fragment;
    code=vkCreateShaderModule(device,&shader_info,NULL,&fs);if(code!=VK_SUCCESS)goto cleanup;
    VkPipelineShaderStageCreateInfo shaders[2]={{.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=vs,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=fs,.pName="main"}};
    VkVertexInputBindingDescription binding={0,sizeof(float)*5,VK_VERTEX_INPUT_RATE_VERTEX};VkVertexInputAttributeDescription attributes[2]={{0,0,VK_FORMAT_R32G32_SFLOAT,0},{1,0,VK_FORMAT_R32G32B32_SFLOAT,sizeof(float)*2}};
    VkPipelineVertexInputStateCreateInfo input={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,.vertexBindingDescriptionCount=1,.pVertexBindingDescriptions=&binding,.vertexAttributeDescriptionCount=2,.pVertexAttributeDescriptions=attributes};
    VkPipelineInputAssemblyStateCreateInfo assembly={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,.topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={0,0,W,H,0,1};VkRect2D scissor={{0,0},{W,H}};VkPipelineViewportStateCreateInfo viewport_info={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,.viewportCount=1,.pViewports=&viewport,.scissorCount=1,.pScissors=&scissor};
    VkPipelineRasterizationStateCreateInfo raster={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,.polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,.frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1.f};
    VkPipelineMultisampleStateCreateInfo samples={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,.rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend_attachment={.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT};
    VkPipelineColorBlendStateCreateInfo blend={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,.attachmentCount=1,.pAttachments=&blend_attachment};
    VkPipelineLayoutCreateInfo layout_info={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};code=vkCreatePipelineLayout(device,&layout_info,NULL,&layout);if(code!=VK_SUCCESS)goto cleanup;
    VkGraphicsPipelineCreateInfo pipeline_info={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,.stageCount=2,.pStages=shaders,.pVertexInputState=&input,.pInputAssemblyState=&assembly,
        .pViewportState=&viewport_info,.pRasterizationState=&raster,.pMultisampleState=&samples,.pColorBlendState=&blend,.layout=layout,.renderPass=renderpass,.subpass=0};
    ps4java_gpu_trace("before-vkCreateGraphicsPipelines",report->stage,code);code=vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,1,&pipeline_info,NULL,&pipeline);ps4java_gpu_trace("after-vkCreateGraphicsPipelines",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    VkCommandPoolCreateInfo pool_info={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};code=vkCreateCommandPool(device,&pool_info,NULL,&pool);if(code!=VK_SUCCESS)goto cleanup;
    VkCommandBufferAllocateInfo command_info={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    code=vkAllocateCommandBuffers(device,&command_info,&commands);if(code!=VK_SUCCESS)goto cleanup;
    VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};code=vkBeginCommandBuffer(commands,&begin);if(code!=VK_SUCCESS)goto cleanup;
    VkClearValue clear={.color={{0.f,0.f,1.f,1.f}}};VkRenderPassBeginInfo pass={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,.renderPass=renderpass,.framebuffer=framebuffer,.renderArea={{0,0},{W,H}},.clearValueCount=1,.pClearValues=&clear};
    vkCmdBeginRenderPass(commands,&pass,VK_SUBPASS_CONTENTS_INLINE);vkCmdBindPipeline(commands,VK_PIPELINE_BIND_POINT_GRAPHICS,pipeline);VkDeviceSize offset=0;vkCmdBindVertexBuffers(commands,0,1,&vertex,&offset);vkCmdDraw(commands,3,1,0,0);vkCmdEndRenderPass(commands);
    VkBufferImageCopy copy={.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent={W,H,1}};vkCmdCopyImageToBuffer(commands,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,readback,1,&copy);
    VkBufferMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=readback,.offset=0,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(commands,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,1,&barrier,0,NULL);code=vkEndCommandBuffer(commands);if(code!=VK_SUCCESS)goto cleanup;
    VkFenceCreateInfo fence_info={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};code=vkCreateFence(device,&fence_info,NULL,&fence);if(code!=VK_SUCCESS)goto cleanup;
    VkSubmitInfo submission={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&commands};report->stage=5;
    ps4java_gpu_trace("before-vkQueueSubmit",report->stage,code);code=vkQueueSubmit(queue,1,&submission,fence);ps4java_gpu_trace("after-vkQueueSubmit",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;report->draw_submitted=1;
    ps4java_gpu_trace("before-vkWaitForFences",report->stage,code);code=vkWaitForFences(device,1,&fence,VK_TRUE,2000000000ULL);ps4java_gpu_trace("after-vkWaitForFences",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;report->draw_completed=1;
    report->stage=6;ps4java_gpu_trace("before-vkMapMemory-readback",report->stage,code);code=vkMapMemory(device,readback_memory,0,W*H*4,0,&mapped);ps4java_gpu_trace("after-vkMapMemory-readback",report->stage,code);if(code!=VK_SUCCESS)goto cleanup;
    const uint32_t indexes[4]={W/4+(H/4)*W,3*W/4+(H/4)*W,W/4+(3*H/4)*W,3*W/4+(3*H/4)*W};
    report->readback_verified=1;for(int i=0;i<4;++i){uint8_t* p=(uint8_t*)mapped+indexes[i]*4;
        report->sampled_rgba[i]=(uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;
        if(p[0]<250 || p[1]>4 || p[2]>4 || p[3]<250)report->readback_verified=0;}
    vkUnmapMemory(device,readback_memory);mapped=NULL;if(!report->readback_verified)code=VK_ERROR_UNKNOWN;
cleanup:
    ps4java_gpu_trace("before-cleanup",report->stage,code);
    free(extension_rows);extension_rows=NULL;
    /* Timeout keeps in-flight objects alive. Unbounded device-idle waits cannot
     * safely turn an unknown GPU completion into a clean resource handoff. */
    if(report->draw_submitted && !report->draw_completed){report->code=code;return code;}
    if(device){if(fence)vkDestroyFence(device,fence,NULL);if(pool)vkDestroyCommandPool(device,pool,NULL);if(pipeline)vkDestroyPipeline(device,pipeline,NULL);
        if(layout)vkDestroyPipelineLayout(device,layout,NULL);if(fs)vkDestroyShaderModule(device,fs,NULL);if(vs)vkDestroyShaderModule(device,vs,NULL);
        if(framebuffer)vkDestroyFramebuffer(device,framebuffer,NULL);if(renderpass)vkDestroyRenderPass(device,renderpass,NULL);if(view)vkDestroyImageView(device,view,NULL);
        if(readback)vkDestroyBuffer(device,readback,NULL);if(readback_memory)vkFreeMemory(device,readback_memory,NULL);if(vertex)vkDestroyBuffer(device,vertex,NULL);
        if(vertex_memory)vkFreeMemory(device,vertex_memory,NULL);if(image)vkDestroyImage(device,image,NULL);if(image_memory)vkFreeMemory(device,image_memory,NULL);vkDestroyDevice(device,NULL);}
    if(instance)vkDestroyInstance(instance,NULL);report->cleanup_complete=1;report->code=code;return code;
#endif
}
