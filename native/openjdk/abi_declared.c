/* Header-layout inventory only. No signals are installed and no faults raised. */
#define _GNU_SOURCE 1
#include <stddef.h>
#include <pthread.h>
#include <signal.h>
#include <ucontext.h>
#include <sys/mman.h>

#define ITEM(name, value) const unsigned long long ps4j_abi_##name = (value)
ITEM(pointer_size, sizeof(void *));
ITEM(pthread_size, sizeof(pthread_t));
ITEM(pthread_attr_size, sizeof(pthread_attr_t));
ITEM(pthread_mutex_size, sizeof(pthread_mutex_t));
ITEM(pthread_cond_size, sizeof(pthread_cond_t));
ITEM(pthread_mutexattr_size, sizeof(pthread_mutexattr_t));
ITEM(pthread_condattr_size, sizeof(pthread_condattr_t));
ITEM(pthread_once_size, sizeof(pthread_once_t));
ITEM(sigset_size, sizeof(sigset_t));
ITEM(sigaction_size, sizeof(struct sigaction));
ITEM(siginfo_size, sizeof(siginfo_t));
ITEM(ucontext_size, sizeof(ucontext_t));
ITEM(ucontext_mcontext_offset, offsetof(ucontext_t, uc_mcontext));
ITEM(ucontext_sigmask_offset, offsetof(ucontext_t, uc_sigmask));
ITEM(siginfo_addr_offset, offsetof(siginfo_t, si_addr));
ITEM(sigaction_flags_offset, offsetof(struct sigaction, sa_flags));
ITEM(SIGBUS, SIGBUS);
ITEM(SIGSYS, SIGSYS);
ITEM(SIGUSR1, SIGUSR1);
ITEM(SIGUSR2, SIGUSR2);
ITEM(SA_SIGINFO, SA_SIGINFO);
ITEM(SA_ONSTACK, SA_ONSTACK);
ITEM(MAP_ANONYMOUS, MAP_ANONYMOUS);
ITEM(MAP_PRIVATE, MAP_PRIVATE);
ITEM(PROT_READ, PROT_READ);
ITEM(PROT_WRITE, PROT_WRITE);
ITEM(PROT_EXEC, PROT_EXEC);
