package org.ps4java.services;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.regex.Pattern;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Bounded local review/export only. Nothing is uploaded automatically. */
final class CrashPreview {
    static final long MAX_SOURCE = 8L * 1024 * 1024;
    static final int MAX_TAIL = 128 * 1024, MAX_LINES = 200, MAX_LINE = 4096;
    static final Pattern SECRET = Pattern.compile("(?i)(\\btoken\\b|access[ _.-]?token|refresh[ _.-]?token|authorization|bearer[ \\t]|password|passwd|client[ _.-]?secret|device[ _.-]?code|user[ _.-]?code|id[ _.-]?token|xsts|identitytoken|minecraftservices.com/.*[?]|xboxlive.com/.*[?])");
    static final Pattern JWT = Pattern.compile("(?<![A-Za-z0-9_-])[A-Za-z0-9_-]{12,}\\.[A-Za-z0-9_-]{12,}\\.[A-Za-z0-9_-]{8,}(?![A-Za-z0-9_-])");
    static final Pattern OPAQUE = Pattern.compile("(?<![A-Za-z0-9_-])[A-Za-z0-9_+/=-]{64,}(?![A-Za-z0-9_-])");
    static final Pattern EMAIL = Pattern.compile("[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}");
    static final Pattern IPV4 = Pattern.compile("(?<![0-9])(?:[0-9]{1,3}\\.){3}[0-9]{1,3}(?::[0-9]{1,5})?(?![0-9])");
    static final Pattern IPV6 = Pattern.compile("(?i)(?<![A-Za-z0-9])(?:[a-f0-9]{0,4}:){2,}[a-f0-9:.]{0,20}(?:%[A-Za-z0-9]+)?");
    static final Pattern PLAYER_ID = Pattern.compile("(?i)(?<![a-f0-9])[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}(?![a-f0-9])");
    static final Pattern CHAT = Pattern.compile("(?i)(\\[CHAT\\]|(?:^|\\s)<[^>]{1,64}>|whispers to|whispers:|says:|joined the game|left the game|UUID of player|logged in with entity|GameProfile|username|playername|player name|user.name|xuid|auth_uuid|auth_player|sessionid|session id)");
    static final Pattern PATH = Pattern.compile("(?i)(?:[A-Z]:[\\\\/]|/(?:data|mnt|app0|user|home|Users|tmp)/)[^\\s\\\"'<>]*");
    final LauncherServicesWorker w; final Path root;
    CrashPreview(LauncherServicesWorker worker){w=worker;root=w.rootDirectory();}

