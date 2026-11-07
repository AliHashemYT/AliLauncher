package org.ps4java.services;

import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.nio.file.attribute.BasicFileAttributes;
import java.security.MessageDigest;
import java.util.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Manual two-pane file operations. No archive extraction, game launch or implicit conversion. */
final class FileManager {
    static final long MAX_BYTES=2L*1024*1024*1024,MAX_FILE=512L*1024*1024;
    static final int MAX_ENTRIES=20000,MAX_DEPTH=64,MAX_SELECTION=128;
    static final String TRASH=".alilauncher-trash",STAGE=".alilauncher-stage-";
    final LauncherServicesWorker w;final Path root;final List<Path> mounts;final boolean nativeProbe;
    FileManager(LauncherServicesWorker worker){this(worker,UsbContent.productionMounts(),true);}
    FileManager(LauncherServicesWorker worker,List<Path> roots){this(worker,roots,false);}
    FileManager(LauncherServicesWorker worker,List<Path> roots,boolean probe){nativeProbe=probe;w=worker;root=w.rootDirectory();mounts=new ArrayList<>();for(Path p:roots)mounts.add(p.toAbsolutePath().normalize());}
    static final class Budget {long bytes;int entries;void item(long n)throws IOException{if(n<0||n>MAX_FILE||++entries>MAX_ENTRIES||(bytes+=n)>MAX_BYTES)throw new IOException("Copy exceeds safe limit (20000 entries,512MiB per file,2GiB total)");}}
    static String name(String value)throws IOException{machine(value,180);if(value.isEmpty()||value.indexOf('/')>=0||value.indexOf('\\')>=0||value.startsWith(".alilauncher-")||value.equals(".")||value.equals(".."))throw new IOException("Choose a normal file name without path separators or reserved launcher prefixes");relative(Path.of("."),value);return value;}
    static Path exact(String value)throws IOException{try{Path p=Path.of(value);if(!p.isAbsolute()||!p.equals(p.normalize()))throw new IOException("Select a full file path without parent segments");machine(value,400);return p;}catch(InvalidPathException e){throw new IOException("File path is invalid");}}
    static BasicFileAttributes attributes(Path p)throws IOException{return Files.readAttributes(p,BasicFileAttributes.class,LinkOption.NOFOLLOW_LINKS);}
    static Path checkedExisting(Path base,Path target)throws IOException{
        Path b=base.toAbsolutePath().normalize(),p=target.toAbsolutePath().normalize();if(!p.startsWith(b))throw new IOException("Path is outside the selected instance or USB drive");machine(p.toString(),400);
        Path part=p.getRoot();for(Path segment:p){part=part.resolve(segment);BasicFileAttributes a=attributes(part);if(a.isSymbolicLink()||!a.isDirectory()&&!a.isRegularFile())throw new IOException("Linked or special files are not supported");if(!part.equals(p)&&!a.isDirectory())throw new IOException("Parent path is not a directory");}
        return p;
    }
    Path instance(Map<String,Object> q)throws Exception{return w.instance(q).resolve("game");}
    Path base(Map<String,Object>q,String pane,Path path)throws Exception{
        if(pane.equals("instance")){Path game=instance(q);if(!path.startsWith(game))throw new IOException("Instance pane is limited to this instance's game folder");return game;}
        if(!pane.equals("usb"))throw new IOException("Choose the USB or instance pane");for(Path m:mounts)if(path.startsWith(m))return m;throw new IOException("USB pane is limited to USB0 through USB7 mounted paths");
    }
    static boolean hidden(Path base,Path path){for(Path p:base.relativize(path)){String n=p.toString();if(n.equals(TRASH)||n.startsWith(STAGE))return true;}return false;}
    Path path(Map<String,Object>q,String pane,String value,boolean directory,boolean allowTrash)throws Exception{
        Path p=exact(value),b=base(q,pane,p);checkedExisting(b,p);if(!allowTrash&&hidden(b,p))throw new IOException("Internal backup/staging folders cannot be edited directly; use Restore");if(directory)requireDirectory(p);return p;
    }
    Path destination(Map<String,Object>q,String pane,String value,String leaf)throws Exception{Path parent=path(q,pane,value,true,false);return parent.resolve(name(leaf));}
    static Map<String,Object> row(Path p,String pane,boolean directory,boolean parent){return Json.map("id",p.toString(),"path",p.toString(),"title",parent?".. Parent folder":p.getFileName().toString(),"ps4Compatibility","FM "+(pane.equals("usb")?"USB":"instance")+(directory?" directory":" file"),"pane",pane,"directory",directory,"description",directory?"Folder":"File / manual copy; compatibility is not checked");}
    void listPane(Map<String,Object>q,String pane,Path dir,Path base,List<Object> rows)throws Exception{
        checkedExisting(base,dir);requireDirectory(dir);if(!dir.equals(base))rows.add(row(dir.getParent(),pane,true,true));int count=0;
        try(DirectoryStream<Path> stream=Files.newDirectoryStream(dir)){for(Path p:stream){w.control();if(++count>2048)throw new IOException("Folder contains more than2048 entries; organize into subfolders");if(hidden(base,p))continue;try{BasicFileAttributes a=attributes(p);if(a.isSymbolicLink()||!a.isRegularFile()&&!a.isDirectory())continue;checkedExisting(base,p);Map<String,Object> r=row(p,pane,a.isDirectory(),false);if(a.isRegularFile())r.put("description",a.size()+" bytes / manual file");rows.add(r);}catch(NoSuchFileException disconnected){throw new IOException("A device or file disappeared during listing; reconnect and Retry");}}}
    }
    Object list(Map<String,Object>q)throws Exception{
        Path game=instance(q);String selectedUsb=Json.text(q,"usbPath",""),selectedInstance=Json.text(q,"instancePath","");Path local=selectedInstance.isEmpty()?game:path(q,"instance",selectedInstance,true,false);List<Object> rows=new ArrayList<>();
        String usbPath="",usbMessage="";long usbFree=-1,usbTotal=-1;
        if(selectedUsb.isEmpty()){
            if(nativeProbe){Map<String,Object> scan=NativeUsb.inspect();usbMessage=Json.text(scan,"message","");for(Object v:Json.array(scan.get("rows"))){Map<String,Object> r=new LinkedHashMap<>(Json.object(v));r.put("ps4Compatibility","FM USB root");r.put("pane","usb");r.put("directory",true);rows.add(r);}}
            else for(Path m:mounts)try{checkedExisting(m,m);requireDirectory(m);Map<String,Object> r=row(m,"usb",true,false);r.put("ps4Compatibility","FM USB root");r.put("description","USB drive / open to browse");rows.add(r);}catch(IOException unavailable){}
        }
        else{Path remote=path(q,"usb",selectedUsb,true,false);Path b=base(q,"usb",remote);if(nativeProbe){int c=NativeUsb.directoryCode(remote);if(c!=0)throw new IOException("USB directory open/read failed; native code "+c+". Reconnect and Retry.");}listPane(q,"usb",remote,b,rows);usbPath=remote.toString();if(!nativeProbe){usbFree=remote.toFile().getUsableSpace();usbTotal=remote.toFile().getTotalSpace();}}
        listPane(q,"instance",local,game,rows);
        if(rows.size()>2048)throw new IOException("Combined folder listing exceeds2048 entries. Open smaller USB/instance subfolders; no files were omitted or changed.");
        rows.sort((a,b)->{try{Map<String,Object>x=Json.object(a),y=Json.object(b);int p=Json.text(x,"pane","").compareTo(Json.text(y,"pane",""));if(p!=0)return p;int kind=Boolean.compare(Json.flag(y,"directory",false),Json.flag(x,"directory",false));return kind!=0?kind:Json.text(x,"title","").compareToIgnoreCase(Json.text(y,"title",""));}catch(IOException e){throw new IllegalArgumentException(e);}});
        return Json.map("rows",rows,"fm",Json.map("usbPath",usbPath,"instancePath",local.toString(),"instanceRoot",game.toString(),"usbFreeBytes",usbFree,"usbTotalBytes",usbTotal,"instanceFreeBytes",nativeProbe?-1:local.toFile().getUsableSpace(),"instanceTotalBytes",nativeProbe?-1:local.toFile().getTotalSpace()),"message",selectedUsb.isEmpty()?usbMessage+" Choose a USB drive. Select files, Copy, choose destination, then Paste. Existing files require confirmation and recoverable backup.":"Manual file manager. World versions and mod compatibility are your responsibility; no automatic archive extraction. Space unavailable unless measured.");
    }
    void active()throws IOException{if(Files.exists(root.resolve("active.lock"),LinkOption.NOFOLLOW_LINKS))throw new IOException("Close Minecraft before copying, renaming, backing up or removing instance files");}
    void durability(Path p)throws IOException{try(FileChannel c=FileChannel.open(p,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){c.force(true);}}
    void copyFile(Path from,Path to,Budget budget)throws Exception{
        BasicFileAttributes before=attributes(from);if(!before.isRegularFile()||before.isSymbolicLink())throw new IOException("Copy source is not a regular file");budget.item(before.size());MessageDigest read=MessageDigest.getInstance("SHA-256");
        try(InputStream in=Files.newInputStream(from,LinkOption.NOFOLLOW_LINKS);FileChannel out=FileChannel.open(to,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
            byte[] block=new byte[65536];long bytes=0;for(int n;(n=in.read(block))!=-1;){w.control();if((bytes+=n)>before.size())throw new IOException("Source changed while copying; transaction cancelled");read.update(block,0,n);java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(block,0,n);while(b.hasRemaining())out.write(b);w.progress("file-manager-copy",bytes,before.size(),"Copying and verifying local files");}if(bytes!=before.size())throw new IOException("Source changed while copying");out.force(true);
        }
        BasicFileAttributes after=attributes(from);if(after.size()!=before.size()||!after.lastModifiedTime().equals(before.lastModifiedTime()))throw new IOException("Source changed while copying");
        if(!hex(read.digest()).equals(hash(to,"SHA-256")))throw new IOException("Copied file verification failed; original preserved");
    }
    static String hex(byte[] value){StringBuilder b=new StringBuilder();for(byte v:value)b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();}
    void copyTree(Path from,Path to,Budget budget)throws Exception{
        BasicFileAttributes a=attributes(from);if(a.isSymbolicLink()||!a.isRegularFile()&&!a.isDirectory())throw new IOException("Linked or special file rejected");
        if(a.isRegularFile()){copyFile(from,to,budget);return;}budget.item(0);Files.createDirectory(to);
        try(java.util.stream.Stream<Path> stream=Files.walk(from,MAX_DEPTH+1)){Iterator<Path> it=stream.iterator();while(it.hasNext()){Path p=it.next();w.control();if(p.equals(from))continue;Path rel=from.relativize(p);if(rel.getNameCount()>MAX_DEPTH)throw new IOException("Directory nesting exceeds64levels");if(hidden(from,p))throw new IOException("Internal backup folders cannot be copied recursively; choose ordinary content");checkedExisting(from,p);Path target=relative(to,rel.toString().replace('\\','/'));BasicFileAttributes entry=attributes(p);if(entry.isDirectory()){budget.item(0);Files.createDirectory(target);}else if(entry.isRegularFile())copyFile(p,target,budget);else throw new IOException("Linked or special file rejected");}}
    }
    String manifest(Path p)throws Exception{
        MessageDigest d=MessageDigest.getInstance("SHA-256");List<Path> files=new ArrayList<>();Budget budget=new Budget();
        if(Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))return hash(p,"SHA-256");
        try(java.util.stream.Stream<Path> stream=Files.walk(p,MAX_DEPTH+1)){Iterator<Path> it=stream.iterator();while(it.hasNext()){Path f=it.next();if(f.equals(p))continue;checkedExisting(p,f);if(p.relativize(f).getNameCount()>MAX_DEPTH)throw new IOException("Backup nesting limit");BasicFileAttributes a=attributes(f);budget.item(a.isRegularFile()?a.size():0);files.add(f);}}
        files.sort(Comparator.comparing(x->p.relativize(x).toString()));for(Path f:files){w.control();String rel=p.relativize(f).toString().replace('\\','/');String record=(Files.isDirectory(f,LinkOption.NOFOLLOW_LINKS)?"D ":"F ")+rel+"\n"+(Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS)?hash(f,"SHA-256"):"")+"\n";d.update(record.getBytes(java.nio.charset.StandardCharsets.UTF_8));}return hex(d.digest());
    }
    Path trashBase(Map<String,Object>q,String pane,Path p)throws Exception{Path b=base(q,pane,p),trash=b.resolve(TRASH);if(Files.exists(trash,LinkOption.NOFOLLOW_LINKS)){checkedExisting(b,trash);requireDirectory(trash);}else Files.createDirectory(trash);return trash;}
    Path trashItem(Map<String,Object>q,String pane,Path original,String reason)throws Exception{
        Path b=base(q,pane,original);if(original.equals(b)||hidden(b,original))throw new IOException("Cannot remove a drive root, game root or backup folder");Path trash=trashBase(q,pane,original),item=trash.resolve("item-"+UUID.randomUUID());Files.createDirectory(item);String digest=manifest(original);atomic(item.resolve("restore.json"),Json.encode(Json.map("schema",1,"original",original.toString(),"pane",pane,"digest",digest,"reason",reason)));moveNew(original,item.resolve("content"));
        try{if(!digest.equals(manifest(item.resolve("content"))))throw new IOException("Backup changed during move; rolling back");return item;}
        catch(Exception e){if(!Files.exists(original,LinkOption.NOFOLLOW_LINKS))moveNew(item.resolve("content"),original);throw e;}
    }
    static final class Install {Path stage,target,backup;Install(Path s,Path t){stage=s;target=t;}}
    static void rejectAlias(Path source,Path destination,Path target)throws IOException{
        if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)&&Files.isSameFile(source,target))throw new IOException("Source and destination identify the same file, including a USB mount alias");
        if(Files.isDirectory(source,LinkOption.NOFOLLOW_LINKS))for(Path p=destination;p!=null;p=p.getParent())if(Files.isSameFile(source,p))throw new IOException("Destination lies inside the source folder through a mount alias");
    }
    List<Path> selection(Map<String,Object>q,String pane,String key)throws Exception{
        List<Object> a=Json.array(q.get(key));if(a.isEmpty()||a.size()>MAX_SELECTION)throw new IOException("Select between1and128 files or folders");List<Path> result=new ArrayList<>();Set<String> names=new HashSet<>();
        for(Object v:a){Path p=path(q,pane,Json.string(v),false,false);Path b=base(q,pane,p);if(p.equals(b))throw new IOException("Select content inside a drive or game folder, not the root itself");if(!names.add(p.getFileName().toString().toLowerCase(Locale.ROOT)))throw new IOException("Selection contains duplicate destination names");for(Path old:result)if(p.startsWith(old)||old.startsWith(p))throw new IOException("Select either a folder or its children, not both");result.add(p);}return result;
    }
    Object copy(Map<String,Object>q)throws Exception{
        active();String sp=Json.text(q,"sourcePane",""),dp=Json.text(q,"destinationPane","");List<Path> sources=selection(q,sp,"sourcePaths");Path dest=path(q,dp,Json.text(q,"destinationPath",""),true,false);boolean overwrite=Json.flag(q,"overwrite",false);List<Install> work=new ArrayList<>();List<Path> committed=new ArrayList<>();List<Object> backups=new ArrayList<>();Budget budget=new Budget();
        for(Path source:sources){Path target=dest.resolve(name(source.getFileName().toString()));if(target.equals(source)||dest.startsWith(source))throw new IOException("Cannot paste a folder into itself or copy onto the same source");rejectAlias(source,dest,target);if(Files.exists(target,LinkOption.NOFOLLOW_LINKS)){path(q,dp,target.toString(),false,false);if(!overwrite)throw new IOException("Destination already exists: "+target.getFileName()+". Confirm overwrite to create a verified recoverable backup first.");}Path stage=dest.resolve(STAGE+UUID.randomUUID());work.add(new Install(stage,target));}
        boolean success=false;
        try{
            for(int i=0;i<work.size();i++){w.control();copyTree(sources.get(i),work.get(i).stage,budget);}
            for(Install item:work){w.control();if(Files.exists(item.target,LinkOption.NOFOLLOW_LINKS)){if(!overwrite)throw new IOException("Destination appeared during copy; original preserved");item.backup=trashItem(q,dp,item.target,"overwrite-backup");backups.add(item.backup.toString());}moveNew(item.stage,item.target);committed.add(item.target);}
            success=true;return Json.map("message","Copied and SHA-256 verified "+sources.size()+" selection(s). "+backups.size()+" prior item(s) retained in recoverable backups.","files",budget.entries,"bytes",budget.bytes,"backups",backups,"originalUnchanged",true);
        }finally{
            if(!success){for(int i=work.size()-1;i>=0;i--){Install item=work.get(i);if(committed.contains(item.target)&&Files.exists(item.target,LinkOption.NOFOLLOW_LINKS))removeTreeOrFile(item.target);if(item.backup!=null&&Files.exists(item.backup.resolve("content"),LinkOption.NOFOLLOW_LINKS)&&!Files.exists(item.target,LinkOption.NOFOLLOW_LINKS))moveNew(item.backup.resolve("content"),item.target);}}
            for(Install item:work)if(Files.exists(item.stage,LinkOption.NOFOLLOW_LINKS))removeTreeOrFile(item.stage);
        }
    }
    static void removeTreeOrFile(Path path)throws IOException{if(Files.isSymbolicLink(path))throw new IOException("Refusing linked transaction cleanup");if(Files.isDirectory(path,LinkOption.NOFOLLOW_LINKS))removeTree(path);else Files.delete(path);}
    Object rename(Map<String,Object>q)throws Exception{active();String pane=Json.text(q,"pane","");Path source=path(q,pane,Json.text(q,"path",""),false,false);if(source.equals(base(q,pane,source)))throw new IOException("Cannot rename a drive or game root");Path to=source.resolveSibling(name(Json.text(q,"name","")));moveNew(source,to);return Json.map("message","Renamed without changing file content","path",to.toString());}
    Object mkdir(Map<String,Object>q)throws Exception{active();String pane=Json.text(q,"pane","");Path to=destination(q,pane,Json.text(q,"parentPath",""),Json.text(q,"name",""));Files.createDirectory(to);return Json.map("message","Folder created","path",to.toString());}
    Object remove(Map<String,Object>q)throws Exception{active();String pane=Json.text(q,"pane","");List<Path> sources=selection(q,pane,"paths");List<Object> items=new ArrayList<>();try{for(Path p:sources)items.add(trashItem(q,pane,p,"user-remove").toString());}catch(Exception e){for(int i=items.size()-1;i>=0;i--)try{restore(Json.map("instanceId",Json.text(q,"instanceId",""),"pane",pane,"trashPath",items.get(i)));}catch(Exception ignored){}throw e;}return Json.map("message","Moved "+items.size()+" item(s) to recoverable Trash. Nothing permanently deleted.","backups",items);}
    Object trash(Map<String,Object>q)throws Exception{String pane=Json.text(q,"pane",""),value=Json.text(q,"path","");Path current=pane.equals("instance")?instance(q):path(q,pane,value,true,false),base=base(q,pane,current),trash=base.resolve(TRASH);List<Object> rows=new ArrayList<>();if(Files.exists(trash,LinkOption.NOFOLLOW_LINKS)){checkedExisting(base,trash);try(DirectoryStream<Path> entries=Files.newDirectoryStream(trash)){for(Path item:entries){if(rows.size()>=512)throw new IOException("Trash listing limit");checkedExisting(trash,item);if(!Files.isDirectory(item,LinkOption.NOFOLLOW_LINKS))continue;Map<String,Object> meta=Json.object(Json.parse(readText(item.resolve("restore.json"),8192)));rows.add(Json.map("id",item.toString(),"path",item.toString(),"title",Path.of(Json.text(meta,"original","")).getFileName().toString(),"description",Json.text(meta,"reason","Removed item"),"ps4Compatibility","FM Trash"));}}}return Json.map("rows",rows,"message","Restore preserves any existing destination; rename it first if needed.");}
    Object restore(Map<String,Object>q)throws Exception{active();String pane=Json.text(q,"pane","");Path item=exact(Json.text(q,"trashPath","")),b=base(q,pane,item),trash=b.resolve(TRASH);checkedExisting(trash,item);if(!item.getParent().equals(trash)||!item.getFileName().toString().startsWith("item-"))throw new IOException("Choose an item from this drive or instance Trash");Map<String,Object> meta=Json.object(Json.parse(readText(item.resolve("restore.json"),8192)));Path target=exact(Json.text(meta,"original",""));if(!base(q,pane,target).equals(b)||!pane.equals(Json.text(meta,"pane",""))||hidden(b,target))throw new IOException("Backup target does not belong to this pane");checkedExisting(b,target.getParent());if(Files.exists(target,LinkOption.NOFOLLOW_LINKS))throw new IOException("Restore destination exists; existing content preserved");Path content=item.resolve("content");checkedExisting(item,content);if(!Json.text(meta,"digest","").equals(manifest(content)))throw new IOException("Backup hash verification failed; restore was not applied");moveNew(content,target);Files.delete(item.resolve("restore.json"));Files.delete(item);return Json.map("message","Verified backup restored","path",target.toString());}
    Object handle(Map<String,Object>q,String action)throws Exception{if(action.equals("fm.list"))return list(q);if(action.equals("fm.copy"))return copy(q);if(action.equals("fm.rename"))return rename(q);if(action.equals("fm.mkdir"))return mkdir(q);if(action.equals("fm.remove"))return remove(q);if(action.equals("fm.trash"))return trash(q);if(action.equals("fm.restore"))return restore(q);throw new IOException("Unknown file manager action");}
}
