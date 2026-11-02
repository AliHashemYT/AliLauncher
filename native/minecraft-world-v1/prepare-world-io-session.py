from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
target=HERE/'world_io_session.cpp';assert not target.exists();old=(ROOT/'native/minecraft-durability-session-v1/session.cpp').read_text();count=json.loads((ROOT/'artifacts/minecraft-world-storage-java-v2.json').read_text())['expectedChecks'];assert count==57
t=old.replace('ps4java_gpu_java_durability','ps4java_gpu_java_world_io').replace('DurabilityProbe','WorldStorageProbe').replace('file durability','world storage').replace('javaDurability','javaWorldIo')
a='''            state.code=exception(env)||state.checks!=31?EPROTO:0;
            if(!state.code){jmethodID count=env->GetStaticMethodID(cls,"checks","()I");
                if(exception(env)||!count)state.code=EPROTO;
                else {state.checks=env->CallStaticIntMethod(cls,count);if(exception(env)||state.checks!=39)state.code=EPROTO;}}''';assert t.count(a)==1
t=t.replace(a,'            state.code=exception(env)||state.checks!='+str(count)+'?EPROTO:0;');target.write_text(t)
