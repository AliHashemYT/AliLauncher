"""AliLauncher by AliHashemYT. 2.63 frontend: SDL3-era versions (26.4, and later ones listed in
/app0/game25/versions.ini) as their own instances on the generic Java 25 route, game25.bin.

From the 2.62 frontend (2.53 objects + the 2.62 platform object):
- store.cpp: an instance with port25-instance.ini is launchable only if its version equals the marker, the
  version is listed by the package, game25.bin + ready.ini are present, and the install receipt exists.
  So an instance whose version was changed is refused: a world never opens in another version.
- handoff.cpp: /app0/game25.bin joins the three allowed exec targets.
- platform.cpp: seeds one "Minecraft <v> Vanilla" instance per listed version; Java 17 boot refuses port25
  tickets; port25 instances exec game25.bin; the return notice is read from port263 and port25 (newer wins).
- ps4-real-minecraft-launch.jar: LauncherAccount (the 2.35 source + the 2.63 install hook) and the new
  Official25Install; every other entry byte-identical. session.cpp is recompiled with the new jar hash
  (minecraft_inputs.h), so eboot.bin and game-c2.bin (build_c2.py) accept the new jar.
"""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'launcher-v251'))
from common import ROOT, LLVM, bind, output, report, run

JDK17 = ROOT / '.deps/jdk-17.0.16+8/bin'
DEV235 = Path(r'G:\OrbisCraft-Builds\alilauncher-dev235\run-20261102T202142911730Z')


def once(text, old, new):
    assert text.count(old) == 1, old[:120]
    return text.replace(old, new)


def checked(cmd, out, label):
    row = run(cmd, out, label)
    assert not row['exitCode'], row['log']['path']
    return row


