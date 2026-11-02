package org.ps4java.legacy;

import java.io.*;
import java.lang.reflect.InvocationTargetException;
import java.net.*;
import java.nio.channels.FileChannel;
import java.nio.file.*;
import java.security.*;
import java.util.*;
import java.util.jar.*;
import java.util.zip.*;
import javax.net.ssl.HttpsURLConnection;

/** Private, local derivation from two pinned originals. Neither original is modified or distributed. */
public final class LegacyOptiFine {
    public static final String FILE="OptiFine_1.8.9_HD_U_M5.jar";
    public static final String SHA256="2739760a70fca6ae5c7dc817bcc6283f18f55e38fa23778da7f387a6b724b2c4";
    public static final String CLIENT_SHA1="3870888a6c3d349d3771a3e9d16c9bf5e076b908";
    private LegacyOptiFine(){}
    static void safe(Path p)throws IOException {Path t=p.toAbsolutePath().normalize().getRoot();for(Path n:p.toAbsolutePath().normalize()){t=t.resolve(n);if(Files.isSymbolicLink(t))throw new IOException("OptiFine symlink refused");}}
    static String hash(Path p,String algorithm)throws Exception {MessageDigest d=MessageDigest.getInstance(algorithm);try(InputStream in=Files.newInputStream(p)){byte[] b=new byte[65536];for(int n;(n=in.read(b))>=0;)if(n>0)d.update(b,0,n);}return HexFormat.of().formatHex(d.digest());}
    static void verify(Path p,long size,String digest,String algorithm)throws Exception {safe(p);if(!Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)||size>=0&&Files.size(p)!=size||!hash(p,algorithm).equals(digest))throw new IOException("OptiFine input integrity mismatch: "+p.getFileName());}
    static boolean signature(String n){String u=n.toUpperCase(Locale.ROOT);return u.equals("META-INF/MANIFEST.MF")||u.startsWith("META-INF/")&&(u.endsWith(".SF")||u.endsWith(".RSA")||u.endsWith(".DSA")||u.endsWith(".EC")||u.startsWith("META-INF/SIG-"));}
    static void name(String n)throws IOException {if(n.isEmpty()||n.startsWith("/")||n.indexOf('\\')>=0||n.indexOf(':')>=0||n.indexOf('\0')>=0)throw new IOException("Unsafe OptiFine archive name");for(String part:n.split("/"))if(part.equals("..")||part.equals("."))throw new IOException("Unsafe OptiFine archive path");}
    private static HttpsURLConnection connect(String location,String cookie)throws IOException {
        URI u=URI.create(location);if(!u.getScheme().equals("https")||!Set.of("optifine.net","libraries.minecraft.net").contains(u.getHost())||u.getUserInfo()!=null||u.getFragment()!=null||u.getPort()!=-1)throw new IOException("Unapproved OptiFine download endpoint");
        HttpsURLConnection c=(HttpsURLConnection)u.toURL().openConnection();c.setConnectTimeout(15000);c.setReadTimeout(20000);c.setInstanceFollowRedirects(false);c.setRequestProperty("User-Agent","OrbisCraft/2.19 (private native PS4 development)");c.setRequestProperty("Accept-Encoding","identity");if(cookie!=null&&!cookie.isEmpty())c.setRequestProperty("Cookie",cookie);
        int status=c.getResponseCode();if(status!=200){c.disconnect();throw new IOException("OptiFine dependency host "+u.getHost()+" HTTP "+status+"; original user JAR may be imported instead");}return c;
    }
    private static void download(String url,String cookie,Path destination,long size,String sha)throws Exception {
        Path temp=Files.createTempFile(destination.getParent(),"official-",".download");try{HttpsURLConnection c=connect(url,cookie);try(InputStream in=c.getInputStream();OutputStream out=Files.newOutputStream(temp)){byte[] b=new byte[65536];long total=0;for(int n;(n=in.read(b))>=0;){if(n==0)continue;if((total+=n)>size)throw new IOException("OptiFine download exceeds pin");out.write(b,0,n);}}finally{c.disconnect();}verify(temp,size,sha,"SHA-256");try(FileChannel f=FileChannel.open(temp,StandardOpenOption.WRITE)){f.force(true);}Files.move(temp,destination,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);}finally{Files.deleteIfExists(temp);}
    }
    public static Path vecmath(Path content)throws Exception {
        Path p=content.resolve("shared/libraries/java3d/vecmath/1.5.2/vecmath-1.5.2.jar");safe(p);Files.createDirectories(p.getParent());String sha="09adf7955baa6bddf57a4bdbf9a91cf690261314969b59a18085ece1e05eccf9";
        if(!Files.exists(p,LinkOption.NOFOLLOW_LINKS))download("https://libraries.minecraft.net/java3d/vecmath/1.5.2/vecmath-1.5.2.jar",null,p,318956,sha);verify(p,318956,sha,"SHA-256");return p;
    }
    private static void officialOriginal(Path p)throws Exception {
        if(Files.exists(p,LinkOption.NOFOLLOW_LINKS))return;
        // Normal official mirror workflow; no embedded borrowed URL key, bypass or third-party mirror.
        HttpsURLConnection page=connect("https://optifine.net/adloadx?f="+FILE,null);String html,cookie="";
        try{List<String> cookies=page.getHeaderFields().entrySet().stream().filter(e->e.getKey()!=null&&e.getKey().equalsIgnoreCase("Set-Cookie")).flatMap(e->e.getValue().stream()).toList();for(String c:cookies){String value=c.split(";",2)[0];if(value.indexOf('\r')>=0||value.indexOf('\n')>=0||cookie.length()+value.length()>4096)throw new IOException("Invalid official download cookie");cookie+=value+"; ";}try(InputStream in=page.getInputStream()){byte[] b=in.readNBytes(524289);if(b.length>524288)throw new IOException("Official OptiFine page too large");html=new String(b,java.nio.charset.StandardCharsets.UTF_8);}}finally{page.disconnect();}
        var match=java.util.regex.Pattern.compile("href=[\"'](downloadx\\?f=OptiFine_1\\.8\\.9_HD_U_M5\\.jar(?:&amp;|&)x=[A-Za-z0-9]+)[\"']").matcher(html);if(!match.find())throw new IOException("Official OptiFine link unavailable; import unchanged "+FILE);
        download("https://optifine.net/"+match.group(1).replace("&amp;","&"),cookie,p,2585014,SHA256);
    }
    public static Path prepare(Path content)throws Exception {
        Path client=content.resolve("shared/1.8.9/client.jar"),directory=content.resolve("optional/optifine189"),original=directory.resolve(FILE);
        verify(client,-1,CLIENT_SHA1,"SHA-1");safe(directory);Files.createDirectories(directory);officialOriginal(original);verify(original,2585014,SHA256,"SHA-256");vecmath(content);
        Path result=directory.resolve("minecraft-1.8.9-optifine-M5-local.jar"),receipt=directory.resolve("local-derived.sha256");
        safe(result);safe(receipt);
        if(Files.isRegularFile(result,LinkOption.NOFOLLOW_LINKS)&&Files.isRegularFile(receipt,LinkOption.NOFOLLOW_LINKS)&&Files.size(receipt)<1024){String expected=Files.readString(receipt).trim();if(expected.matches("[0-9a-f]{64}")&&hash(result,"SHA-256").equals(expected)){System.out.println("LEGACY189_OPTIFINE verified_originals_and_local_derivation M5=true");return result;}}
        Path overlay=Files.createTempFile(directory,"patch-",".pending"),merged=Files.createTempFile(directory,"merge-",".pending"),marker=Files.createTempFile(directory,"receipt-",".pending");
        try {
            // Invoke the genuine upstream patcher, including its per-entry MD5 validation.
            try(URLClassLoader patcher=new URLClassLoader(new URL[]{original.toUri().toURL()},ClassLoader.getPlatformClassLoader())) {
                try{Class.forName("optifine.Patcher",true,patcher).getMethod("process",File.class,File.class,File.class).invoke(null,client.toFile(),original.toFile(),overlay.toFile());}
                catch(InvocationTargetException e){throw new IOException("Genuine OptiFine patcher failed",e.getCause());}
            }
            // Signed original entries are read and verified BEFORE creating a distinct, unsigned
            // transformed artifact. Never attribute Mojang's certificates to modified classes.
            try(JarFile base=new JarFile(client.toFile(),true);JarFile changes=new JarFile(overlay.toFile(),true);JarOutputStream out=new JarOutputStream(Files.newOutputStream(merged))) {
                SortedSet<String> names=new TreeSet<>();for(JarFile jar:List.of(base,changes)){Set<String> seen=new HashSet<>();for(var en=jar.entries();en.hasMoreElements();){JarEntry e=en.nextElement();name(e.getName());if(!seen.add(e.getName()))throw new IOException("Duplicate OptiFine archive entry");if(!e.isDirectory()&&!signature(e.getName()))names.add(e.getName());}}
                long total=0;for(String n:names){JarEntry fromBase=base.getJarEntry(n);byte[] originalBytes=null;if(fromBase!=null){try(InputStream in=base.getInputStream(fromBase)){originalBytes=in.readNBytes(16*1024*1024+1);}if(originalBytes.length>16*1024*1024)throw new IOException("Oversized original entry");}
                    JarEntry changed=changes.getJarEntry(n);byte[] b=originalBytes;if(changed!=null)try(InputStream in=changes.getInputStream(changed)){b=in.readNBytes(16*1024*1024+1);}if(b==null||b.length>16*1024*1024||(total+=b.length)>128L*1024*1024)throw new IOException("OptiFine derivation size limit");
                    JarEntry e=new JarEntry(n);e.setTime(0);out.putNextEntry(e);out.write(b);out.closeEntry();
                }
            }
            try(FileChannel c=FileChannel.open(merged,StandardOpenOption.WRITE)){c.force(true);}String digest=hash(merged,"SHA-256");Files.writeString(marker,digest+"\n");try(FileChannel c=FileChannel.open(marker,StandardOpenOption.WRITE)){c.force(true);}
            Files.move(merged,result,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);Files.move(marker,receipt,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            System.out.println("LEGACY189_OPTIFINE genuine_M5_patches_applied originals_untouched derived_classes_unsigned_no_forged_signers");return result;
        }finally {Files.deleteIfExists(overlay);Files.deleteIfExists(merged);Files.deleteIfExists(marker);}
    }
    /** Host validation only; no credentials, no Minecraft launch. */
    public static void main(String[] args)throws Exception {if(args.length!=1)throw new IllegalArgumentException("content-root");System.out.println(prepare(Path.of(args[0])));}
}
