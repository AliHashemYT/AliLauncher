package org.ps4java.services;
// AliLauncher — created and maintained by AliHashemYT. No native pass implied.
import java.util.*;
public final class NativeUsbReference {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("USB projection "+checks);}
    public static void main(String[]args)throws Exception{
        List<Object> paths=new ArrayList<>();
        for(int n=0;n<16;n++)paths.add(Json.map("path",(n<8?"/usb":"/mnt/usb")+(n%8),"accessible",n<8,"entrySampleCount",2,"childEntrySampleCount",0));
        Map<String,Object> scan=Json.map("nativeKernelChecks",true,"diagnostics",paths,"storage",Json.map("maps",new ArrayList<>()));
        check(Json.array(NativeUsb.project(Json.encode(scan)).get("rows")).isEmpty());
        Json.object(paths.get(3)).put("childEntrySampleCount",1);
        // Json.object returns the same Map in production; update the fixture explicitly.
        paths.set(3,Json.map("path","/usb3","accessible",true,"childEntrySampleCount",1));
        check(Json.array(NativeUsb.project(Json.encode(scan)).get("rows")).size()==1);
        scan.put("storage",Json.map("maps",List.of(Json.map("path","/usb0","mapCode",0,"status",0,"validationCode",0))));
        check(Json.array(NativeUsb.project(Json.encode(scan)).get("rows")).size()==2);
        scan.put("storage",Json.map("maps",List.of(Json.map("path","/usb0","mapCode",0,"status",1,"validationCode",0))));
        check(Json.array(NativeUsb.project(Json.encode(scan)).get("rows")).size()==1);
        paths.set(15,paths.get(0));boolean rejected=false;
        try{NativeUsb.project(Json.encode(scan));}catch(java.io.IOException expected){rejected=true;}check(rejected);
        System.out.println("{\"checks\":"+checks+",\"status\":\"PC_USB_projection_passed_not_PS4\"}");
    }
}
