/* AliLauncher — created and maintained by AliHashemYT.
 * Typed observation only: all arguments, returns and driver behavior forward
 * unchanged. No shader text, filenames, tokens or raw object contents logged.
 */
#include <jni.h>
#include <vulkan/vulkan.h>
#include <SDL3/SDL.h>
#include <shaderc/shaderc.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include <spirv_cross_c.h>
extern void ali242_boundary(int stage,int returning,int value);
extern jint JNICALL __real_Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator(JNIEnv*,jclass,jlong,jlong);
JNIEXPORT jint JNICALL __wrap_Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator(JNIEnv* e,jclass c,jlong i,jlong o){ali242_boundary(1,0,0);jint r=__real_Java_org_lwjgl_util_vma_Vma_nvmaCreateAllocator(e,c,i,o);ali242_boundary(1,1,r);return r;}
extern void VKAPI_CALL __real_vk_common_GetPhysicalDeviceProperties2(VkPhysicalDevice,VkPhysicalDeviceProperties2*);
VKAPI_ATTR void VKAPI_CALL __wrap_vk_common_GetPhysicalDeviceProperties2(VkPhysicalDevice d,VkPhysicalDeviceProperties2* p){ali242_boundary(2,0,0);__real_vk_common_GetPhysicalDeviceProperties2(d,p);ali242_boundary(2,1,0);}
extern void VKAPI_CALL __real_radv_GetPhysicalDeviceMemoryProperties2(VkPhysicalDevice,VkPhysicalDeviceMemoryProperties2*);
VKAPI_ATTR void VKAPI_CALL __wrap_radv_GetPhysicalDeviceMemoryProperties2(VkPhysicalDevice d,VkPhysicalDeviceMemoryProperties2* p){ali242_boundary(3,0,0);__real_radv_GetPhysicalDeviceMemoryProperties2(d,p);ali242_boundary(3,1,0);}
extern shaderc_compiler_t __real_shaderc_compiler_initialize(void);
shaderc_compiler_t __wrap_shaderc_compiler_initialize(void){ali242_boundary(4,0,0);shaderc_compiler_t r=__real_shaderc_compiler_initialize();ali242_boundary(4,1,r!=NULL);return r;}
extern shaderc_compilation_result_t __real_shaderc_compile_into_spv(const shaderc_compiler_t,const char*,size_t,shaderc_shader_kind,const char*,const char*,const shaderc_compile_options_t);
shaderc_compilation_result_t __wrap_shaderc_compile_into_spv(const shaderc_compiler_t c,const char* s,size_t n,shaderc_shader_kind k,const char* f,const char* e,const shaderc_compile_options_t o){ali242_boundary(5,0,0);shaderc_compilation_result_t r=__real_shaderc_compile_into_spv(c,s,n,k,f,e,o);ali242_boundary(5,1,r!=NULL);return r;}
extern FT_Error __real_FT_Init_FreeType(FT_Library*);
FT_Error __wrap_FT_Init_FreeType(FT_Library* l){ali242_boundary(6,0,0);FT_Error r=__real_FT_Init_FreeType(l);ali242_boundary(6,1,r);return r;}
extern SDL_Window* __real_SDL_CreateWindow(const char*,int,int,SDL_WindowFlags);
SDL_Window* __wrap_SDL_CreateWindow(const char* t,int w,int h,SDL_WindowFlags f){ali242_boundary(7,0,0);SDL_Window* r=__real_SDL_CreateWindow(t,w,h,f);ali242_boundary(7,1,r!=NULL);return r;}
extern spvc_result __real_spvc_context_create(spvc_context*);
spvc_result __wrap_spvc_context_create(spvc_context* c){ali242_boundary(8,0,0);spvc_result r=__real_spvc_context_create(c);ali242_boundary(8,1,r);return r;}
extern spvc_result __real_spvc_context_parse_spirv(spvc_context,const SpvId*,size_t,spvc_parsed_ir*);
spvc_result __wrap_spvc_context_parse_spirv(spvc_context c,const SpvId* w,size_t n,spvc_parsed_ir* p){ali242_boundary(9,0,0);spvc_result r=__real_spvc_context_parse_spirv(c,w,n,p);ali242_boundary(9,1,r);return r;}
