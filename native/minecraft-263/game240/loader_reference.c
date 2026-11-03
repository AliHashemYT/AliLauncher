/* AliLauncher by AliHashemYT. Typed ICD boundary injection, not a GPU test.
 * The layer response mirrors the pinned RADV implementation: count-only is
 * empty/success; a non-null output buffer returns LAYER_NOT_PRESENT.
 */
#include "vkloader.h"
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
static unsigned checks,markers[5],create_calls;
void ali240_vulkan_marker(int stage,int value){(void)value;if(stage>=1&&stage<=4)markers[stage]++;}
static void require(int ok){checks++;if(!ok)abort();}
static VkResult VKAPI_CALL icd_layers(uint32_t* count,VkLayerProperties* props){if(!props){*count=0;return VK_SUCCESS;}return VK_ERROR_LAYER_NOT_PRESENT;}
static VkResult VKAPI_CALL icd_extensions(const char* layer,uint32_t* count,VkExtensionProperties* props){(void)props;if(layer)return VK_ERROR_LAYER_NOT_PRESENT;*count=0;return VK_SUCCESS;}
static VkResult VKAPI_CALL icd_version(uint32_t* version){*version=VK_API_VERSION_1_1;return VK_SUCCESS;}
static VkResult VKAPI_CALL icd_create(const VkInstanceCreateInfo* info,const VkAllocationCallbacks* alloc,VkInstance* instance){(void)alloc;create_calls++;if(info->enabledLayerCount)return VK_ERROR_LAYER_NOT_PRESENT;*instance=(VkInstance)(uintptr_t)0x12340000;return VK_SUCCESS;}
static void VKAPI_CALL device_sentinel(void){}
PFN_vkVoidFunction vk_icdGetInstanceProcAddr(VkInstance instance,const char* name){
    if(!name)return NULL;
    if(!strcmp(name,"vkGetInstanceProcAddr"))return (PFN_vkVoidFunction)vk_icdGetInstanceProcAddr;
    if(!strcmp(name,"vkEnumerateInstanceLayerProperties"))return (PFN_vkVoidFunction)icd_layers;
    if(!strcmp(name,"vkEnumerateInstanceExtensionProperties"))return (PFN_vkVoidFunction)icd_extensions;
    if(!strcmp(name,"vkEnumerateInstanceVersion"))return (PFN_vkVoidFunction)icd_version;
    if(!strcmp(name,"vkCreateInstance"))return (PFN_vkVoidFunction)icd_create;
    if(instance&&!strcmp(name,"vkDeviceSentinel240"))return (PFN_vkVoidFunction)device_sentinel;
    return NULL;
}
JNIEXPORT jlong JNICALL Java_VulkanLayers240Reference_address(JNIEnv* env,jclass type,jboolean fixed){(void)env;(void)type;return (jlong)(uintptr_t)(fixed?&vkGetInstanceProcAddr:&vk_icdGetInstanceProcAddr);}
JNIEXPORT jint JNICALL Java_VulkanLayers240Reference_nativeChecks(JNIEnv* env,jclass type){
    (void)env;(void)type;uint32_t count=99,version=0;VkLayerProperties guard;memset(&guard,0x5a,sizeof(guard));VkLayerProperties before=guard;
    PFN_vkEnumerateInstanceLayerProperties broken=(PFN_vkEnumerateInstanceLayerProperties)vk_icdGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceLayerProperties");
    require(broken(&count,NULL)==VK_SUCCESS&&count==0);require(broken(&count,&guard)==VK_ERROR_LAYER_NOT_PRESENT);
    PFN_vkEnumerateInstanceLayerProperties fixed=(PFN_vkEnumerateInstanceLayerProperties)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceLayerProperties");
    require(fixed==vkEnumerateInstanceLayerProperties&&fixed!=broken);
    count=99;require(fixed(&count,NULL)==VK_SUCCESS&&count==0);
    for(unsigned capacity=0;capacity<3;capacity++){count=capacity;require(fixed(&count,&guard)==VK_SUCCESS&&count==0);require(!memcmp(&guard,&before,sizeof(guard)));}
    require(vkGetInstanceProcAddr(VK_NULL_HANDLE,NULL)==NULL);require(vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkUnknown240")==NULL);
    require(vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkGetInstanceProcAddr")== (PFN_vkVoidFunction)vkGetInstanceProcAddr);
    PFN_vkEnumerateInstanceVersion ver=(PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceVersion");require(ver==icd_version&&ver(&version)==VK_SUCCESS&&version==VK_API_VERSION_1_1);
    PFN_vkEnumerateInstanceExtensionProperties ext=(PFN_vkEnumerateInstanceExtensionProperties)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceExtensionProperties");count=9;require(ext(NULL,&count,NULL)==VK_SUCCESS&&count==0);require(ext("VK_LAYER_KHRONOS_validation",&count,NULL)==VK_ERROR_LAYER_NOT_PRESENT);
    PFN_vkCreateInstance create=(PFN_vkCreateInstance)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkCreateInstance");require(create==vkCreateInstance);
    const char* layer="VK_LAYER_KHRONOS_validation";VkInstanceCreateInfo info={0};info.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;info.enabledLayerCount=1;info.ppEnabledLayerNames=&layer;VkInstance instance=VK_NULL_HANDLE;
    require(create(&info,NULL,&instance)==VK_ERROR_LAYER_NOT_PRESENT&&instance==VK_NULL_HANDLE&&create_calls==0);info.enabledLayerCount=0;require(create(&info,NULL,&instance)==VK_SUCCESS&&instance==(VkInstance)(uintptr_t)0x12340000&&create_calls==1);
    require(vkl_resolve("vkDeviceSentinel240")== (PFN_vkVoidFunction)device_sentinel);
    require(vkGetInstanceProcAddr(instance,"vkDeviceSentinel240")== (PFN_vkVoidFunction)device_sentinel);
    require(markers[1]>0&&markers[2]>0&&markers[3]==2&&markers[4]==2);return (jint)checks;
}
