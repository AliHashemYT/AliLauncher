package org.ps4java.legacy;
import java.io.*;
import java.net.*;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.regex.*;
import javax.net.ssl.HttpsURLConnection;
/** Personal installation of the genuine author-linked release. No mod or OptiFine binaries in the PKG. */
public final class LegacyJoypad {
 public static final String FILE="JoypadMod-1.8.9-11.15.1.1722.jar",SHA="068b372c337e7bf1a62ec18a308e76b04afe7b19bbbe3c2793e6fa4453d003df";
 private static final String PAGE="https://www.mediafire.com/file/nur6xp6l410gug1/"+FILE+"/file";
 private LegacyJoypad(){}
 private static HttpsURLConnection open(String url)throws IOException{
  URI u=URI.create(url);String host=u.getHost();if(!"https".equals(u.getScheme())||host==null||!(host.equals("www.mediafire.com")||host.matches("download[0-9]+\\.mediafire\\.com"))||u.getUserInfo()!=null||u.getPort()!=-1||u.getFragment()!=null)throw new IOException("Unapproved Joypad author download endpoint");
  HttpsURLConnection c=(HttpsURLConnection)u.toURL().openConnection();c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(20000);c.setRequestProperty("User-Agent","OrbisCraft/2.26 (native PS4 personal controller-mod installation)");c.setRequestProperty("Accept-Encoding","identity");c.setRequestProperty("Referer",PAGE);int status=c.getResponseCode();if(status!=200){c.disconnect();throw new IOException("Joypad download host "+host+" HTTP "+status+"; original pinned JAR can be imported into optional/joypad189");}return c;
 }
 private static Path original(Path content)throws Exception{
  Path folder=content.resolve("optional/joypad189"),jar=folder.resolve(FILE);LegacyOptiFine.safe(folder);Files.createDirectories(folder);
  if(!Files.exists(jar,LinkOption.NOFOLLOW_LINKS)){
   String html;HttpsURLConnection page=open(PAGE);try(InputStream in=page.getInputStream()){byte[] b=in.readNBytes(1048577);if(b.length>1048576)throw new IOException("Joypad release page exceeds bound");html=new String(b,StandardCharsets.UTF_8);}finally{page.disconnect();}
   Matcher m=Pattern.compile("https://download[0-9]+\\.mediafire\\.com/[^\\\"\\s<>]+\\.jar").matcher(html);if(!m.find())throw new IOException("Author's Joypad download link unavailable; import the unchanged original JAR");
   Path temp=Files.createTempFile(folder,"joypad-",".download");try{HttpsURLConnection c=open(m.group().replace("&amp;","&"));try(InputStream in=c.getInputStream();OutputStream out=Files.newOutputStream(temp)){byte[] b=new byte[32768];long total=0;for(int n;(n=in.read(b))>=0;){if(n==0)continue;if((total+=n)>157768)throw new IOException("Joypad download exceeds pinned size");out.write(b,0,n);}}finally{c.disconnect();}LegacyOptiFine.verify(temp,157768,SHA,"SHA-256");try(FileChannel f=FileChannel.open(temp,StandardOpenOption.WRITE)){f.force(true);}Files.move(temp,jar,StandardCopyOption.ATOMIC_MOVE);}finally{Files.deleteIfExists(temp);}
  }
  LegacyOptiFine.verify(jar,157768,SHA,"SHA-256");return jar;
 }
 private static void install(Path from,Path to,long bytes,String sha)throws Exception{
  LegacyOptiFine.safe(to);if(Files.exists(to,LinkOption.NOFOLLOW_LINKS)){LegacyOptiFine.verify(to,bytes,sha,"SHA-256");return;}
  Path temp=Files.createTempFile(to.getParent(),"controller-",".pending");try{Files.copy(from,temp,StandardCopyOption.REPLACE_EXISTING);LegacyOptiFine.verify(temp,bytes,sha,"SHA-256");try(FileChannel f=FileChannel.open(temp,StandardOpenOption.WRITE)){f.force(true);}Files.move(temp,to,StandardCopyOption.ATOMIC_MOVE);}finally{Files.deleteIfExists(temp);}
 }
 public static void prepare(Path content,Path game,String username)throws Exception{
  if(!username.matches("[A-Za-z0-9_]{1,16}"))throw new IOException("Invalid Minecraft profile name for controller settings");
  LegacyOptiFine.prepare(content);Path mod=original(content);install(mod,game.resolve("mods/"+FILE),157768,SHA);
  install(content.resolve("optional/optifine189/"+LegacyOptiFine.FILE),game.resolve("mods/"+LegacyOptiFine.FILE),2585014,LegacyOptiFine.SHA256);
  Path config=game.resolve("config/JoypadSplitscreenMod.cfg");LegacyOptiFine.safe(config);
  if(!Files.exists(config,LinkOption.NOFOLLOW_LINKS))Files.writeString(config,"-Global- {\n I:LoggingLevel=1\n S:SharedProfile=false\n S:GrabMouse=true\n}\nJoypad-"+username+" {\n I:JoyNo=0\n S:JoyName=Orbis DualShock 4\n S:ConfigVersion=0.21\n}\n",StandardCharsets.UTF_8,StandardOpenOption.CREATE_NEW);
  System.out.println("LEGACY189_JOYPAD genuine_release_sha256_verified=true modId=JoypadSplitscreenMod modVersion=1.8.9-0.21 optifine=M5 native_controller_verification_pending=true");
 }
}
