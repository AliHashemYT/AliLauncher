package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipFile;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.70: the world format number of a Minecraft version. A world goes only into a game of exactly its own version, so an
 * older world is never opened by a newer game without the player knowing. */
final class WorldVersions {
    /** Versions that do not say it themselves, and the reviewed ones. */
    private static final Map<String,Integer>KNOWN=Map.of("1.20.1",3465,"26.3",5023,"26.4",5136,"1.13",1519,"1.13.1",1628,"1.13.2",1631);
    private WorldVersions(){}
    static int of(Path root,String version)throws IOException{
        Integer known=KNOWN.get(version);if(known!=null)return known;
        if(Places.valid25(version))for(Path client:new Path[]{Places.version25(version).resolve("client.jar"),Places.generic(root,version).resolve("client.jar")})if(Files.isRegularFile(client,LinkOption.NOFOLLOW_LINKS))
            try(ZipFile zip=new ZipFile(client.toFile())){Map<String,Object>about=Game25Admission.about(zip);long n=about==null||!version.equals(Json.text(about,"id",""))?0:Json.number(about,"world_version",0);if(n>0&&n<Integer.MAX_VALUE)return (int)n;}
        throw new IOException("The files of Minecraft "+version+" are not complete yet. Fix this game first, then copy the world.");
    }
}
