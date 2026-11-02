#include "session_policy.h"
#include <orbis/libkernel.h>
#include <errno.h>
typedef struct GLFWwindow GLFWwindow;
extern void __real_glfwSwapBuffers(GLFWwindow*);
extern void __real_glfwPollEvents(void);
extern int ps4java_mc_invoked(void);
extern void ps4java_session_input_snapshot(void);
void __wrap_glfwSwapBuffers(GLFWwindow* window){__real_glfwSwapBuffers(window);int saved=errno;if(ps4java_mc_invoked())ps4java_session_frame(sceKernelGetProcessTime());errno=saved;}
void __wrap_glfwPollEvents(void){__real_glfwPollEvents();int saved=errno;if(ps4java_mc_invoked()){ps4java_session_poll(sceKernelGetProcessTime());ps4java_session_input_snapshot();}errno=saved;}
