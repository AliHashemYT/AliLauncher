"""Native frontend overlays for the isolated game comparison. AliLauncher by AliHashemYT."""
from c2_embed import once


def edit(tree, filename, before, after):
    path = tree/filename
    path.write_text(once(path.read_text(encoding='utf8'), before, after),encoding='utf8')


def prepare(tree):
    edit(tree, 'core/store.cpp','int lc_seed_legacy189(LcStore*s){', r'''
// Seed clean benchmark profiles once. A removed or renamed profile stays removed or renamed.
int lc_seed_comparison253(LcStore* s) {
    const std::string marker = std::string(s->root) + "/runtime-comparison253.ini";
    if (plain(marker,false)) return 0;
    if (unlocked(s)) return EBUSY;
    const char* ids[] = {"i-c1-1201", "i-c2-1201"};
    const char* names[] = {"Vanilla 1.20.1 - C1 comparison","Vanilla 1.20.1 - C2 Parallel GC"};
    for (int n=0; n<2; ++n) {
        auto path = instance(s,ids[n]);
        struct stat st;
        if (!lstat(path.c_str(),&st)) {
            LcInstance existing = {};
            if (!S_ISDIR(st.st_mode) || readmeta(path,&existing) ||
                strcmp(existing.minecraft,"1.20.1") || strcmp(existing.loader,"vanilla") ||
                !plain(path+"/runtime-comparison253.ini",false)) return EEXIST;
            continue;
        }
        if (errno != ENOENT) return errno;
        LcInstance fresh = {};
        std::string stage;
        int e = newitem(s,names[n],"vanilla",1536,&fresh,stage);
        if (e) return e;
        snprintf(fresh.id,sizeof(fresh.id),"%s",ids[n]);
        strcpy(fresh.gameMode,"auto");
        if (n) strcpy(fresh.compatibility,"experimental");
        e = lc_atomic((stage+"/runtime-comparison253.ini").c_str(), n?"runtime=c2-parallel\n":"runtime=c1-serial\n");
        if (!e) e = commit(s,stage,&fresh);
        if (e) return e;
    }
    return lc_atomic(marker.c_str(),"schema=1\n");
}
int lc_seed_legacy189(LcStore*s){''')
    edit(tree,'core/platform.cpp','static int seed263(){','int lc_seed_comparison253(LcStore*);\nstatic int seed263(){')
    edit(tree,'core/platform.cpp','event("experimental263_profile_seed",seed263());',
         'event("experimental263_profile_seed",seed263());event("game_comparison_seed",lc_seed_comparison253(&store));')
    edit(tree,'core/platform.cpp','extern "C" int orbiscraft_exec_game(void){',r'''extern "C" int ali_c2_game_profile() {
    return !strcmp(selected.id,"i-c2-1201") && !strcmp(selected.minecraft,"1.20.1") &&
           !strcmp(selected.loader,"vanilla") && regular((std::string(ROOT)+"/instances/i-c2-1201/runtime-comparison253.ini").c_str());
}
extern "C" int orbiscraft_exec_game(void){''')
    edit(tree,'core/platform.cpp',':orbiscraft_handoff_exec();event("game_loadexec_returned"',
         ':ali_c2_game_profile()?orbiscraft_handoff_exec_target("/app0/game-c2.bin"):orbiscraft_handoff_exec();event("game_loadexec_returned"')
    edit(tree,'auth/handoff.cpp','&&strcmp(target,"/app0/game263.bin")','&&strcmp(target,"/app0/game263.bin")&&strcmp(target,"/app0/game-c2.bin")')
    edit(tree,'core/ui.cpp','if(b&(LC_LEFT|LC_RIGHT))u.key=!u.key;if(b&LC_CROSS)ali_action(ALI_MEMORY_APPLY,u.key?2048:1536,u,s,out);',
        'if(b&LC_LEFT)u.key=(u.key+2)%3;else if(b&LC_RIGHT)u.key=(u.key+1)%3;'
        'if(b&LC_CROSS){if(u.key==2)u.modal=0;else ali_action(ALI_MEMORY_APPLY,u.key?2048:1536,u,s,out);}')
    edit(tree,'core/ali_draw.inc','auto r=t.rect;roundbox(r.x,r.y,r.w,r.h,6,t.id==LC_ACCEPT||t.id==LC_DELETE?GREEN:0xff2b343e);',
         'auto r=t.rect;bool focused=u.modal==10&&((t.id==ALI_MEMORY_APPLY&&t.value==(u.key?2048:1536)&&u.key<2)||(t.id==LC_CANCEL&&u.key==2));'
         'roundbox(r.x,r.y,r.w,r.h,6,focused?0xff08685b:t.id==LC_ACCEPT||t.id==LC_DELETE?GREEN:0xff2b343e);')
