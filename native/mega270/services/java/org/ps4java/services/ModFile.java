package org.ps4java.services;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.70: what a Fabric mod file says about itself and about the mods packed inside it. Nothing is loaded or run. */
final class ModFile {
    /** One fabric.mod.json: the file's own, or one of a packed mod. */
    static final class Info{
        final String id,version;final Map<String,Object>depends=new LinkedHashMap<>(),breaks=new LinkedHashMap<>();final List<String>provides=new ArrayList<>(),jars=new ArrayList<>();final boolean client;
        Info(byte[]text)throws IOException{
            // Some mods have real line ends inside strings. Fabric reads them, the strict parser does not.
            Map<String,Object>m=Json.object(Json.parse(new String(text,StandardCharsets.UTF_8).replace("﻿","").replaceAll("[\\x00-\\x1f]"," ")));
            id=Json.text(m,"id","");version=Json.text(m,"version","");if(!id.matches("[a-z][a-z0-9_-]{1,63}")||version.isEmpty())throw new IOException("Invalid Fabric mod identity");
            if(m.get("depends") instanceof Map)depends.putAll(Json.object(m.get("depends")));if(m.get("breaks") instanceof Map)breaks.putAll(Json.object(m.get("breaks")));
            if(m.get("provides") instanceof List)for(Object p:Json.array(m.get("provides")))if(p instanceof String)provides.add((String)p);
            if(m.get("jars") instanceof List)for(Object j:Json.array(m.get("jars")))if(j instanceof Map)jars.add(Json.text(Json.object(j),"file",""));
            client=!"server".equals(m.get("environment"));
        }
    }
    final Path path;final Info info;final List<Info>packed=new ArrayList<>();final boolean desktop;
    ModFile(Path path)throws Exception{
        this.path=path;boolean natives=false;
        for(ZipEntry e:LauncherServicesWorker.validatedZip(path,30000,1024L*1024*1024))natives|=isNative(e.getName());
        try(ZipFile zip=new ZipFile(path.toFile())){
            ZipEntry e=zip.getEntry("fabric.mod.json");if(e==null)throw new IOException("Not a Fabric mod");
            info=new Info(bytes(zip.getInputStream(e),1024*1024));
            for(String jar:info.jars){ZipEntry inner=zip.getEntry(jar);if(inner==null)throw new IOException("A part of this mod is missing");natives|=packed(zip.getInputStream(inner),0);}
        }
        desktop=natives;
    }
    static boolean isNative(String name){return name.toLowerCase(Locale.ROOT).matches(".*\\.(dll|so|dylib|jnilib|prx|sprx)");}
    private static byte[]bytes(InputStream in,int max)throws IOException{byte[]b=in.readNBytes(max+1);if(b.length>max)throw new IOException("This mod has a part that is too big");return b;}
    private boolean packed(InputStream source,int depth)throws IOException{
        if(depth>4||packed.size()>400)throw new IOException("This mod is packed too deep");
        Map<String,byte[]>jars=new HashMap<>();byte[]about=null;boolean natives=false;
        try(ZipInputStream in=new ZipInputStream(new ByteArrayInputStream(bytes(source,64*1024*1024)))){for(ZipEntry e;(e=in.getNextEntry())!=null;){
            natives|=isNative(e.getName());if(e.getName().equals("fabric.mod.json"))about=bytes(in,1024*1024);else if(e.getName().endsWith(".jar"))jars.put(e.getName(),bytes(in,64*1024*1024));}}
        if(about==null)return natives;Info i;try{i=new Info(about);}catch(IOException unreadable){return natives;}
        packed.add(i);for(String jar:i.jars)if(jars.containsKey(jar))natives|=packed(new ByteArrayInputStream(jars.get(jar)),depth+1);
        return natives;
    }

    /** The controller link of 26.x works only with a Controlify of exactly the known shape (game25/CONTRACT-FORMAT.md). */
    static boolean fitsLink(Path jar,Map<String,Object>rule){
        try(ZipFile zip=new ZipFile(jar.toFile())){
            ZipEntry loader=zip.getEntry(Json.text(rule,"class","")+".class"),api=null;if(loader==null)return false;
            if(!new ClassFacts(bytes(zip.getInputStream(loader),1024*1024)).members().get(1).contains(Json.text(rule,"method","")+" "+Json.text(rule,"descriptor","")))return false;
            for(Enumeration<? extends ZipEntry>all=zip.entries();all.hasMoreElements();){ZipEntry e=all.nextElement();if(!e.getName().matches("META-INF/(embeddedJars|jars)/sdl-api-[^/]*\\.jar"))continue;if(api!=null)return false;api=e;}
            if(api==null)return false;TreeMap<String,String>rows=new TreeMap<>();
            try(ZipInputStream in=new ZipInputStream(new ByteArrayInputStream(bytes(zip.getInputStream(api),16*1024*1024)))){for(ZipEntry e;(e=in.getNextEntry())!=null;)if(e.getName().matches("dev/isxander/sdl/[^/]+\\.class"))rows.put(e.getName(),AutoMods.sha256(in.readAllBytes()));}
            StringBuilder lines=new StringBuilder();for(Map.Entry<String,String>r:rows.entrySet())lines.append(r.getKey()).append(':').append(r.getValue()).append('\n');
            return !rows.isEmpty()&&Json.array(rule.get("sdlApi")).contains(AutoMods.sha256(lines.toString().getBytes(StandardCharsets.UTF_8)));
        }catch(Exception unreadable){return false;}
    }
    /** First settings for Sodium on the PS4: few chunk builders, and the memory allocator that asks the least of the
     * graphics driver. Only options this Sodium really has are written; Sodium fills in the rest. Empty: write nothing. */
    static String sodiumOptions(Path jar){
        Set<String>fields=new HashSet<>();
        try(ZipFile zip=new ZipFile(jar.toFile())){for(Enumeration<? extends ZipEntry>all=zip.entries();all.hasMoreElements();){ZipEntry e=all.nextElement();
            if(e.getName().matches(".*/SodiumGameOptions[^/]*\\.class"))fields.addAll(new ClassFacts(bytes(zip.getInputStream(e),1024*1024)).members().get(0));}}
        catch(Exception unreadable){return "";}
        boolean swap=false,arena=false;for(String f:fields){swap|=f.startsWith("SWAP L")&&f.contains("ArenaMemoryAllocator;");arena|=f.startsWith("arenaMemoryAllocator L");}
        if(!fields.contains("chunkBuilderThreads I"))return "";
        return "{\n  \"performance\": {\n    \"chunk_builder_threads\": 2\n  }"+(arena&&swap?",\n  \"advanced\": {\n    \"arena_memory_allocator\": \"SWAP\"\n  }":"")+"\n}\n";
    }
}
