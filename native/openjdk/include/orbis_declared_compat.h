#ifndef PS4JAVA_ORBIS_DECLARED_COMPAT_H
#define PS4JAVA_ORBIS_DECLARED_COMPAT_H
/* Keep SDK structures, repair their accessors, and use the native BSD constants
 * in all selected HotSpot translation units. The startup gate remains closed. */
#include "orbis_hotspot_signal_abi.h"
#undef sa_sigaction
#define sa_sigaction __sa_handler.__sa_sigaction
#ifndef si_band
#define si_band _reason._poll._band
#endif
#endif
