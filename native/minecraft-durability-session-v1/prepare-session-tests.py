"""Derive a separate real JNI wrapper with strict durability result checks."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def edit(t,a,b):assert t.count(a)==1,(a,t.count(a));return t.replace(a,b)
def main():
 t=(ROOT/'native/minecraft-socket-v1/session.cpp').read_text().replace('java_socket','java_durability').replace('Java socket stream','Java file durability').replace('SocketStreamProbe','DurabilityProbe').replace('javaSocket','javaDurability')
 t=edit(t,'env->GetStaticMethodID(cls,"run","()I")','env->GetStaticMethodID(cls,"run","(Ljava/lang/String;)I")')
 t=edit(t,'            state.invoked=1;if(stage)stage("Java file durability invoke");','            jstring root=env->NewStringUTF("/data/ps4java/gpu-probe");\n            if(exception(env)||!root){env->PopLocalFrame(nullptr);state.popped=1;return state.code=ENOMEM;}\n            state.invoked=1;if(stage)stage("Java file durability invoke");')
 t=edit(t,'env->CallStaticIntMethod(cls,run)','env->CallStaticIntMethod(cls,run,root)').replace('state.checks!=35','state.checks!=39')
 p=HERE/'session.cpp';assert not p.exists();p.write_text(t)
 t=(ROOT/'native/minecraft-socket-v1/test-session.py').read_text().replace('minecraft-socket-session-reference-v1','minecraft-durability-session-reference-v1').replace('java_socket','java_durability').replace('javaSocket','javaDurability').replace('SocketStreamProbe','DurabilityProbe').replace('SocketSessionReference','DurabilitySessionReference').replace('socket-session.dll','durability-session.dll').replace('run(){','run(String root){')
 # The fixture's driver native method must retain its original no-argument ABI.
 t=t.replace('static native String run();','static native String run();')
 t=t.replace("'return 35;'","'return 39;'").replace("'return 34;'","'return 38;'").replace("v['result']==35","v['result']==39")
 t=t.replace('public static int run(){','public static int run(String root){')
 p=HERE/'test-session.py';assert not p.exists();p.write_text(t)
if __name__=='__main__':main()
