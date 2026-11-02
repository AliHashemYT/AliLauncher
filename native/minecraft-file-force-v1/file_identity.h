#ifndef PS4JAVA_FILE_IDENTITY_H
#define PS4JAVA_FILE_IDENTITY_H
#include <stdint.h>
typedef struct Ps4javaFileIdentity {uint64_t st_dev,st_ino;} Ps4javaFileIdentity;
#ifdef __cplusplus
extern "C" {
#endif
int ps4java_file_key_metadata(int,Ps4javaFileIdentity*);
#ifdef __cplusplus
}
#endif
#endif