STORE_HELPERS = r'''
/* 2.63: SDL3-era versions on the generic Java 25 route (game25.bin). */
static bool lc_game25_value(const char*v){size_t n=strlen(v);if(n<1||n>32||v[0]<'0'||v[0]>'9'||strstr(v,".."))return false;for(;*v;++v)if(!((*v>='a'&&*v<='z')||(*v>='A'&&*v<='Z')||(*v>='0'&&*v<='9')||*v=='.'||*v=='_'||*v=='-'))return false;return true;}
static bool lc_game25_read(const std::string&path,char*body,size_t cap){if(!plain(path,false))return false;FILE*f=fopen(path.c_str(),"rb");if(!f)return false;size_t n=fread(body,1,cap-1,f);bool ok=!ferror(f)&&feof(f)&&n<cap-1&&!memchr(body,0,n);fclose(f);body[ok?n:0]=0;return ok;}
extern "C" int lc_game25_listed(const char*version){
 if(!version||!lc_game25_value(version))return 0;char body[1025];if(!lc_game25_read("/app0/game25/versions.ini",body,sizeof(body)))return 0;char*save=nullptr;
 for(char*line=strtok_r(body,"\n",&save);line;line=strtok_r(nullptr,"\n",&save)){size_t n=strlen(line);if(n&&line[n-1]=='\r')line[--n]=0;if(!strcmp(line,version))return 1;}
 return 0;
}
/* 0 and the version when the instance holds a valid port25-instance.ini; ENOENT without one; EPROTO for a bad one. */
extern "C" int lc_game25_marker(const char*id,char*version,size_t cap){
 if(!id||!ident(id)||!version||cap<33)return EINVAL;version[0]=0;std::string path=std::string("/data/ps4java/launcher/v1/instances/")+id+"/port25-instance.ini";
 struct stat st={};if(lstat(path.c_str(),&st))return errno==ENOENT?ENOENT:EPROTO;char body[257];if(!lc_game25_read(path,body,sizeof(body)))return EPROTO;
 unsigned seen=0;char found[40]={};char*save=nullptr;
 for(char*line=strtok_r(body,"\n",&save);line;line=strtok_r(nullptr,"\n",&save)){size_t n=strlen(line);if(n&&line[n-1]=='\r')line[--n]=0;char*value=strchr(line,'=');if(!value)return EPROTO;*value++=0;unsigned bit=0;
  if(!strcmp(line,"schema")){bit=1;if(strcmp(value,"1"))return EPROTO;}else if(!strcmp(line,"minecraft")){bit=2;if(!lc_game25_value(value))return EPROTO;snprintf(found,sizeof(found),"%s",value);}
  else if(!strcmp(line,"nativeJava")){bit=4;if(strcmp(value,"25"))return EPROTO;}else if(!strcmp(line,"freshProfile")){bit=8;if(strcmp(value,"true"))return EPROTO;}else return EPROTO;
  if(seen&bit)return EPROTO;seen|=bit;}
 if(seen!=15)return EPROTO;snprintf(version,cap,"%s",found);return 0;
}
extern "C" int lc_game25_instance(const LcInstance*i){char v[40];return lc_game25_marker(i->id,v,sizeof(v))!=ENOENT;}
/* A fresh instance for a game25 version, complete or not at all: version, mode and marker are written into
 * the staging folder before the single rename that makes it appear. */
extern "C" int lc_create_game25(LcStore*s,const char*name,const char*version,LcInstance*out){
 if(!lc_game25_value(version))return bad(s,EINVAL,"Invalid version");std::string stage;int e=newitem(s,name,"vanilla",1536,out,stage);if(e)return bad(s,e,"Cannot create instance");
 snprintf(out->minecraft,sizeof(out->minecraft),"%s",version);snprintf(out->gameMode,sizeof(out->gameMode),"auto");snprintf(out->compatibility,sizeof(out->compatibility),"experimental");
 e=lc_atomic((stage+"/port25-instance.ini").c_str(),(std::string("schema=1\nminecraft=")+version+"\nnativeJava=25\nfreshProfile=true\n").c_str());
 if(e)return bad(s,e,"Incomplete instance kept in staging");return commit(s,stage,out);
}
/* Why a marker instance cannot start, or nullptr. */
static const char* lc_game25_reason(const LcInstance*i){
 static char text[200];char v[40];int m=ident(i->id)?lc_game25_marker(i->id,v,sizeof(v)):EINVAL;if(m==ENOENT)return nullptr;
 if(m)snprintf(text,sizeof(text),"This instance's Java 25 marker (port25-instance.ini) is damaged; its worlds are untouched");
 else if(strcmp(v,i->minecraft)||strcmp(i->loader,"vanilla"))snprintf(text,sizeof(text),"This instance belongs to Minecraft %s; its worlds stay with that version",v);
 else if(!lc_game25_listed(v))snprintf(text,sizeof(text),"Minecraft %s is not offered by this AliLauncher package",v);
 else if(!plain("/app0/game25.bin",false)||!plain("/app0/game25/ready.ini",false)||!plain("/app0/game25/boot.jar",false))snprintf(text,sizeof(text),"The Java 25 game runtime is missing from this package");
 else snprintf(text,sizeof(text),"Minecraft %s files are not installed yet; restart the launcher online to finish the verified download",v);
 return text;
}
/* Instances made for one version keep it: their worlds were written by that version. */
static const char* lc_version_locked(const LcInstance*i,const char*version,const char*loader){
 static char text[200];char v[40];int m=lc_game25_marker(i->id,v,sizeof(v));
 if(m!=ENOENT){if(m||strcmp(version,v)||strcmp(loader,"vanilla")){snprintf(text,sizeof(text),"This instance was made for Minecraft %s; its worlds stay with that version. Create a new instance for another version",m?"(Java 25)":v);return text;}return nullptr;}
 struct stat st={};std::string old=std::string("/data/ps4java/launcher/v1/instances/")+i->id+"/port263-instance.ini";
 if(!lstat(old.c_str(),&st)&&(strcmp(version,"26.3")||strcmp(loader,"vanilla"))){snprintf(text,sizeof(text),"This instance was made for Minecraft 26.3; its worlds stay with that version. Create a new instance for another version");return text;}
 return nullptr;
}
'''

