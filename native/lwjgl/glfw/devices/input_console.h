#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
enum {PS4JAVA_INPUT_EXIT=1,PS4JAVA_INPUT_EXPORT=2,PS4JAVA_INPUT_PAGE=4};
int ps4java_input_console_start(int user,int pad,void (*trace)(const char*));
unsigned ps4java_input_console_poll(void);
void ps4java_input_console_pointer(double*,double*);
int ps4java_input_console_json(char*,size_t);
void ps4java_input_console_stop(void);
#ifdef __cplusplus
}
#endif
