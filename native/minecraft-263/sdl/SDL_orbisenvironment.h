/* AliLauncher by AliHashemYT: keep the real libc and SDL snapshots consistent. */
#pragma once
#ifdef __cplusplus
extern "C" {
#endif
/* Call only before workers start, or under the application's environment lock.
 * Both setters are real. Success requires exact readback through both APIs.
 * No fallback defaults, token/environment dumping, or process-global shim. */
int AliSDL_SetProcessEnvironment(const char *name,const char *value);
int AliSDL_SyncProcessEnvironment(const char *name);
#ifdef __cplusplus
}
#endif
