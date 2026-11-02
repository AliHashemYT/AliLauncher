#include <unistd.h>
#include <errno.h>
#include "runtime_host.h"

/* The VM already validates this concrete backend's Orbis page size.
 * Keep the upstream FileChannel initializer body; route only its page query.
 */
long ps4java_channel_sysconf(int name) {
    if (name == _SC_PAGESIZE) {
        size_t page = ps4j_page_size();
        if (page < 1024 || page > 1024 * 1024 || (page & (page - 1))) {
            errno = EINVAL;
            return -1;
        }
        return (long)page;
    }
    return sysconf(name);
}
