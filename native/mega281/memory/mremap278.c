/* AliLauncher by AliHashemYT. 2.78: a working mremap for shrinking.
 *
 * realloc of the PS4's C library leaves a large buffer (229 KiB and more) to mremap. The one it came with always fails. realloc then
 * takes a new buffer and copies the OLD length into it. When the buffer was to become smaller, that writes past the new one, into
 * memory of others. The graphics driver does that after every large shader it keeps (blob_finish_get_buffer), which only Iris makes
 * it do: entries of its tables were gone and 26.4 closed. real_code_test.c shows it with the finished program's own code.
 * Growing still fails here: for that the copy in realloc is right. */
#include <errno.h>
#include <stddef.h>
#include <string.h>
#include <sys/types.h>
void *__mmap(void *, size_t, int, int, int, off_t);
int __munmap(void *, size_t);
void *__mremap(void *old, size_t old_size, size_t new_size, int flags, ...) {
    (void)flags;
    if (!old || !new_size || new_size > old_size) { errno = ENOMEM; return (void *)-1; }
    void *now = __mmap(0, new_size, 3, 0x1002, -1, 0);
    if (now == (void *)-1) return old; /* no memory: the buffer stays where it is, with room to spare */
    memcpy(now, old, new_size); __munmap(old, old_size); return now;
}
void *mremap(void *, size_t, size_t, int, ...) __attribute__((weak, alias("__mremap")));
