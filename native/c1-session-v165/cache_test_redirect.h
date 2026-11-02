#include <stdio.h>
#ifdef __cplusplus
extern "C" {
#endif
FILE* ps4test_fopen(const char*,const char*);
int ps4test_fclose(FILE*);
#ifdef __cplusplus
}
#endif
#define fopen ps4test_fopen
#define fclose ps4test_fclose