STORE_SUPPORTED = r'''int lc_launch_supported(const LcInstance*i){
 {char marker[40];int m=ident(i->id)?lc_game25_marker(i->id,marker,sizeof(marker)):EINVAL;if(m!=ENOENT){
  if(m||strcmp(marker,i->minecraft)||strcmp(i->loader,"vanilla")||!lc_game25_listed(i->minecraft))return ENOTSUP;
  return plain("/app0/game25.bin",false)&&plain("/app0/game25/ready.ini",false)&&plain("/app0/game25/boot.jar",false)&&
         plain(std::string("/data/ps4java/port25/content/versions/")+i->minecraft+"/game25-receipt.ini",false)?0:ENOTSUP;}}
'''


def store(text):
    t = once(text, 'int lc_launch_supported(const LcInstance*i){\n', STORE_HELPERS + STORE_SUPPORTED)
    t = once(t, 'LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;strcpy(v.minecraft,version);',
             'LcInstance v;if(readmeta(instance(s,i->id),&v))return EINVAL;if(const char*locked=lc_version_locked(&v,version,loader))return bad(s,EPERM,locked);strcpy(v.minecraft,version);')
    t = once(t, 'if(lc_launch_supported(&v))return bad(s,ENOTSUP,',
             'if(lc_launch_supported(&v)&&lc_game25_reason(&v))return bad(s,ENOTSUP,lc_game25_reason(&v));\n if(lc_launch_supported(&v))return bad(s,ENOTSUP,')
    t = once(t, 'std::vector<std::string> artFiles={"appearance.ini"};',
             'std::vector<std::string> artFiles={"appearance.ini","port25-instance.ini","port263-instance.ini"};')
    t = once(t, 'strcpy(v.compatibility,!strcmp(version,"26.3")&&!strcmp(loader,"vanilla")?"experimental":',
             'strcpy(v.compatibility,(!strcmp(version,"26.3")||lc_game25_listed(version))&&!strcmp(loader,"vanilla")?"experimental":')
    return t


def handoff(text):
    return once(text, 'strcmp(target,"/app0/game263.bin")&&strcmp(target,"/app0/game-c2.bin")',
                'strcmp(target,"/app0/game263.bin")&&strcmp(target,"/app0/game-c2.bin")&&strcmp(target,"/app0/game25.bin")')


PLATFORM_SEED = r'''extern "C" int lc_game25_listed(const char*);
extern "C" int lc_game25_marker(const char*,char*,size_t);
extern "C" int lc_game25_instance(const LcInstance*);
extern "C" int lc_create_game25(LcStore*,const char*,const char*,LcInstance*);
/* 2.63: one fresh "Minecraft <v> Vanilla" per version listed for game25.bin. Never converts an existing
 * instance (its worlds stay with the version that made them). */
static int seed25(){
 char body[1025]={};{FILE*f=fopen("/app0/game25/versions.ini","rb");if(!f)return 0;size_t n=fread(body,1,sizeof(body)-1,f);bool ok=!ferror(f)&&feof(f)&&n<sizeof(body)-1;fclose(f);if(!ok)return EIO;body[n]=0;}
 int result=0;char*save=nullptr;
 for(char*line=strtok_r(body,"\n",&save);line;line=strtok_r(nullptr,"\n",&save)){size_t n=strlen(line);if(n&&line[n-1]=='\r')line[--n]=0;if(!n||line[0]=='#'||!lc_game25_listed(line))continue;
  /* Any instance marked for this version counts: marked instances are created complete, and their version cannot be changed. */
  bool have=false;for(int i=0;i<store.count&&!have;i++){char v[40];if(!lc_game25_marker(store.items[i].id,v,sizeof(v))&&!strcmp(v,line))have=true;}if(have)continue;
  std::string name=std::string("Minecraft ")+line+" Vanilla";LcInstance fresh={};int c=lc_create_game25(&store,name.c_str(),line,&fresh);
  if(c&&!result)result=c;}
 return result;
}
static int seed263(){'''

