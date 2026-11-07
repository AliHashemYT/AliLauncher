package org.ps4java.services;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Production checks come from actual sceKernelOpen/Getdents/Close calls. */
final class NativeUsb {
    private static native String scan0();
    private static native int directory0(byte[] path);
    static int directoryCode(Path path)throws IOException {
        try{return directory0(path.toString().getBytes(StandardCharsets.UTF_8));}
        catch(UnsatisfiedLinkError missing){throw new IOException("Native USB filesystem bridge is not registered; no console USB check was performed");}
    }
    static Map<String,Object> inspect()throws IOException {
        final String text;
        try{text=scan0();}catch(UnsatisfiedLinkError missing){throw new IOException("Native USB mount scan is unavailable; do not infer that no USB is connected");}
        Map<String,Object> result=Json.object(Json.parse(text));
        if(!Json.flag(result,"nativeKernelChecks",false))throw new IOException("USB scan did not execute native filesystem checks");
        List<Object> rows=new ArrayList<>(),diagnostics=Json.array(result.get("diagnostics"));
        if(diagnostics.size()!=16)throw new IOException("USB scan did not check all sixteen mount paths");
        for(Object value:diagnostics){Map<String,Object>d=Json.object(value);String p=Json.text(d,"path","");
            if(!p.matches("/(mnt/)?usb[0-7]"))throw new IOException("Unexpected USB probe path");
            if(Json.flag(d,"accessible",false))rows.add(Json.map("id",p,"path",p,"title",p,"ps4Compatibility","USB directory","description","Native kernel directory open/read/close passed"));
        }
        result.put("rows",rows);result.put("message",rows.isEmpty()?"No readable USB mount found. Rescan or open USB diagnostics for actual native error codes.":rows.size()+" native USB mount paths readable. Choose a drive; aliases may refer to the same device.");
        return result;
    }
    static Map<String,Object> space(Path path) {
        return Json.map("available",false,"bytes",-1,"reason","Native filesystem free-space query is not implemented; capacity is unknown, never zero.");
    }
    static Map<String,Object> diagnostics()throws IOException {
        Map<String,Object> result=inspect();List<Object> rows=new ArrayList<>();
        for(Object value:Json.array(result.get("diagnostics"))){Map<String,Object>d=Json.object(value);String path=Json.text(d,"path","");
            int open=(int)Json.number(d,"openCode",-1),read=(int)Json.number(d,"readCode",-1),close=(int)Json.number(d,"closeCode",-1);
            rows.add(Json.map("id",path,"path",path,"title",path,"ps4Compatibility",Json.flag(d,"accessible",false)?"Native USB readable":"Native USB unavailable",
                "description","Open="+open+"; directory read="+read+"; close="+close+". "+reason(open!=0?open:read!=0?read:close)));
        }
        result.put("rows",rows);result.put("message","Actual kernel checks for all16USB paths. Codes:2 missing;13 permission;20 not a directory;30 read-only;78 unsupported. Rescan after reconnecting a PS4-readable FAT32/exFAT drive.");return result;
    }
    static String reason(int code){switch(code){case 0:return "Directory open/read/close passed.";case 2:return "Mount path absent.";case 13:return "Access denied in this application.";case 20:return "Path is not a directory.";case 30:return "Filesystem is read-only.";case 78:return "Operation unsupported.";default:return "Native filesystem error; retain diagnostic log.";}}
}
