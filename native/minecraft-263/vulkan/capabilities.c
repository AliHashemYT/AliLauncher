/* AliLauncher by AliHashemYT: actual driver queries, never invented support. */
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
void ali263_capabilities(VkPhysicalDevice physical){
    const char *prefix=getenv("ALI263_PROBE_PREFIX");if(!prefix||strncmp(prefix,"/data/ps4java/port263/p263-",27))return;
    char path[320];if(snprintf(path,sizeof(path),"%s-capabilities.json",prefix)>=(int)sizeof(path))return;
    FILE *f=fopen(path,"wb");if(!f)return;
    VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(physical,&p);
    VkPhysicalDeviceFeatures features;vkGetPhysicalDeviceFeatures(physical,&features);
    VkPhysicalDeviceMemoryProperties memory;vkGetPhysicalDeviceMemoryProperties(physical,&memory);
    VkPhysicalDeviceVulkan12Features v12={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};
    VkPhysicalDeviceVulkan13Features v13={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_3_FEATURES};
    VkPhysicalDeviceFeatures2 query={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2};
    if(p.apiVersion>=VK_API_VERSION_1_2){query.pNext=&v12;if(p.apiVersion>=VK_API_VERSION_1_3)v12.pNext=&v13;vkGetPhysicalDeviceFeatures2(physical,&query);}
    fprintf(f,"{\"schema\":1,\"target\":\"Minecraft Java 26.3 port investigation\",\"apiVersion\":%u,\"vendorId\":%u,\"deviceId\":%u,\"maxImageDimension2D\":%u,\"maxMemoryAllocationCount\":%u,\"timestampPeriod\":%.6f,\"features\":{\"multiDrawIndirect\":%s,\"drawIndirectFirstInstance\":%s,\"fillModeNonSolid\":%s,\"samplerAnisotropy\":%s,\"shaderInt64\":%s,\"timelineSemaphore\":%s,\"bufferDeviceAddress\":%s,\"dynamicRendering\":%s,\"synchronization2\":%s},\"memoryHeaps\":[",
        p.apiVersion,p.vendorID,p.deviceID,p.limits.maxImageDimension2D,p.limits.maxMemoryAllocationCount,p.limits.timestampPeriod,
        features.multiDrawIndirect?"true":"false",features.drawIndirectFirstInstance?"true":"false",features.fillModeNonSolid?"true":"false",features.samplerAnisotropy?"true":"false",features.shaderInt64?"true":"false",
        v12.timelineSemaphore?"true":"false",v12.bufferDeviceAddress?"true":"false",v13.dynamicRendering?"true":"false",v13.synchronization2?"true":"false");
    for(uint32_t i=0;i<memory.memoryHeapCount;i++)fprintf(f,"%s{\"bytes\":%llu,\"flags\":%u}",i?",":"",(unsigned long long)memory.memoryHeaps[i].size,memory.memoryHeaps[i].flags);
    uint32_t count=0;VkResult code=vkEnumerateDeviceExtensionProperties(physical,NULL,&count,NULL);
    VkExtensionProperties *items=code==VK_SUCCESS&&count<=1024?calloc(count?count:1,sizeof(*items)):NULL;
    fprintf(f,"],\"extensions\":[");
    if(items){code=vkEnumerateDeviceExtensionProperties(physical,NULL,&count,items);
        for(uint32_t i=0;i<count&&code==VK_SUCCESS;i++){if(!memchr(items[i].extensionName,0,sizeof(items[i].extensionName)))break;
            fprintf(f,"%s\"%s\"",i?",":"",items[i].extensionName);}free(items);}
    fprintf(f,"],\"extensionQueryCode\":%d,\"heapSizesAreNotFreeMemory\":true,\"minecraftRendererValidated\":false,\"java25Executed\":false,\"sdlExecuted\":false,\"videoOutPresented\":false}\n",code);
    fflush(f);fsync(fileno(f));fclose(f);
}
