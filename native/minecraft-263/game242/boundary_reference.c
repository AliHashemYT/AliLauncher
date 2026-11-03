/* AliLauncher by AliHashemYT. Injected boundary forwarding, not GPU acceptance. */
#include <jni.h>
#include <vulkan/vulkan.h>
#include <SDL3/SDL.h>
#include <shaderc/shaderc.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include <spirv_cross_c.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
static unsigned checks,entered[10],returned[10],called[10];static int value;
static void require(int b){checks++;if(!b)abort();}
void ali242_boundary(int s,int r,int v){require(s>=1&&s<=9);if(r){returned[s]++;value=v;}else entered[s]++;}
#include "native_boundaries.c"
jint JNICALL __real_Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator(JNIEnv* e,jclass c,jlong i,jlong o){require(e==(JNIEnv*)(uintptr_t)1&&c==(jclass)(uintptr_t)2&&i==3&&o==4);called[1]++;return -13;}
void VKAPI_CALL __real_vk_common_GetPhysicalDeviceProperties2(VkPhysicalDevice d,VkPhysicalDeviceProperties2* p){require(d==(VkPhysicalDevice)(uintptr_t)1&&p->sType==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2);called[2]++;p->properties.vendorID=0x1234;}
void VKAPI_CALL __real_radv_GetPhysicalDeviceMemoryProperties2(VkPhysicalDevice d,VkPhysicalDeviceMemoryProperties2* p){require(d==(VkPhysicalDevice)(uintptr_t)1&&p->sType==VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_PROPERTIES_2);called[3]++;p->memoryProperties.memoryTypeCount=7;}
shaderc_compiler_t __real_shaderc_compiler_initialize(void){called[4]++;return (shaderc_compiler_t)(uintptr_t)42;}
shaderc_compilation_result_t __real_shaderc_compile_into_spv(const shaderc_compiler_t c,const char* s,size_t n,shaderc_shader_kind k,const char* f,const char* e,const shaderc_compile_options_t o){require(c==(shaderc_compiler_t)(uintptr_t)42&&s&&n==4&&k==shaderc_vertex_shader&&f&&e&&o==NULL);called[5]++;return NULL;}
FT_Error __real_FT_Init_FreeType(FT_Library* l){require(l!=NULL);*l=NULL;called[6]++;return 17;}
SDL_Window* __real_SDL_CreateWindow(const char* t,int w,int h,SDL_WindowFlags f){require(t&&w==720&&h==480&&f==SDL_WINDOW_VULKAN);called[7]++;return NULL;}
spvc_result __real_spvc_context_create(spvc_context* c){require(c!=NULL);*c=(spvc_context)(uintptr_t)5;called[8]++;return SPVC_SUCCESS;}
spvc_result __real_spvc_context_parse_spirv(spvc_context c,const SpvId* w,size_t n,spvc_parsed_ir* p){require(c==(spvc_context)(uintptr_t)5&&w&&n==1&&p);called[9]++;return SPVC_ERROR_INVALID_SPIRV;}
int main(void){
    require(__wrap_Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator((JNIEnv*)(uintptr_t)1,(jclass)(uintptr_t)2,3,4)==-13&&value==-13);
    VkPhysicalDeviceProperties2 p={0};p.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2;__wrap_vk_common_GetPhysicalDeviceProperties2((VkPhysicalDevice)(uintptr_t)1,&p);require(p.properties.vendorID==0x1234);
    VkPhysicalDeviceMemoryProperties2 m={0};m.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MEMORY_PROPERTIES_2;__wrap_radv_GetPhysicalDeviceMemoryProperties2((VkPhysicalDevice)(uintptr_t)1,&m);require(m.memoryProperties.memoryTypeCount==7);
    require(__wrap_shaderc_compiler_initialize()==(shaderc_compiler_t)(uintptr_t)42&&value==1);require(__wrap_shaderc_compile_into_spv((shaderc_compiler_t)(uintptr_t)42,"test",4,shaderc_vertex_shader,"private-source-label","entry",NULL)==NULL&&value==0);
    FT_Library lib;require(__wrap_FT_Init_FreeType(&lib)==17&&lib==NULL&&value==17);require(__wrap_SDL_CreateWindow("private-window-label",720,480,SDL_WINDOW_VULKAN)==NULL&&value==0);
    spvc_context ctx;require(__wrap_spvc_context_create(&ctx)==SPVC_SUCCESS&&ctx==(spvc_context)(uintptr_t)5);SpvId word=0;spvc_parsed_ir ir=NULL;require(__wrap_spvc_context_parse_spirv(ctx,&word,1,&ir)==SPVC_ERROR_INVALID_SPIRV&&value==SPVC_ERROR_INVALID_SPIRV);
    for(unsigned s=1;s<=9;s++)require(entered[s]==1&&returned[s]==1&&called[s]==1);
    printf("BOUNDARY242_REFERENCE_PASSED checks=%u typedWrappers=9 argumentsAndFailureReturnsPreserved=true callbacksContainOnlyStageAndScalar=true\n",checks);
}
