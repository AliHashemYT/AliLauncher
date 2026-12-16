#pragma once
#include "ui.h"
int lc_services_submit(const char* root,const std::string& request,int tab=-1,const std::string&list="");
int lc_services_startup(const char*root);
bool lc_services_account_ready();
bool lc_services_account_attempted();
bool lc_services_poll(LcUi&);
// 2.70: a job nobody waits for (mods up to date, new versions). It shows nothing, and ends at once when lc_services_submit,
// lc_services_control(3) or lc_services_stop is called; what the player asked for starts right after it.
int lc_services_quiet(const char*root,const std::string&request);
bool lc_services_quiet_running();
void lc_services_quiet_cancel();
int lc_services_quiet_wait();                       // only from the thread that copies games
int lc_services_stop(void(*tick)()=nullptr);        // tick draws while the service ends
int lc_services_recover(const char*root);
bool lc_services_control(int command);
extern "C" int orbiscraft_services_mode();
extern "C" int orbiscraft_services_loop(struct JNIEnv_*);