NOTICE_OLD = r''' if(orbiscraft_frontend_only()){FILE*f=fopen("/data/ps4java/port263/last-game-error.ini","rb");if(f){Ali240Notice outcome;char message[320];if(ali240_read_notice(f,&outcome)&&ali240_notice_text(outcome,message,sizeof(message)))ui.message=message;fclose(f);}}'''
NOTICE_NEW = r''' if(orbiscraft_frontend_only()){
  /* 2.63: 26.3 (game263.bin) and the Java 25 route (game25.bin) each leave a notice; show the newer one. */
  struct stat a={},b={};bool has263=!lstat("/data/ps4java/port263/last-game-error.ini",&a)&&S_ISREG(a.st_mode),has25=!lstat("/data/ps4java/port25/last-game-error.ini",&b)&&S_ISREG(b.st_mode);
  bool use25=has25&&(!has263||b.st_mtime>=a.st_mtime);
  FILE*f=has263||has25?fopen(use25?"/data/ps4java/port25/last-game-error.ini":"/data/ps4java/port263/last-game-error.ini","rb"):nullptr;
  if(f){Ali240Notice outcome;char message[320];if(ali240_read_notice(f,&outcome)&&ali240_notice_text(outcome,message,sizeof(message))){std::string text=message;
   if(use25){std::string version="(Java 25)";char selectedId[48]={};FILE*g=fopen((std::string(ROOT)+"/selected.ini").c_str(),"rb");if(g){char line[96]={};if(fgets(line,sizeof(line),g))sscanf(line,"id=%47s",selectedId);fclose(g);}
    for(int i=0;i<store.count;i++){char v[40];if(!strcmp(store.items[i].id,selectedId)&&!lc_game25_marker(store.items[i].id,v,sizeof(v))){version=v;break;}}
    size_t at=text.find("Minecraft 26.3");if(at!=std::string::npos)text.replace(at,14,"Minecraft "+version);}
   ui.message=text;}fclose(f);}}'''


def platform(text):
    t = once(text, 'static int seed263(){', PLATFORM_SEED)
    t = once(t, 'event("experimental263_profile_seed",seed263());', 'event("experimental263_profile_seed",seed263());event("game25_profile_seed",seed25());')
    t = once(t, 'selected=store.items[i];if(!strcmp(selected.minecraft,"26.3")){event("experimental263_ticket_rejected_in_Java17",ENOTSUP);lc_release(&store);return 0;}',
             'selected=store.items[i];if(!strcmp(selected.minecraft,"26.3")||lc_game25_instance(&selected)){event("experimental263_ticket_rejected_in_Java17",ENOTSUP);lc_release(&store);return 0;}')
    t = once(t, 'c=!strcmp(selected.minecraft,"26.3")?orbiscraft_handoff_exec_target("/app0/game263.bin"):',
             'c=lc_game25_instance(&selected)?orbiscraft_handoff_exec_target("/app0/game25.bin"):!strcmp(selected.minecraft,"26.3")?orbiscraft_handoff_exec_target("/app0/game263.bin"):')
    t = once(t, NOTICE_OLD, NOTICE_NEW)
    return t


