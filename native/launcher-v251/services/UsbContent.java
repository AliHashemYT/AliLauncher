package org.ps4java.services;

import java.io.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;
import static org.ps4java.services.LauncherServicesWorker.*;

/** AliLauncher — created and maintained by AliHashemYT.
 * Original bounded USB content transactions. Never launches or upgrades a world. */
final class UsbContent {
    static final long MAX_BYTES=2L*1024*1024*1024, MAX_ITEM=512L*1024*1024;
    static final int MAX_FILES=20000;
    final LauncherServicesWorker w; final Path root; final List<Path> mounts; final boolean nativeProbe;
    UsbContent(LauncherServicesWorker worker){this(worker,productionMounts(),true);}
    // Package-private injection is solely for the host filesystem reference test.
    UsbContent(LauncherServicesWorker worker,List<Path> roots){this(worker,roots,false);}
    UsbContent(LauncherServicesWorker worker,List<Path> roots,boolean probe){nativeProbe=probe;w=worker;root=w.rootDirectory();mounts=new ArrayList<>();for(Path p:roots)mounts.add(p.toAbsolutePath().normalize());}
    static List<Path> productionMounts(){List<Path> r=new ArrayList<>();for(int i=0;i<8;i++)r.add(Paths.get("/usb"+i));for(int i=0;i<8;i++)r.add(Paths.get("/mnt/usb"+i));return r;}
    static Path safe(Path base,Path path,boolean exists)throws IOException{
        Path b=base.toAbsolutePath().normalize(),p=path.toAbsolutePath().normalize();
        if(!p.startsWith(b)||p.toString().getBytes(StandardCharsets.UTF_8).length>400||p.toString().chars().anyMatch(c->c<32||c==127))throw new IOException("USB path is outside the selected drive or too long");
        Path part=p.getRoot();for(Path element:p){part=part.resolve(element);if(Files.exists(part,LinkOption.NOFOLLOW_LINKS)){if(Files.isSymbolicLink(part))throw new IOException("Linked USB paths are not supported");}else if(exists)throw new IOException("USB device or file is unavailable; reconnect and retry");}
        return p;
    }
    Path usb(String value,boolean directory)throws IOException{
        if(value.isEmpty()||value.indexOf('\0')>=0||value.indexOf('\\')>=0&&File.separatorChar!='\\')throw new IOException("Select a mounted USB location");
        Path raw=Path.of(value);if(!raw.isAbsolute()||!raw.equals(raw.normalize()))throw new IOException("USB paths must not contain parent or current-directory segments");
        for(Path base:mounts)if(raw.startsWith(base)){Path p=safe(base,raw,true);if(directory)requireDirectory(p);else if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS))throw new IOException("USB special file rejected");return p;}
        throw new IOException("Select a file on USB0 through USB7");
    }
    int category(Map<String,Object> q)throws IOException{int c=(int)Json.number(q,"category",0);if(c<0||c>8||c==5||c==6)throw new IOException("This category cannot be imported from USB");return c;}
    static boolean candidate(String name,int c){String n=name.toLowerCase(Locale.ROOT);return c==0?n.endsWith(".jar"):c==7?n.matches(".*\\.(png|jpe?g)"):c==8?n.endsWith(".mrpack")||n.endsWith(".ocinstance.zip"):n.endsWith(".zip");}
    Object list(Map<String,Object> q)throws Exception{
        int c=category(q);String value=Json.text(q,"usbPath","");List<Object> rows=new ArrayList<>();
        if(value.isEmpty()){if(nativeProbe)return NativeUsb.inspect();for(Path base:mounts)try{Path p=usb(base.toString(),true);rows.add(row(p,"USB directory","Mounted USB drive"));}catch(IOException unavailable){}return Json.map("rows",rows,"message",rows.isEmpty()?"No USB drive found. Connect a FAT32/exFAT drive and Retry.":"Choose a USB drive; existing files are never overwritten");}
        Path dir=usb(value,true);Path base=null;for(Path m:mounts)if(dir.startsWith(m)){base=m;break;}
        if(!dir.equals(base))rows.add(Json.map("id",dir.getParent().toString(),"path",dir.getParent().toString(),"title",".. Parent folder","ps4Compatibility","USB directory","description","Go back"));
        try(DirectoryStream<Path> items=Files.newDirectoryStream(dir)){for(Path item:items){w.control();if(rows.size()>=512)throw new IOException("Folder contains too many files; use smaller USB folders");safe(base,item,true);String name=item.getFileName().toString();if(name.startsWith("."))continue;String query=Json.text(q,"query","").toLowerCase(Locale.ROOT);if(!query.isEmpty()&&!name.toLowerCase(Locale.ROOT).contains(query))continue;if(Files.isDirectory(item,LinkOption.NOFOLLOW_LINKS)){boolean world=Files.isRegularFile(safe(base,item.resolve("level.dat"),false),LinkOption.NOFOLLOW_LINKS);rows.add(row(item,world?"USB world":"USB directory",world?"World folder; import only into a matching Minecraft version":"Open folder"));}else if(Files.isRegularFile(item,LinkOption.NOFOLLOW_LINKS)&&candidate(name,c)){if(Files.size(item)>MAX_ITEM)continue;rows.add(row(item,"USB file",Files.size(item)+" bytes / local import; PS4 compatibility unverified"));}}}
        rows.sort((a,b)->{try{Map<String,Object>x=Json.object(a),y=Json.object(b);String xs=Json.text(x,"ps4Compatibility",""),ys=Json.text(y,"ps4Compatibility","");int k=Boolean.compare(xs.equals("USB file"),ys.equals("USB file"));return k!=0?k:Json.text(x,"title","").compareToIgnoreCase(Json.text(y,"title",""));}catch(IOException e){throw new IllegalArgumentException(e);}});
        return Json.map("rows",rows,"message",dir.toString()+" — select folder to browse; Import selected never overwrites content");
    }
    static Map<String,Object> row(Path p,String type,String detail){return Json.map("id",p.toString(),"path",p.toString(),"title",p.getFileName().toString(),"ps4Compatibility",type,"description",detail);}
    static final class Budget {long bytes;int files;void add(long n)throws IOException{if(n<0||n>MAX_ITEM||++files>MAX_FILES||(bytes+=n)>MAX_BYTES)throw new IOException("Import exceeds safe file-count or expanded-size limits");}}
    void copyOne(Path from,Path to,Budget budget)throws Exception{
        long size=Files.size(from);budget.add(size);String expected=hash(from,"SHA-256");
        try(InputStream in=Files.newInputStream(from,LinkOption.NOFOLLOW_LINKS);FileChannel out=FileChannel.open(to,StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS)){
            byte[] block=new byte[65536];long bytes=0;for(int n;(n=in.read(block))!=-1;){w.control();bytes+=n;if(bytes>size)throw new IOException("USB source changed during copy");java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(block,0,n);while(b.hasRemaining())out.write(b);w.progress("usb-copy",bytes,size,"Copying and verifying local USB content");}if(bytes!=size)throw new IOException("USB source changed during copy");out.force(true);
        }
        if(!expected.equals(hash(to,"SHA-256"))||Files.size(from)!=size)throw new IOException("USB copy verification failed; original preserved");
    }
    void copyFolder(Path from,Path to,Budget budget)throws Exception{
        requireDirectory(from);Files.createDirectory(to);try(java.util.stream.Stream<Path> all=Files.walk(from,65)){Iterator<Path> it=all.iterator();while(it.hasNext()){Path p=it.next();w.control();safe(from,p,true);if(p.equals(from))continue;if(from.relativize(p).getNameCount()>64)throw new IOException("USB folder nesting exceeds64levels");String rel=from.relativize(p).toString().replace('\\','/');if(rel.endsWith("/session.lock")||rel.equals("session.lock"))continue;Path target=relative(to,rel);if(Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS)){budget.add(0);Files.createDirectory(target);}else if(Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS))copyOne(p,target,budget);else throw new IOException("USB special file rejected");}}
    }
    List<ZipEntry> archive(Path p)throws Exception{
        List<ZipEntry> entries=validatedZip(p,MAX_FILES,MAX_BYTES);
        // Inflate every entry under its declared bound, checking CRC too. Zip central
        // directory sizes alone are not proof against forged-size archives.
        try(ZipFile z=new ZipFile(p.toFile())){byte[] b=new byte[65536];for(ZipEntry e:entries){w.control();if(e.isDirectory())continue;CRC32 crc=new CRC32();long n=0;try(InputStream in=z.getInputStream(z.getEntry(e.getName()))){for(int count;(count=in.read(b))!=-1;){w.control();if((n+=count)>e.getSize())throw new IOException("Archive entry exceeds its declared size");crc.update(b,0,count);}}if(n!=e.getSize()||crc.getValue()!=e.getCrc())throw new IOException("Archive data or CRC is invalid");}}
        return entries;
    }
    void extractWorld(Path archive,Path stage)throws Exception{
        List<ZipEntry> entries=archive(archive);String prefix=null;
        for(ZipEntry e:entries)if(!e.isDirectory()&&(e.getName().equals("level.dat")||e.getName().endsWith("/level.dat"))){String candidate=e.getName().substring(0,e.getName().length()-9);if(prefix==null)prefix=candidate;else if(!prefix.equals(candidate))throw new IOException("World ZIP must contain exactly one world");}
        if(prefix==null||!prefix.isEmpty()&&prefix.substring(0,prefix.length()-1).contains("/"))throw new IOException("World ZIP needs level.dat at its root or in one enclosing folder");
        Files.createDirectory(stage);try(ZipFile z=new ZipFile(archive.toFile())){for(ZipEntry e:entries){if(!e.getName().startsWith(prefix))throw new IOException("World ZIP contains files outside its world folder");String rel=e.getName().substring(prefix.length());if(rel.isEmpty()||rel.equals("session.lock"))continue;if(e.isDirectory()){String n=rel.endsWith("/")?rel.substring(0,rel.length()-1):rel;Path target=relative(stage,n);Files.createDirectories(target);continue;}Path target=relative(stage,rel);Files.createDirectories(target.getParent());try(InputStream in=z.getInputStream(z.getEntry(e.getName()));OutputStream out=Files.newOutputStream(target,StandardOpenOption.CREATE_NEW,LinkOption.NOFOLLOW_LINKS)){if(w.copy(in,out,e.getSize())!=e.getSize())throw new IOException("Truncated world archive");}}}
    }
    /** Bounded NBT skip parser reads only DataVersion and legacy format version. */
    static final class WorldNbt {
        int dataVersion=-1,format=-1;long items;final DataInputStream in;
        WorldNbt(InputStream source){in=new DataInputStream(source);}
        String text()throws IOException{int n=in.readUnsignedShort();if(n>32767)throw new IOException("World NBT name too long");byte[] b=new byte[n];in.readFully(b);return new String(b,StandardCharsets.UTF_8);}
        void skip(long n)throws IOException{if(n<0||n>16*1024*1024)throw new IOException("World NBT length rejected");while(n>0){long k=in.skip(n);if(k<=0){in.readByte();k=1;}n-=k;}}
        void value(int type,String path,int depth)throws IOException{if(depth>64||++items>1000000)throw new IOException("World NBT nesting or entry limit");switch(type){case 1:skip(1);break;case 2:skip(2);break;case 3:int n=in.readInt();if(path.equals("Data/DataVersion"))dataVersion=n;if(path.equals("Data/version"))format=n;break;case 4:case 6:skip(8);break;case 5:skip(4);break;case 7:skip(in.readInt());break;case 8:text();break;case 9:int t=in.readUnsignedByte(),count=in.readInt();if(count<0||count>1000000||t==0&&count!=0)throw new IOException("Invalid NBT list");for(int i=0;i<count;i++)value(t,"",depth+1);break;case 10:while(true){int child=in.readUnsignedByte();if(child==0)break;String name=text();value(child,path.isEmpty()?name:path+"/"+name,depth+1);}break;case 11:skip(4L*in.readInt());break;case 12:skip(8L*in.readInt());break;default:throw new IOException("Invalid world NBT tag");}}
        void read()throws IOException{if(in.readUnsignedByte()!=10)throw new IOException("World level.dat is not a compound");text();value(10,"",0);}
    }
    void worldVersion(Path stage,String target,String confirmed)throws Exception{
        Path file=stage.resolve("level.dat");if(!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)>16*1024*1024)throw new IOException("World level.dat is missing or oversized");
        if(!target.equals(confirmed))throw new IOException("Confirm the USB world was created by Minecraft "+target+" before importing");
        try(InputStream raw=Files.newInputStream(file,LinkOption.NOFOLLOW_LINKS);GZIPInputStream gzip=new GZIPInputStream(raw);InputStream bounded=new FilterInputStream(gzip){long n;public int read()throws IOException{int x=super.read();if(x>=0&&++n>16*1024*1024)throw new IOException("World NBT expanded size limit");return x;}public int read(byte[] b,int o,int l)throws IOException{int x=in.read(b,o,(int)Math.min(l,16*1024*1024-n+1));if(x>0&&(n+=x)>16*1024*1024)throw new IOException("World NBT expanded size limit");return x;}public long skip(long l)throws IOException{long total=0;byte[] scratch=new byte[(int)Math.min(8192,l)];while(total<l){int k=read(scratch,0,(int)Math.min(scratch.length,l-total));if(k<0)break;total+=k;}return total;}}){WorldNbt n=new WorldNbt(bounded);n.read();if(target.equals("1.20.1")&&n.dataVersion!=3465)throw new IOException("World DataVersion does not match Minecraft1.20.1; use a matching isolated instance");if(target.equals("1.8.9")&&(n.dataVersion!=-1||n.format!=19133))throw new IOException("This world is not the confirmed legacy Anvil format; never downgrade a newer world");if(!target.equals("1.20.1")&&!target.equals("1.8.9"))throw new IOException("World import is restricted to verified game versions");}
    }
    String cleanName(String value)throws IOException{if(value.isEmpty()||value.length()>96||value.indexOf('/')>=0||value.indexOf('\\')>=0)throw new IOException("Choose a shorter import filename without path separators");relative(root,value);return value;}
    Object importContent(Map<String,Object> q)throws Exception{
        int c=category(q);Path source=usb(Json.text(q,"sourcePath",""),false);if(c==8)return importPack(q,source);
        Path instance=w.instance(q);Properties meta=properties(instance.resolve("instance.ini"));String mc=meta.getProperty("minecraft",""),loader=meta.getProperty("loader","");
        Path destination;
        if(c==7)return importIcon(q,instance,source);
        if(c==4){String name=Json.text(q,"name",source.getFileName().toString().replaceFirst("(?i)\\.zip$",""));destination=instance.resolve("game/saves").resolve(cleanName(name));}
        else if(c==1){String world=Json.text(q,"world","");Path selected=relative(instance.resolve("game"),world);if(!selected.getParent().equals(instance.resolve("game/saves")))throw new IOException("Choose an existing world in this instance for the data pack");requireDirectory(selected);destination=selected.resolve("datapacks").resolve(cleanName(source.getFileName().toString()));}
        else destination=instance.resolve("game").resolve(c==0?"mods":c==2?"resourcepacks":"shaderpacks").resolve(cleanName(source.getFileName().toString()));
        checked(root,destination);if(Files.exists(destination,LinkOption.NOFOLLOW_LINKS))throw new IOException("Content with this name already exists; rename the USB copy. Existing content preserved.");
        Path stage=destination.resolveSibling(".usb-import-"+UUID.randomUUID());checked(root,stage);boolean done=false;
        try{
            Files.createDirectories(destination.getParent());
            if(c==4){if(Files.isDirectory(source,LinkOption.NOFOLLOW_LINKS))copyFolder(source,stage,new Budget());else{if(!candidate(source.toString(),c))throw new IOException("Choose a world folder or ZIP archive");extractWorld(source,stage);}worldVersion(stage,mc,Json.text(q,"confirmWorldVersion",""));}
            else{if(!candidate(source.toString(),c)||!Files.isRegularFile(source,LinkOption.NOFOLLOW_LINKS))throw new IOException("File type does not match the selected content category");archive(source);copyOne(source,stage,new Budget());if(c==0)return importMod(instance,stage,destination,mc,loader);else validatePack(stage,c,mc);}
            w.control();moveNew(stage,destination);done=true;return Json.map("message","Imported "+destination.getFileName()+" into this instance; original USB content unchanged","path",destination.toString(),"originalUnchanged",true,"ps4Verified",false);
        }finally{if(!done&&Files.exists(stage,LinkOption.NOFOLLOW_LINKS)){if(Files.isDirectory(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);else Files.delete(stage);}}
    }
    void validatePack(Path p,int c,String mc)throws Exception{try(ZipFile z=new ZipFile(p.toFile())){if(c==3){boolean shader=false;Enumeration<? extends ZipEntry> entries=z.entries();while(entries.hasMoreElements())if(entries.nextElement().getName().startsWith("shaders/")){shader=true;break;}if(!shader)throw new IOException("Shader ZIP has no shaders folder");return;}ZipEntry e=z.getEntry("pack.mcmeta");if(e==null||e.getSize()>65536)throw new IOException("Pack metadata is missing or oversized");Map<String,Object> pack;try(InputStream in=z.getInputStream(e)){pack=Json.object(Json.object(Json.parse(new String(ContentLibrary.limited(in,65536),StandardCharsets.UTF_8))).get("pack"));}int format=(int)Json.number(pack,"pack_format",-1);int expected=mc.equals("1.20.1")?(c==1?15:15):mc.equals("1.8.9")&&c==2?1:-1;if(format!=expected)throw new IOException("Pack format does not match the selected Minecraft version");}}
    Object importMod(Path instance,Path stage,Path destination,String mc,String loader)throws Exception{
        if(!loader.equals("fabric")&&!loader.equals("forge"))throw new IOException("Select a matching Fabric or Forge instance before importing a mod");
        Map<String,Object> audit=w.inspectMod(stage);String kind=Json.text(audit,"loader","");if(!kind.equals(loader))throw new IOException("Mod loader does not match this instance");
        String version=Json.text(audit,"minecraft","");boolean verifiedVersion=version.equals(mc);boolean enabled=verifiedVersion&&!Json.flag(audit,"hasDesktopNativePayload",false);
        String filename=destination.getFileName().toString();Path actual=enabled?destination:destination.resolveSibling(filename+".disabled");if(Files.exists(actual,LinkOption.NOFOLLOW_LINKS))throw new IOException("This mod filename is already installed");
        Map<String,Object> records=w.observedMods(instance);String sha=hash(stage,"SHA-512"),key="local-"+sha.substring(0,24);
        if(records.containsKey(key))throw new IOException("This exact mod is already installed");
        Map<String,Object> record=Json.map("versionId","","name",Json.text(audit,"modId",filename),"version",Json.text(audit,"modVersion",""),"filename",filename,"sha512",sha,"enabled",enabled,"dependencies",Collections.emptyList(),"localFile",true,"audit",audit,"ps4Compatibility",enabled?"Experimental":"Unsupported","physicallyVerified",false);
        try(LauncherServicesWorker.ModsTransaction tx=w.new ModsTransaction(instance)){Path target=relative(tx.stage,actual.getFileName().toString());copyOne(stage,target,new Budget());records.put(key,record);validateGraph(records);atomic(tx.stage.resolve(".orbiscraft-installed.json"),Json.encode(records));tx.commit();}
        return Json.map("message",enabled?"Mod imported. Dependency and PS4 runtime testing are still required.":"Mod imported DISABLED: Minecraft version could not be matched or desktop native code was detected.","path",actual.toString(),"originalUnchanged",true,"enabled",enabled,"ps4Verified",false);
    }
    Object importPack(Map<String,Object> q,Path source)throws Exception{
        if(!Files.isRegularFile(source,LinkOption.NOFOLLOW_LINKS)||!candidate(source.toString(),8))throw new IOException("Choose a .mrpack or AliLauncher instance ZIP");archive(source);
        Path imports=root.resolve("imports");w.mkdir(imports);String name="usb-"+UUID.randomUUID()+(source.toString().toLowerCase(Locale.ROOT).endsWith(".mrpack")?".mrpack":".ocinstance.zip");Path copy=imports.resolve(name);
        try{copyOne(source,copy,new Budget());Map<String,Object> request=new LinkedHashMap<>(q);request.put("archivePath",copy.toString());Object result=name.endsWith(".mrpack")?w.pack(request,"pack.import"):w.importInstance(request);if(result instanceof Map&&Json.flag(Json.object(result),"requiresLoaderPreparation",false))Json.object(result).put("message","Files installed into a separate instance; matching Fabric loader preparation is still required before Play");return result;}finally{Files.deleteIfExists(copy);}
    }
    static boolean imageBounds(Path source)throws Exception{
        try(DataInputStream in=new DataInputStream(Files.newInputStream(source,LinkOption.NOFOLLOW_LINKS))){
            int a=in.readUnsignedByte(),b=in.readUnsignedByte();long width=0,height=0;boolean png=a==137&&b=='P';
            if(png){byte[] rest=new byte[6];in.readFully(rest);if(!Arrays.equals(rest,new byte[]{'N','G',13,10,26,10})||in.readInt()!=13||in.readInt()!=0x49484452)throw new IOException("Invalid PNG header");width=in.readInt();height=in.readInt();}
            else{if(a!=255||b!=216)throw new IOException("Image signature is not PNG/JPEG");int inspected=2;while(inspected<1024*1024){if(in.readUnsignedByte()!=255)throw new IOException("Invalid JPEG marker");int marker;do{marker=in.readUnsignedByte();inspected++;}while(marker==255);if(marker==217||marker==218)break;if(marker==1||marker>=208&&marker<=215)continue;int length=in.readUnsignedShort();if(length<2)throw new IOException("Invalid JPEG segment");inspected+=length+1;if((marker>=192&&marker<=195)||(marker>=197&&marker<=199)||(marker>=201&&marker<=203)||(marker>=205&&marker<=207)){if(length<8)throw new IOException("Invalid JPEG frame");in.readUnsignedByte();height=in.readUnsignedShort();width=in.readUnsignedShort();break;}in.skipNBytes(length-2);}}
            if(width<=0||height<=0||width>8192||height>8192||width*height>16L*1024*1024)throw new IOException("Icon dimensions exceed safe thumbnail limits (8192px /16M pixels)");return png;
        }
    }
    Object importIcon(Map<String,Object>q,Path instance,Path source)throws Exception{
        if(!candidate(source.toString(),7)||Files.size(source)>16*1024*1024)throw new IOException("Choose a PNG/JPG icon up to16MiB");boolean png=imageBounds(source);
        String digest=hash(source,"SHA-256"),name="cover-"+digest.substring(0,16)+(png?".png":".jpg");Path to=checked(root,instance.resolve(name));if(!Files.exists(to,LinkOption.NOFOLLOW_LINKS))copyOne(source,to,new Budget());else if(!Files.isRegularFile(to,LinkOption.NOFOLLOW_LINKS)||!digest.equals(hash(to,"SHA-256")))throw new IOException("Existing icon cache differs; original preserved");
        Path info=instance.resolve("appearance.ini");Properties old=Files.exists(info,LinkOption.NOFOLLOW_LINKS)?properties(info):new Properties();String text="schema=1\ncover="+name+"\n";String group=old.getProperty("group","");if(!group.isEmpty())text+="group="+group+"\n";atomic(info,text);return Json.map("message","Custom icon imported and saved for this instance","path",to.toString());
    }
    Object exportContent(Map<String,Object>q)throws Exception{
        int c=category(q);if(c==8)throw new IOException("Select a world, mod or pack to back up");Path instance=w.instance(q),dir=usb(Json.text(q,"usbPath",""),true);
        String id=Json.text(q,"contentId","");Path source;
        if(c==7){Properties art=properties(instance.resolve("appearance.ini"));source=relative(instance,art.getProperty("cover",""));}
        else{source=relative(instance.resolve("game"),id);String first=id.split("/",2)[0];String expected=c==0?"mods":c==1?"saves":c==2?"resourcepacks":c==3?"shaderpacks":"saves";if(!first.equals(expected))throw new IOException("Selected content is outside its category");if(c==1&&!id.contains("/datapacks/"))throw new IOException("Choose a data pack within its world");}
        checked(root,source);if(!Files.exists(source,LinkOption.NOFOLLOW_LINKS))throw new IOException("Content no longer exists");if(c==0&&source.getFileName().toString().startsWith("local-"))throw new IOException("Choose the mod file to export");
        Path target=dir.resolve(cleanName(source.getFileName().toString()));usb(dir.toString(),true);safe(dir,target,false);if(Files.exists(target,LinkOption.NOFOLLOW_LINKS))throw new IOException("USB destination already exists; existing backup preserved");Path stage=dir.resolve(".alilauncher-backup-"+UUID.randomUUID());boolean done=false;Budget b=new Budget();
        try{if(Files.isDirectory(source,LinkOption.NOFOLLOW_LINKS))copyFolder(source,stage,b);else copyOne(source,stage,b);w.control();moveNew(stage,target);done=true;return Json.map("message","Verified USB backup complete; original instance unchanged","path",target.toString(),"files",b.files,"bytes",b.bytes,"originalUnchanged",true);}finally{if(!done&&Files.exists(stage,LinkOption.NOFOLLOW_LINKS)){if(Files.isDirectory(stage,LinkOption.NOFOLLOW_LINKS))removeTree(stage);else Files.delete(stage);}}
    }
    Object handle(Map<String,Object>q,String action)throws Exception{if(action.equals("usb.diagnostics"))return NativeUsb.diagnostics();if(action.equals("usb.list"))return list(q);if(action.equals("usb.import"))return importContent(q);if(action.equals("usb.export"))return exportContent(q);throw new IOException("Unknown USB content action");}
}
