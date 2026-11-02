#pragma once
#include <stdint.h>
enum { LC_INSTANCE_LIMIT=32 };
struct LcInstance { char id[48],name[65],loader[16]; int heap; int mods; int64_t lastPlayed; char minecraft[64],fabricLoader[32],preset[24],gameMode[16],compatibility[24],forgeLoader[48]; char cover[256],group[49]; int coverBuiltin; };
struct LcStore { char root[512]; LcInstance items[LC_INSTANCE_LIMIT]; int count; char error[192]; };
int lc_init(LcStore*,const char*);
int lc_reload(LcStore*);
int lc_create(LcStore*,const char*,const char*,int,LcInstance*);
int lc_clone(LcStore*,const LcInstance*,const char*,LcInstance*,void(*)(uint64_t,uint64_t));
int lc_rename(LcStore*,const LcInstance*,const char*);
int lc_memory(LcStore*,const LcInstance*,int);
int lc_trash(LcStore*,const LcInstance*);
int lc_select(LcStore*,const LcInstance*,int safe);
int lc_release(LcStore*);
int lc_atomic(const char*,const char*);
int lc_version(LcStore*,const LcInstance*,const char*,const char*,const char*);
int lc_restore(LcStore*,const char*);
int lc_seed_optimized(LcStore*,void(*progress)(uint64_t,uint64_t)=nullptr);
int lc_mode(LcStore*,const LcInstance*,const char*);
int lc_create_template(LcStore*,const char*,int,LcInstance*);
// UI startup preference is deliberately separate from selected.ini/active.lock,
// which carry the actual user's Play transaction into the fresh game process.
int lc_default_index(const LcStore*);
int lc_save_default(LcStore*);

// Legacy preparation and launch are gated by the packaged, versioned native manifest.
int lc_legacy189_ready(int forge=0);
int lc_launch_supported(const LcInstance*);
int lc_seed_legacy189(LcStore*);
int lc_create_legacy189(LcStore*,const char*,int,LcInstance*);