def jar(out, base_jar, steps):
    src = out / 'jar-src'
    src.mkdir()
    la = (DEV235 / 'LauncherAccount.java').read_text(encoding='utf8')
    la = once(la, 'try{org.ps4java.services.Official263Install.ensure(directory,ui);}catch(Exception experimental){System.err.println("EXPERIMENTAL263_INSTALL_INCOMPLETE type="+experimental.getClass().getName());ui.stage("26.3 install incomplete; existing game versions remain available. Verified downloads retained.");}return 0;',
              'try{org.ps4java.services.Official263Install.ensure(directory,ui);}catch(Exception experimental){System.err.println("EXPERIMENTAL263_INSTALL_INCOMPLETE type="+experimental.getClass().getName());ui.stage("26.3 install incomplete; existing game versions remain available. Verified downloads retained.");}'
              'try{org.ps4java.services.Official25Install.ensure(directory,ui);}catch(Exception experimental){System.err.println("GAME25_INSTALL_INCOMPLETE type="+experimental.getClass().getName());ui.stage("Newer Minecraft install incomplete; existing game versions remain available. Verified downloads retained.");}return 0;')
    (src / 'LauncherAccount.java').write_text(la, encoding='utf8')
    shutil.copyfile(HERE / 'Official25Install.java', src / 'Official25Install.java')
    classes = out / 'jar-classes'
    # Same compiler and flags as the 2.35 LauncherAccount build, against the shipped 2.53 jar.
    steps.append(checked([JDK17 / 'javac.exe', '--release', '17', '-encoding', 'UTF-8', '-cp', base_jar, '-d', classes,
                          src / 'LauncherAccount.java', src / 'Official25Install.java'], out, 'compile-launcher-jar-263'))
    # Control: the unchanged 2.35 source must reproduce the shipped LauncherAccount classes byte for byte.
    control = out / 'jar-control'
    steps.append(checked([JDK17 / 'javac.exe', '--release', '17', '-encoding', 'UTF-8', '-cp', base_jar, '-d', control,
                          DEV235 / 'LauncherAccount.java', ROOT / 'native/minecraft-263/game/Official263Install.java'], out, 'compile-launcher-jar-control'))
    new = {p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob('*.class')}
    target = out / 'ps4-real-minecraft-launch.jar'
    with zipfile.ZipFile(base_jar) as old:
        names = old.namelist()
        for p in control.rglob('*.class'):
            name = p.relative_to(control).as_posix()
            assert name in names and old.read(name) == p.read_bytes(), 'control differs: ' + name
        changed = sorted(n for n in new if n.startswith('org/ps4java/auth/LauncherAccount'))
        added = sorted(n for n in new if n.startswith('org/ps4java/services/Official25Install'))
        assert set(new) == set(changed) | set(added) and added and all(n not in names for n in added), sorted(new)
        assert all(n in names for n in changed)
        stamp = old.getinfo('org/ps4java/auth/LauncherAccount.class').date_time
        with zipfile.ZipFile(target, 'w') as z:
            for info in old.infolist():
                z.writestr(info, new.get(info.filename, old.read(info.filename)))
            for name in added:
                info = zipfile.ZipInfo(name, stamp)
                z.writestr(info, new[name])
    with zipfile.ZipFile(base_jar) as a, zipfile.ZipFile(target) as b:
        assert b.namelist() == names + added
        for n in names:
            if n not in changed:
                assert a.read(n) == b.read(n), n
    return target, changed, added


