#ifndef PS4JAVA_HOTSPOT_SIGNAL_ABI_H
#define PS4JAVA_HOTSPOT_SIGNAL_ABI_H
/* Local HotSpot-only correction of the SDK's mixed BSD structures and Linux
 * constants. Native action/mask layout and SIGUSR1/SA_SIGINFO were verified
 * by console probes. Other constants follow FreeBSD 9's published ABI.
 * This does not establish alternate-stack, FP state or fault recovery support. */
#include <signal.h>
#include <stddef.h>
#undef SIGBUS
#define SIGBUS 10
#undef SIGSYS
#define SIGSYS 12
#undef SIGURG
#define SIGURG 16
#undef SIGSTOP
#define SIGSTOP 17
#undef SIGTSTP
#define SIGTSTP 18
#undef SIGCONT
#define SIGCONT 19
#undef SIGCHLD
#define SIGCHLD 20
#undef SIGIO
#define SIGIO 23
#undef SIGPOLL
#define SIGPOLL SIGIO
#define SIGINFO 29
#undef SIGUSR1
#define SIGUSR1 30
#undef SIGUSR2
#define SIGUSR2 31
/* These are Linux-only aliases; they must not name unrelated BSD signals. */
#undef SIGSTKFLT
#undef SIGPWR
#undef SIGUNUSED
#undef SIGRTMIN
#undef SIGRTMAX
#undef NSIG
#define NSIG 32
#undef _NSIG
#define _NSIG NSIG
#undef SIG_BLOCK
#define SIG_BLOCK 1
#undef SIG_UNBLOCK
#define SIG_UNBLOCK 2
#undef SIG_SETMASK
#define SIG_SETMASK 3
#undef SA_ONSTACK
#define SA_ONSTACK 0x0001
#undef SA_RESTART
#define SA_RESTART 0x0002
#undef SA_RESETHAND
#define SA_RESETHAND 0x0004
#undef SA_NOCLDSTOP
#define SA_NOCLDSTOP 0x0008
#undef SA_NODEFER
#define SA_NODEFER 0x0010
#undef SA_NOCLDWAIT
#define SA_NOCLDWAIT 0x0020
#undef SA_SIGINFO
#define SA_SIGINFO 0x0040
#undef SA_RESTORER
#undef SI_USER
#define SI_USER 0x10001
#undef SI_QUEUE
#define SI_QUEUE 0x10002
#undef SI_TIMER
#define SI_TIMER 0x10003
#undef SI_ASYNCIO
#define SI_ASYNCIO 0x10004
#undef SI_MESGQ
#define SI_MESGQ 0x10005
#undef SI_KERNEL
#define SI_KERNEL 0x10006
#define SI_LWP 0x10007
#undef SI_TKILL
#undef SI_ASYNCNL
#undef SI_SIGIO
#ifdef __cplusplus
static_assert(sizeof(sigset_t) == 16, "Native BSD mask size changed");
static_assert(sizeof(struct sigaction) == 32 && offsetof(struct sigaction, sa_flags) == 8 &&
              offsetof(struct sigaction, sa_mask) == 12, "Native BSD action layout changed");
static_assert(offsetof(siginfo_t, si_addr) == 24, "Native BSD siginfo address offset changed");
#endif
#endif
