#pragma once
#include "ui.h"
int lc_services_submit(const char* root,const std::string& request);
bool lc_services_poll(LcUi&);
int lc_services_stop();
int lc_services_recover(const char*root);
void lc_services_control(int command);
extern "C" int orbiscraft_services_mode();
extern "C" int orbiscraft_services_loop(struct JNIEnv_*);