def main():
    base = json.loads((ROOT / 'artifacts/frontend253.json').read_text())
    f262 = json.loads((ROOT / 'artifacts/frontend262.json').read_text())
    assert bind(base['executable']['path']) == base['executable'] and bind(f262['executable']['path']) == f262['executable']
    base_out = Path(base['outputDirectory'])
    labels = {Path(c['log']['path']).stem: c['command'] for c in base['commands']}
    l262 = {Path(c['log']['path']).stem: c['command'] for c in f262['commands']}
    out = output('alilauncher-frontend263')
    print(out, flush=True)
    steps = []

    # 1. The jar and its pinned hash.
    assert bind(base['jar']['path']) == base['jar']
    new_jar, changed, added = jar(out, Path(base['jar']['path']), steps)
    snap = bind(new_jar)
    header = (base_out / 'minecraft_inputs.h').read_text()
    pattern = r'("[^"]*/ps4-real-minecraft-launch\.jar",\s*)' + str(base['jar']['bytes']) + r'ULL,\s*"' + base['jar']['sha256'] + '"'
    header, n = re.subn(pattern, lambda m: m.group(1) + str(snap['bytes']) + 'ULL,"' + snap['sha256'] + '"', header)
    assert n == 1
    sess = out / 'session'
    sess.mkdir()
    (sess / 'minecraft_inputs.h').write_text(header)
    for name in ('launch_profile.h', 'session.cpp'):
        shutil.copyfile(base_out / name, sess / name)

    # 2. Sources.
    tree = base_out / 'frontend-source'
    edits = {'store': ('core/store.cpp', store), 'handoff': ('auth/handoff.cpp', handoff)}
    new_objs = {}
    for key, (rel, fn) in edits.items():
        src = tree / rel
        dst = out / key / src.name
        dst.parent.mkdir()
        dst.write_text(fn(src.read_text(encoding='utf8')), encoding='utf8')
        label = 'native-frontend-' + key
        cmd = list(labels[label])
        assert Path(cmd[cmd.index('-c') + 1]) == src, cmd[cmd.index('-c') + 1]
        old_obj = cmd[cmd.index('-o') + 1]
        cmd[cmd.index('-c') + 1] = str(dst)
        cmd[cmd.index('-o') + 1] = str(out / Path(old_obj).name)
        cmd[1:1] = ['-I', str(src.parent)]
        steps.append(checked(cmd, out, 'compile-' + key + '-263'))
        new_objs[old_obj] = cmd[cmd.index('-o') + 1]
    psrc = Path(f262['platformSource']['path'])
    pdst = out / 'platform' / 'platform.cpp'
    pdst.parent.mkdir()
    pdst.write_text(platform(psrc.read_text(encoding='utf8')), encoding='utf8')
    pcmd = list(l262['compile-platform-262'])
    pcmd[pcmd.index('-c') + 1] = str(pdst)
    old_pobj = pcmd[pcmd.index('-o') + 1]
    assert Path(old_pobj) == Path(f262['platformObject']['path'])
    pcmd[pcmd.index('-o') + 1] = str(out / 'frontend-platform.o')
    steps.append(checked(pcmd, out, 'compile-platform-263'))
    new_objs[old_pobj] = str(out / 'frontend-platform.o')
    scmd = list(labels['native-session'])
    s_src = scmd[scmd.index('-c') + 1]
    assert Path(s_src) == base_out / 'session.cpp'
    scmd = [a.replace(str(base_out), str(sess)) if a.startswith(str(base_out)) and not a.endswith('.o') else a for a in scmd]
    old_sobj = scmd[scmd.index('-o') + 1]
    scmd[scmd.index('-o') + 1] = str(out / 'session.o')
    steps.append(checked(scmd, out, 'compile-session-263'))
    new_objs[old_sobj] = str(out / 'session.o')

    # 3. Relink the 2.62 link with the four objects.
    link = list(l262['link-C1-262'])
    for old, new in new_objs.items():
        assert link.count(old) == 1, old
        link[link.index(old)] = new
    elf = out / 'launcher263.elf'
    link[link.index('-o') + 1] = str(elf)
    steps.append(checked(link, out, 'link-C1-263'))
    data = elf.read_bytes()
    assert snap['sha256'].encode() in data and base['jar']['sha256'].encode() not in data
    for need in (b'/app0/game25.bin', b'/app0/game25/versions.ini', b'port25-instance.ini', b'game25-receipt.ini',
                 b'/data/ps4java/port25/last-game-error.ini', b'/app0/game263.bin', b'/app0/game-c2.bin'):
        assert need in data, need
    report('frontend263.json', dict(schema=1, status='frontend_game25_route_linked', outputDirectory=str(out),
        base=bind(ROOT / 'artifacts/frontend262.json'), executable=bind(elf), jar=snap, baseJar=base['jar'],
        jarChanged=changed, jarAdded=added, objects={Path(k).name: bind(v) for k, v in new_objs.items()},
        sources=[bind(p) for p in (out / 'store/store.cpp', out / 'handoff/handoff.cpp', pdst, sess / 'minecraft_inputs.h',
                                   out / 'jar-src/LauncherAccount.java', HERE / 'Official25Install.java')],
        replacements=new_objs, builder=bind(__file__), commands=steps, physicalPS4Tested=False))


if __name__ == '__main__':
    main()
