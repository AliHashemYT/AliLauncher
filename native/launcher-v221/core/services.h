#pragma once
#include "ui.h"
int lc_services_submit(const char* root,const std::string& request,int tab=-1,const std::string&list="");
int lc_services_startup(const char*root);
bool lc_services_account_ready();
bool lc_services_account_attempted();
bool lc_services_poll(LcUi&);
int lc_services_stop();
int lc_services_recover(const char*root);
void lc_services_control(int command);
extern "C" int orbiscraft_services_mode();
extern "C" int orbiscraft_services_loop(struct JNIEnv_*);
