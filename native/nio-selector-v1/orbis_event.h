#ifndef PS4JAVA_NIO_SELECTOR_EVENT_H
#define PS4JAVA_NIO_SELECTOR_EVENT_H

/* Use the public OpenOrbis type, never a guessed Sce queue handle cast. */
#include <stddef.h>
#include <stdint.h>
#include <time.h>
#include <orbis/_types/kernel.h>

_Static_assert(sizeof(struct kevent) == 32, "Orbis kevent size");
_Static_assert(_Alignof(struct kevent) == 8, "Orbis kevent alignment");
_Static_assert(offsetof(struct kevent, ident) == 0, "ident offset");
_Static_assert(offsetof(struct kevent, filter) == 8, "filter offset");
_Static_assert(offsetof(struct kevent, flags) == 10, "flags offset");
_Static_assert(offsetof(struct kevent, fflags) == 12, "fflags offset");
_Static_assert(offsetof(struct kevent, data) == 16, "data offset");
_Static_assert(offsetof(struct kevent, udata) == 24, "udata offset");
_Static_assert(sizeof(struct timespec) == 16, "BSD timespec size");
_Static_assert(sizeof(((struct timespec *)0)->tv_sec) == 8, "time_t width");
_Static_assert(EVFILT_READ == -1 && EVFILT_WRITE == -2, "signed filters");
_Static_assert(EV_ADD == 1 && EV_DELETE == 2, "change flags");

/* Independently declared public BSD raw imports. The SDK supplies both. */
int kqueue(void);
int kevent(int, const struct kevent *, int, struct kevent *, int,
           const struct timespec *);

/* Original field assignment helper; the SDK does not provide EV_SET. */
static inline void ps4java_event_set(struct kevent *event, uintptr_t ident,
                                    short filter, uint16_t flags,
                                    uint32_t fflags, intptr_t data, void *udata) {
    event->ident = ident;
    event->filter = filter;
    event->flags = flags;
    event->fflags = fflags;
    event->data = data;
    event->udata = udata;
}
#define EV_SET(event, ident, filter, flags, fflags, data, udata) \
    ps4java_event_set((event), (ident), (filter), (flags), (fflags), (data), (udata))

#endif