    static String sanitize(String original){
        if(original.length()>MAX_LINE)return "[overlong log line omitted]";
        StringBuilder clean=new StringBuilder();for(int i=0;i<original.length();i++){char c=original.charAt(i);if(c=='\t'||c>=32&&c!=127)clean.append(c);}
        String line=clean.toString();
        if(SECRET.matcher(line).find())return "[credential-bearing log line omitted]";
        if(CHAT.matcher(line).find())return "[chat/account identity line omitted]";
        line=JWT.matcher(line).replaceAll("[token omitted]");
        line=OPAQUE.matcher(line).replaceAll("[long identifier omitted]");
        line=EMAIL.matcher(line).replaceAll("[email omitted]");
        line=IPV4.matcher(line).replaceAll("[network address omitted]");
        line=IPV6.matcher(line).replaceAll("[network address omitted]");
        line=PLAYER_ID.matcher(line).replaceAll("[player identifier omitted]");
        return PATH.matcher(line).replaceAll("[local path omitted]");
    }
    Path source(Map<String,Object> q)throws Exception{
        Path instance=w.instance(q),game=instance.resolve("game");
        String id=Json.text(q,"contentId","");
        if(!id.isEmpty()){
            Path file=relative(game,id);String first=id.split("/",2)[0];
            if(!Set.of("logs","crash-reports").contains(first)||!file.getParent().equals(game.resolve(first)))throw new IOException("Choose a log from this instance's Logs tab");
            validateSource(file);return file;
        }
        Path chosen=null;long newest=Long.MIN_VALUE;int seen=0;
        // Prefer a real crash report, otherwise the most recent ordinary log.
        for(String kind:new String[]{"crash-reports","logs"}){
            Path dir=checked(root,game.resolve(kind));
            if(!Files.isDirectory(dir,LinkOption.NOFOLLOW_LINKS))continue;
            try(DirectoryStream<Path> files=Files.newDirectoryStream(dir)){for(Path file:files){w.control();if(++seen>2048)throw new IOException("Too many logs; choose a specific file");
                if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.isSymbolicLink(file))continue;
                String name=file.getFileName().toString().toLowerCase(Locale.ROOT);if(!name.endsWith(".log")&&!name.endsWith(".txt"))continue;
                checked(root,file);if(Files.size(file)>MAX_SOURCE)continue;long time=Files.getLastModifiedTime(file,LinkOption.NOFOLLOW_LINKS).toMillis();if(chosen==null||time>newest){chosen=file;newest=time;}
            }}
            if(chosen!=null)break;
        }
        if(chosen==null)throw new IOException("No bounded crash report or log exists for this instance yet");
        validateSource(chosen);return chosen;
    }
    void validateSource(Path file)throws IOException{
        checked(root,file);if(Files.isSymbolicLink(file)||!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)>MAX_SOURCE)throw new IOException("Select a regular log up to8MiB; linked files are rejected");
        String name=file.getFileName().toString().toLowerCase(Locale.ROOT);if(!name.endsWith(".log")&&!name.endsWith(".txt"))throw new IOException("Select a .log or .txt report");
    }
    static final class Review {String text,digest;List<Object> rows;boolean tail;int redacted;}
    Review review(Map<String,Object> q)throws Exception{
        Path file=source(q);long size=Files.size(file);ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        // Avoid desktop mmap/fast-copy. Seek the tail using the same file-channel API used by downloads.
        try(FileChannel in=FileChannel.open(file,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)){
            in.position(Math.max(0,size-MAX_TAIL));ByteBuffer block=ByteBuffer.allocate(8192);int remaining=MAX_TAIL;
            while(remaining>0){w.control();block.clear();block.limit(Math.min(block.capacity(),remaining));int n=in.read(block);if(n<0)break;if(n==0)continue;bytes.write(block.array(),0,n);remaining-=n;}
        }
        String raw=new String(bytes.toByteArray(),StandardCharsets.UTF_8);boolean tail=size>MAX_TAIL;
        if(tail){int first=raw.indexOf('\n');raw=first<0?"[tail contained one overlong line]":raw.substring(first+1);}
        ArrayDeque<String> lines=new ArrayDeque<>();int redacted=0;
        for(String line:raw.split("\\r?\\n",-1)){String value=sanitize(line);if(!value.equals(line))redacted++;if(lines.size()==MAX_LINES)lines.removeFirst();lines.addLast(value);}
        String warning="AliLauncher by AliHashemYT — sanitized local report\nReview before sharing. Automated redaction cannot guarantee removal of every personal detail.\n";
        String text=warning+String.join("\n",lines)+"\n";String digest=hex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
        List<Object> rows=new ArrayList<>();rows.add(Json.map("id","export-"+digest,"actionId",digest,"path",Json.text(q,"contentId",""),"title","Export this sanitized report locally","description","Review the lines below first. Export does not upload anything.","ps4Compatibility","Export sanitized report"));int index=0;for(String line:lines)rows.add(Json.map("id","sanitized-"+index++,"title",line,"ps4Compatibility","Sanitized local preview"));
        Review result=new Review();result.text=text;result.digest=digest;result.rows=rows;result.tail=tail;result.redacted=redacted;return result;
    }
    static String hex(byte[] bytes){StringBuilder s=new StringBuilder();for(byte b:bytes)s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();}
    Object handle(Map<String,Object> q,String action)throws Exception{
        Review result=review(q);
        if(action.equals("logs.sanitizedPreview"))return Json.map("rows",result.rows,"reviewSha256",result.digest,"redactedLines",result.redacted,"tailOnly",result.tail,"message","Sanitized local preview. Review before exporting; nothing was uploaded.","uploaded",false,"automaticSharing",false);
        if(!action.equals("logs.sanitizedExport"))throw new IOException("Unsupported log review action");
        if(!Json.flag(q,"confirmSanitizedExport",false))throw new IOException("Review the sanitized preview and confirm export first");
        if(!result.digest.equals(Json.text(q,"reviewSha256","")))throw new IOException("Log changed after preview; review it again before export");
        Path dir=root.resolve("shared-reports");w.mkdir(dir);Path file=checked(root,dir.resolve("alilauncher-sanitized-"+result.digest.substring(0,20)+".txt"));
        byte[] data=result.text.getBytes(StandardCharsets.UTF_8);
        if(Files.exists(file,LinkOption.NOFOLLOW_LINKS)){
            if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)!=data.length||!Arrays.equals(Files.readAllBytes(file),data))throw new IOException("Existing report differs; no file overwritten");
        }else{
            Path stage=checked(root,dir.resolve(".report-"+UUID.randomUUID()+".pending"));
            try{try(FileChannel out=FileChannel.open(stage,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){ByteBuffer buffer=ByteBuffer.wrap(data);while(buffer.hasRemaining())out.write(buffer);out.force(true);}w.control();moveNew(stage,file);}finally{Files.deleteIfExists(stage);}
        }
        return Json.map("rows",result.rows,"reviewSha256",result.digest,"path",file.toString(),"message","Sanitized report saved locally. No network upload occurred; review before sending it to anyone.","uploaded",false,"automaticSharing",false);
    }
}
