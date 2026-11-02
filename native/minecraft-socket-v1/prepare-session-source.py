"""Derive the same local-frame adapter with socket mask/count verification."""
from pathlib import Path
HERE=Path(__file__).parent;ROOT=HERE.parents[1]
def main():
 p=HERE/'session.cpp';assert not p.exists()
 t=(ROOT/'native/nio-tcp-probe-v1/session.cpp').read_text().replace('ps4java_gpu_java_tcp','ps4java_gpu_java_socket').replace('Java TCP','Java socket stream').replace('TcpRuntimeProbe','SocketStreamProbe').replace('javaTcp','javaSocket').replace('state.checks!=32','state.checks!=31')
 a='            state.code=exception(env)||state.checks!=31?EPROTO:0;'
 assert t.count(a)==1
 t=t.replace(a,a+'\n            if(!state.code){jmethodID count=env->GetStaticMethodID(cls,"checks","()I");\n                if(exception(env)||!count)state.code=EPROTO;\n                else {state.checks=env->CallStaticIntMethod(cls,count);if(exception(env)||state.checks!=35)state.code=EPROTO;}}')
 p.write_text(t)
if __name__=='__main__':main()
