#pragma once
#ifdef __cplusplus
extern "C" {
#endif
/* Explicit Java path anchor. Does not claim or change an OS working directory. */
const char* orbiscraft_java_directory(void);
int orbiscraft_directory_select(const char* validated_instance_id);
#ifdef __cplusplus
}
#endif
