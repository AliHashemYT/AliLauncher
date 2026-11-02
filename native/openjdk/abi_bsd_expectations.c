/* Compile-time question: does this sysroot expose the BSD x86 register layout? */
#define _GNU_SOURCE 1
#include <ucontext.h>
unsigned long long ps4j_bsd_program_counter(const ucontext_t *context) {
    return context->uc_mcontext.mc_rip;
}
unsigned long long ps4j_bsd_stack_pointer(const ucontext_t *context) {
    return context->uc_mcontext.mc_rsp;
}
