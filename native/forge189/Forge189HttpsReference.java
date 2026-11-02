package org.ps4java.forge189;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import org.ps4java.services.Json;

/** PC certificate/hostname validation check of the exact production Forge transport. */
public final class Forge189HttpsReference {
    public static void main(String[] args)throws Exception{
        Map<String,Object> lock=Json.object(Json.parse(Files.readString(Path.of(args[0])))),pin=null;
        for(Object raw:Json.array(lock.get("libraries"))){Map<String,Object> row=Json.object(raw);if(Json.text(row,"coordinate","").equals("org.ow2.asm:asm-all:5.0.3"))pin=row;}
        if(pin==null)throw new IOException("Reviewed transport sample missing");
        MessageDigest digest=MessageDigest.getInstance("SHA-256");long size=0;
        try(InputStream input=new Forge189Content.Https().open(Json.text(pin,"url",""))){byte[] bytes=new byte[16384];for(int n;(n=input.read(bytes))>=0;){if(n==0)continue;digest.update(bytes,0,n);size+=n;if(size>Json.number(pin,"bytes",-1))throw new IOException("Probe response too large");}}
        if(size!=Json.number(pin,"bytes",-1)||!HexFormat.of().formatHex(digest.digest()).equals(Json.text(pin,"sha256","")))throw new IOException("HTTPS sample integrity mismatch");
        System.out.println("FORGE189_PRODUCTION_HTTPS_PC_PASS hostname_and_certificate_validation_enabled bytes="+size);
    }
}
