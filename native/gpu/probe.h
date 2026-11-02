#pragma once
#include <stdint.h>
#include <vulkan/vulkan.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int code,stage,software_rejected,native_build,device_selected,draw_submitted,draw_completed,readback_verified,cleanup_complete;
    uint32_t api_version,vendor_id,device_id,device_type,zink_extension_mask;
    uint32_t sampled_rgba[4];
    char device_name[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE];
} Ps4JavaGpuReport;
/* Pure guard is host-testable; it cannot establish any GPU execution. */
int ps4java_gpu_hardware_identity(const VkPhysicalDeviceProperties*);
int ps4java_gpu_probe(Ps4JavaGpuReport*);
#ifdef __cplusplus
}
#endif
