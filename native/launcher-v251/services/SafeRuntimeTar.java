package org.ps4java.services;

// AliLauncher — created and maintained by AliHashemYT.
// Restricted regular-file/directory tar reader. Links, special files and
// extended headers are rejected; every runtime archive is separately pinned.
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;

final class SafeRuntimeTar {
    static final int MAX_ENTRIES=2048;
    static final long MAX_EXPANDED=256L*1024*1024,MAX_FILE=128L*1024*1024;
    interface Control {void run()throws IOException;}
    static void read(InputStream in,byte[]b,int n)throws IOException{
        int at=0;while(at<n){int k=in.read(b,at,n-at);if(k<0)throw new IOException("Truncated runtime archive");if(k>0)at+=k;}
    }
    static long octal(byte[]h,int at,int len)throws IOException{
        long value=0;boolean ended=false;
        for(int n=at;n<at+len;n++){int c=h[n]&255;if(c==0||c==' '){if(value>0)ended=true;continue;}if(ended||c<'0'||c>'7'||value>(Long.MAX_VALUE-7)/8)throw new IOException("Invalid runtime archive number");value=value*8+c-'0';}return value;
    }
    static String text(byte[]h,int at,int n)throws IOException{
        int end=at;while(end<at+n&&h[end]!=0){int c=h[end]&255;if(c<32||c>126)throw new IOException("Runtime archive uses unsupported path encoding");end++;}
        return new String(h,at,end-at,StandardCharsets.US_ASCII);
    }
    static Map<String,Object> extract(InputStream in,Path stage,String expectedRoot,Control control)throws Exception{
        requireDirectory(stage);Set<String>names=new HashSet<>();List<Object>files=new ArrayList<>();byte[]h=new byte[512],block=new byte[65536];long expanded=0;int entries=0;
        while(true){control.run();read(in,h,512);boolean zero=true;for(byte b:h)if(b!=0)zero=false;
            if(zero){read(in,h,512);for(byte b:h)if(b!=0)throw new IOException("Invalid runtime tar terminator");break;}
            if(++entries>MAX_ENTRIES)throw new IOException("Runtime archive entry limit");
            long expected=octal(h,148,8),sum=0;for(int n=0;n<512;n++)sum+=n>=148&&n<156?32:h[n]&255;if(sum!=expected)throw new IOException("Runtime tar checksum mismatch");
            String path=text(h,0,100),prefix=text(h,345,155);if(!prefix.isEmpty())path=prefix+"/"+path;
            boolean directory=h[156]=='5';if(!directory&&h[156]!=0&&h[156]!='0')throw new IOException("Runtime archive links/special files/extended headers are forbidden");
            if(directory&&path.endsWith("/"))path=path.substring(0,path.length()-1);
            if(!path.equals(expectedRoot)&&!path.startsWith(expectedRoot+"/"))throw new IOException("Runtime archive root mismatch");
            Path target=relative(stage,path);if(!names.add(path.toLowerCase(Locale.ROOT)))throw new IOException("Duplicate runtime archive path");
            long size=octal(h,124,12);if(size>MAX_FILE||(expanded+=size)>MAX_EXPANDED||directory&&size!=0)throw new IOException("Runtime archive expansion limit");
            if(directory){Files.createDirectories(target);requireDirectory(target);continue;}
            Files.createDirectories(target.getParent());
            try(OutputStream out=Files.newOutputStream(target,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
                for(long left=size;left>0;){control.run();int n=(int)Math.min(left,block.length);read(in,block,n);out.write(block,0,n);left-=n;}
            }
            long pad=(512-size%512)%512;if(pad>0)read(in,block,(int)pad);
            files.add(Json.map("path",path,"bytes",size,"sha256",hash(target,"SHA-256")));
        }
        // Consume bounded zero padding, forcing XZ checksum/footer validation.
        int tail=0;for(int b;(b=in.read())!=-1;){if(b!=0||++tail>1024*1024)throw new IOException("Unexpected runtime archive trailer");}
        return Json.map("files",files,"entries",entries,"expandedBytes",expanded);
    }
}
