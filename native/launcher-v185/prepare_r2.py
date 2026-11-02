from pathlib import Path
H=Path(__file__).parent;S=H/'r2';S.mkdir(exist_ok=False)
for p in list(H.glob('*.h'))+list(H.glob('*.cpp'))+list(H.glob('*.java')):(S/p.name).write_bytes(p.read_bytes())
p=S/'store.cpp';t=p.read_text()
t=t.replace('return !r.empty()&&r.back()!=\'/\';','return r.size()<512&&r.back()!=\'/\'&&(r[0]==\'/\'||(r.size()>3&&r[1]==\':\'&&r[2]==\'/\'));')
t=t.replace('write(lock,body,strlen(body));fsync(lock);close(lock);','bool lockOk=write(lock,body,strlen(body))==(ssize_t)strlen(body)&&!fsync(lock);int lockClose=close(lock);if(!lockOk||lockClose){lc_release(s);return EIO;}')
p.write_text(t)
p=S/'platform.cpp';t=p.read_text()
needle='if(ok&&sscanf(line,"id=%47s",id)==1)for(int i=0;i<store.count;i++)'
replace='char selectedId[48]={},activeId[48]={};\\n'
# Selection and lease must agree with the one-use ticket before any JVM starts.
replace='''char selectedId[48]={},activeId[48]={};
 const std::string choice=std::string(ROOT)+"/selected.ini",active=std::string(ROOT)+"/active.lock";
 if(regular(choice.c_str())&&regular(active.c_str())){
  FILE*g=fopen(choice.c_str(),"rb");if(g){if(fgets(line,sizeof(line),g))sscanf(line,"id=%47s",selectedId);fclose(g);}
  g=fopen(active.c_str(),"rb");if(g){if(fgets(line,sizeof(line),g))sscanf(line,"id=%47s",activeId);fclose(g);}
 }
 if(ok&&sscanf(line,"id=%47s",id)==1&&!strcmp(id,selectedId)&&!strcmp(id,activeId))for(int i=0;i<store.count;i++)'''
# Keep the ticket line separate from selected/lease reads.
replace=replace.replace('if(ok&&sscanf(line,','if(ok&&sscanf(ticketLine,')
t=t.replace('char id[48]={};FILE*f=', 'char id[48]={};char ticketLine[96]={};FILE*f=')
t=t.replace('bool ok=fgets(line,sizeof(line),f)!=nullptr;','bool ok=fgets(ticketLine,sizeof(ticketLine),f)!=nullptr;')
assert needle in t;t=t.replace(needle,replace);p.write_text(t)
p=S/'ui.cpp';t=p.read_text()
t=t.replace('#include <math.h>','#include <math.h>\\n#include <time.h>')
needle='  text(290,562,"Each instance has its own saves, mods, settings and screenshots.",0,MUTED);'
replacement='''  if(s.count){char when[64]="Never played";time_t played=(time_t)s.items[u.selected].lastPlayed;if(played>0){struct tm*parts=localtime(&played);if(parts)strftime(when,sizeof(when),"%d %b %Y  %H:%M",parts);}text(290,551,std::string("Last played: ")+when,0,MUTED);}
  if(u.message.empty())text(290,594,"Separate saves and settings. Shared verified game libraries.",0,MUTED);'''
assert needle in t;t=t.replace(needle,replacement)
t=t.replace('  text(290,599,"RAM 1536 MiB baseline  /  2048 MiB experimental",0,MUTED);','')
t=t.replace('u.selected=std::max(0,s.count-1);u.tab=0;','if(modal!=4)u.selected=std::max(0,s.count-1);u.tab=0;')
p.write_text(t)
t=(H/'build.py').read_text().replace('native-launcher-build-1.85-v1.json','native-launcher-build-1.85-v2.json')
t=t.replace("HERE/'InstanceSelection.java'","HERE/'r2/InstanceSelection.java'").replace("source=HERE/(name+'.cpp')","source=HERE/'r2'/(name+'.cpp')").replace("str(HERE)]","str(HERE/'r2')]").replace("str(HERE),'-isystem'","str(HERE/'r2'),'-isystem'").replace("HERE.glob('*.h')","(HERE/'r2').glob('*.h')")
(H/'build_v2.py').write_text(t)
