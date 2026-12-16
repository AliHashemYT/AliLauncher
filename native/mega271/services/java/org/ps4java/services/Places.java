package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.regex.Pattern;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: where the package and the downloaded games live, and which start route a Minecraft version uses.
 * The paths can be changed only by the PC tests; on the PS4 they never change. */
final class Places {
    static Path APP=Path.of("/app0");
    static Path PORT25=Path.of("/data/ps4java/port25/content");
    static Path ASSETS25=Path.of("/data/ps4java/port263/content/assets");
    static final Pattern VERSION25=Pattern.compile("[0-9][A-Za-z0-9._-]{0,31}");
    private Places(){}

    /** One line of /app0/runtime/generic17/versions.ini. */
    static final class Generic{
        final String version,sha1,index;final boolean stable,fabric;
        Generic(String version,boolean stable,String sha1,String index,boolean fabric){this.version=version;this.stable=stable;this.sha1=sha1;this.index=index;this.fabric=fabric;}
    }
    /** Lines that cannot be read are skipped: one bad line must not hide the other versions. */
    static Map<String,Generic> generic17(){
        Map<String,Generic>all=new LinkedHashMap<>();Path list=APP.resolve("runtime/generic17/versions.ini");
        try{
            if(!Files.isRegularFile(list,LinkOption.NOFOLLOW_LINKS))return all;
            for(String raw:LauncherServicesWorker.readText(list,8192).split("\n")){
                String line=raw.strip();if(line.isEmpty()||line.startsWith("#"))continue;String[]p=line.split(" +");
                if(p.length!=5||!p[0].matches("1\\.[0-9]{1,2}(\\.[0-9]{1,2})?")||!p[1].matches("stable|experimental")||!p[2].matches("[0-9a-f]{40}")||!p[3].matches("[A-Za-z0-9._-]{1,32}")||p[3].contains("..")||!p[4].matches("fabric|vanilla")){System.err.println("GENERIC17_LIST_LINE_SKIPPED");continue;}
                if(reviewed(p[0]))continue;
                all.putIfAbsent(p[0],new Generic(p[0],p[1].equals("stable"),p[2],p[3],p[4].equals("fabric")));
            }
        }catch(IOException unreadable){System.err.println("GENERIC17_LIST_UNREADABLE");}
        return all;
    }
    static List<String> listed25(){try{return Official25Install.listed(APP.resolve("game25/versions.ini"));}catch(IOException unreadable){return new ArrayList<>();}}
    static Path generic(Path root,String version){return root.resolve("shared/generic17/"+version);}
    static Path version25(String version){return PORT25.resolve("versions/"+version);}
    static boolean valid25(String version){return VERSION25.matcher(version).matches()&&!version.contains("..");}

    /** Versions with their own start route, made for this PS4 before 2.71. */
    static boolean reviewed(String version){return version.equals("1.20.1")||version.equals("1.8.9")||version.equals("26.3")||listed25().contains(version);}

    /** port263, port25, port17, or empty: the game belongs to no route this launcher has. Offline. */
    static String route(Path root,String version){
        if(version.equals("26.3"))return "port263";
        if(version.equals("1.20.1")||version.equals("1.8.9"))return "";
        if(version.equals(Game25Admission.BASELINE_ID)||listed25().contains(version))return "port25";
        if(generic17().containsKey(version))return "port17";
        if(!valid25(version))return "";
        if(Files.isRegularFile(version25(version).resolve(Game25Admission.FILE),LinkOption.NOFOLLOW_LINKS)||Files.isRegularFile(version25(version).resolve(Official25Install.RECEIPT),LinkOption.NOFOLLOW_LINKS))return "port25";
        return VersionCatalog.newerThanBaseline(root,version)?"port25":"";
    }
    /** The marker file of a game: its name is "<route>-instance.ini". */
    static String marker(String route,String version){return "schema=1\nminecraft="+version+"\nnativeJava="+(route.equals("port17")?17:25)+"\nfreshProfile=true\n";}
}
