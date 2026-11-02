// AliLauncher — created and maintained by AliHashemYT.
package org.ps4java.auth;
import java.io.IOException;
import java.util.Arrays;
/** Per-client files INSIDE app/user encrypted PS4 SaveData, never shared /data.
 * SaveData encryption is not a hardware keystore secure against privileged code
 * on a jailbroken console. No plaintext fallback or cross-client migration.
 */
final class ClientSession {
    private ClientSession(){}
    interface Store {
        int probe(String client)throws IOException;
        char[] restore(String client)throws IOException;
        void save(String client,char[]refresh)throws IOException;
        void forget(String client)throws IOException;
    }
    static final Store NATIVE=new Store(){
        public int probe(String client)throws IOException{return probeClient(client);}
        public char[] restore(String client)throws IOException{
            byte[] bytes=readClient(client);
            try{return PlatformSession.decode(client,bytes);}finally{if(bytes!=null)Arrays.fill(bytes,(byte)0);}
        }
        public void save(String client,char[]refresh)throws IOException{
            byte[] bytes=PlatformSession.encode(client,refresh);
            try{writeClient(client,bytes);}finally{Arrays.fill(bytes,(byte)0);}
        }
        public void forget(String client)throws IOException{forgetClient(client);}
    };
    private static native int probeClient(String client)throws IOException;
    private static native byte[] readClient(String client)throws IOException;
    private static native void writeClient(String client,byte[]bytes)throws IOException;
    private static native void forgetClient(String client)throws IOException;
}
