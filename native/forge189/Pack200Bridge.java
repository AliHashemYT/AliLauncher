package org.ps4java.forge189;

import java.io.*;
import java.util.jar.JarOutputStream;
import org.apache.commons.compress.harmony.unpack200.Archive;

/** Only the removed JDK Pack200 unpack call used by pinned Forge's own binary patches. */
public final class Pack200Bridge {
    private Pack200Bridge(){}
    public interface Unpacker {void unpack(InputStream input,JarOutputStream output)throws IOException;}
    public static Unpacker newUnpacker(){return (input,output)->{
        // Commons Compress tries reflective FilterInputStream unwrapping. A plain delegating
        // stream avoids opening java.io internals merely to decode pinned Forge patch data.
        InputStream source=new InputStream(){
            public int read()throws IOException{return input.read();}
            public int read(byte[] b,int off,int len)throws IOException{return input.read(b,off,len);}
            public long skip(long n)throws IOException{return input.skip(n);}
            public int available()throws IOException{return input.available();}
            public void close()throws IOException{input.close();}
        };
        Archive archive=new Archive(source,output);archive.setQuiet(true);archive.unpack();
        // ClassPatchManager reads its ByteArrayOutputStream immediately afterward. The
        // standalone decoder leaves this caller-owned JarOutputStream open; finish it
        // so the last entry and central directory are present before Forge parses it.
        output.finish();output.flush();
    };}
}
