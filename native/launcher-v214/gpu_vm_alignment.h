/* Orbis shares CPU/GPU virtual mappings. Linux's optional PTE-fragment alignment
 * promotion is not a resource requirement and wastes the bounded Orbis VA arena.
 * Never lower the caller's actual buffer/image requirement or mapping page floor. */
#ifndef ORBISCRAFT_GPU_VM_ALIGNMENT_H
#define ORBISCRAFT_GPU_VM_ALIGNMENT_H
#include <stdint.h>
static unsigned oc_orbis_vm_alignment(unsigned required,unsigned page) {
   return required>page?required:page;
}
#endif
