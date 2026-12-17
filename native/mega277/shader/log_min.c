/* AliLauncher by AliHashemYT. Parts of the driver that the shader test does not use (single thread, no GPU). */
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
long long _util_cpu_caps_state[64];
void *wsi_instance_entrypoints[512];
void _util_cpu_detect_once(void) {}
void call_once(int *done, void (*f)(void)) { if (!*done) { *done = 1; f(); } }
void mesa_log(int level, const char *tag, const char *format, ...) { va_list a; va_start(a, format); vfprintf(stderr, format, a); va_end(a); fputc(10, stderr); }
void _mesa_log_multiline(int level, const char *tag, const char *lines) { fputs(lines, stderr); }
void os_log_message(const char *m) { fputs(m, stderr); }
const char *os_get_option(const char *n) { return getenv(n); }
const char *os_get_option_cached(const char *n) { return getenv(n); }
const char *os_get_option_secure(const char *n) { return getenv(n); }
long long blake3_compress_in_place_avx512(void) { return 0; }
long long blake3_compress_in_place_sse2(void) { return 0; }
long long blake3_compress_in_place_sse41(void) { return 0; }
long long blake3_compress_xof_avx512(void) { return 0; }
long long blake3_compress_xof_sse2(void) { return 0; }
long long blake3_compress_xof_sse41(void) { return 0; }
long long blake3_hash_many_avx2(void) { return 0; }
long long blake3_hash_many_avx512(void) { return 0; }
long long blake3_hash_many_sse2(void) { return 0; }
long long blake3_hash_many_sse41(void) { return 0; }
long long cnd_broadcast(void) { return 0; }
long long cnd_destroy(void) { return 0; }
long long cnd_init(void) { return 0; }
long long cnd_signal(void) { return 0; }
long long cnd_wait(void) { return 0; }
long long driDestroyOptionCache(void) { return 0; }
long long driDestroyOptionInfo(void) { return 0; }
long long driParseConfigFiles(void) { return 0; }
long long driParseOptionInfo(void) { return 0; }
long long driQueryOptionb(void) { return 0; }
long long driQueryOptioni(void) { return 0; }
long long driQueryOptionstr(void) { return 0; }
long long futex_wait(void) { return 0; }
long long futex_wake(void) { return 0; }
long long mtx_destroy(void) { return 0; }
long long mtx_init(void) { return 0; }
long long mtx_lock(void) { return 0; }
long long mtx_unlock(void) { return 0; }
long long radv_backed_buffer_finish(void) { return 0; }
long long radv_build_printf_args(void) { return 0; }
long long radv_describe_barrier_end(void) { return 0; }
long long radv_describe_barrier_end_delayed(void) { return 0; }
long long radv_describe_barrier_start(void) { return 0; }
long long radv_describe_begin_cmd_buffer(void) { return 0; }
long long radv_describe_begin_render_pass_clear(void) { return 0; }
long long radv_describe_begin_render_pass_resolve(void) { return 0; }
long long radv_describe_dispatch(void) { return 0; }
long long radv_describe_draw(void) { return 0; }
long long radv_describe_end_cmd_buffer(void) { return 0; }
long long radv_describe_end_render_pass_clear(void) { return 0; }
long long radv_describe_end_render_pass_resolve(void) { return 0; }
long long radv_describe_layout_transition(void) { return 0; }
long long radv_device_finish_utrace(void) { return 0; }
long long radv_finish_trace(void) { return 0; }
long long radv_finish_va_validation(void) { return 0; }
long long radv_finish_wsi(void) { return 0; }
long long radv_memory_trace_finish(void) { return 0; }
long long radv_printf_data_finish(void) { return 0; }
long long radv_queue_family_to_ring(void) { return 0; }
long long radv_queue_finish(void) { return 0; }
long long radv_queue_internal_submit(void) { return 0; }
long long radv_rmv_log_bo_allocate(void) { return 0; }
long long radv_rmv_log_bo_destroy(void) { return 0; }
long long radv_rmv_log_border_color_palette_destroy(void) { return 0; }
long long radv_rmv_log_buffer_bind(void) { return 0; }
long long radv_rmv_log_command_buffer_bo_create(void) { return 0; }
long long radv_rmv_log_command_buffer_bo_destroy(void) { return 0; }
long long radv_rmv_log_compute_pipeline_create(void) { return 0; }
long long radv_rmv_log_descriptor_pool_create(void) { return 0; }
long long radv_rmv_log_event_create(void) { return 0; }
long long radv_rmv_log_graphics_pipeline_create(void) { return 0; }
long long radv_rmv_log_heap_create(void) { return 0; }
long long radv_rmv_log_image_bind(void) { return 0; }
long long radv_rmv_log_image_create(void) { return 0; }
long long radv_rmv_log_query_pool_create(void) { return 0; }
long long radv_rmv_log_resource_destroy(void) { return 0; }
long long radv_rmv_log_rt_pipeline_create(void) { return 0; }
long long radv_rmv_log_sparse_add_residency(void) { return 0; }
long long radv_rmv_log_sparse_remove_residency(void) { return 0; }
long long radv_rra_accel_struct_buffers_unref(void) { return 0; }
long long radv_rra_trace_finish(void) { return 0; }
long long radv_spm_finish(void) { return 0; }
long long radv_sqtt_emit_relocated_shaders(void) { return 0; }
long long radv_sqtt_finish(void) { return 0; }
long long radv_trap_handler_finish(void) { return 0; }
long long radv_va_validation_update_page(void) { return 0; }
long long radv_vm_fault_occurred(void) { return 0; }
long long sched_yield(void) { return 0; }
long long thrd_create(void) { return 0; }
long long thrd_current(void) { return 0; }
long long thrd_join(void) { return 0; }
long long util_get_process_name(void) { return 0; }
long long vk_att_desc_stencil_layout(void) { return 0; }
long long vk_att_ref_stencil_layout(void) { return 0; }
long long vk_enumerate_instance_extension_properties(void) { return 0; }
long long vk_image_buffer_copy_layout(void) { return 0; }
long long vk_image_extent_to_elements(void) { return 0; }
long long vk_image_finish(void) { return 0; }
long long vk_image_init(void) { return 0; }
long long vk_image_layout_depth_only(void) { return 0; }
long long vk_image_layout_is_read_only(void) { return 0; }
long long vk_image_layout_stencil_only(void) { return 0; }
long long vk_image_memory_copy_layout(void) { return 0; }
long long vk_image_offset_to_elements(void) { return 0; }
long long vk_image_view_finish(void) { return 0; }
long long vk_image_view_init(void) { return 0; }
long long vk_instance_add_driver_trace_modes(void) { return 0; }
long long vk_instance_finish(void) { return 0; }
long long vk_instance_get_proc_addr(void) { return 0; }
long long vk_instance_init(void) { return 0; }
long long vk_memory_trace_finish(void) { return 0; }
long long vk_rmv_log_buffer_create(void) { return 0; }
long long vk_rmv_log_cpu_map(void) { return 0; }
long long vk_semaphore_reset_temporary(void) { return 0; }
long long wsi_common_create_swapchain_image(void) { return 0; }
