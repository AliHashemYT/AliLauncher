package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.security.MessageDigest;

/** AliLauncher — created and maintained by AliHashemYT.
 * Synthetic host fixtures exercise actual installer/download code, not Minecraft.
 */
public final class AlphaInstallReference {
    static int checks;
    static void check(boolean value)throws Exception{checks++;if(!value)throw new AssertionError("check "+checks);}
    interface Action {void run()throws Exception;}
    static void reject(Action action)throws Exception{try{action.run();}catch(IOException expected){checks++;return;}throw new AssertionError("Expected rejection");}
    static String sha(byte[] data)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-1").digest(data));}
    public static void main(String[] args)throws Exception {
        Path root=Path.of(args[0]);Files.createDirectories(root.resolve("jobs/fixture"));
        Path save=root.resolve("instances/existing/game/saves/world-marker");Files.createDirectories(save.getParent());Files.writeString(save,"do not replace");
        byte[] bytes="verified bytes from a public-content fixture".getBytes(StandardCharsets.UTF_8);String hash=sha(bytes),url="https://libraries.minecraft.net/alpha-fixture.bin";
        int[] calls={0};long[] last={-1};boolean[] interrupt={false};
        LauncherServicesWorker.Transport transport=(location,offset,etag)->{
            calls[0]++;last[0]=offset;
            InputStream in=interrupt[0]?new InputStream(){int n;public int read()throws IOException{if(n==9)throw new IOException("simulated disconnect");return n<bytes.length?bytes[n++]&255:-1;}}:new ByteArrayInputStream(bytes,(int)offset,bytes.length-(int)offset);
            Map<String,List<String>> headers=offset>0?Map.of("Content-Range",List.of("bytes "+offset+"-"+(bytes.length-1)+"/"+bytes.length)):Map.of();
            return new LauncherServicesWorker.Reply(offset>0?206:200,headers,in);
        };
        LauncherServicesWorker worker=new LauncherServicesWorker(root,root.resolve("jobs/fixture"),transport);
        interrupt[0]=true;reject(()->worker.download(url,hash,"SHA-1",bytes.length));interrupt[0]=false;
        Path fetched=worker.download(url,hash,"SHA-1",bytes.length);check(last[0]==9);check(Arrays.equals(Files.readAllBytes(fetched),bytes));
        // Corrupt completed cache objects are repaired, not permanent retry poison.
        Files.writeString(fetched,"broken cache");int before=calls[0];worker.download(url,hash,"SHA-1",bytes.length);check(calls[0]==before+1);check(Arrays.equals(Files.readAllBytes(fetched),bytes));
        // Stop after the final network byte, before rename: retry needs no HTTP.
        Files.delete(fetched);Path part=fetched.resolveSibling(fetched.getFileName()+".part");Files.write(part,bytes);
        Files.writeString(part.resolveSibling(part.getFileName()+".json"),Json.encode(Json.map("url",url,"etag","fixture")));
        before=calls[0];worker.download(url,hash,"SHA-1",bytes.length);check(calls[0]==before);check(!Files.exists(part));
        Files.delete(fetched);Files.write(part,new byte[bytes.length]);Files.writeString(part.resolveSibling(part.getFileName()+".json"),Json.encode(Json.map("url",url)));
        before=calls[0];worker.download(url,hash,"SHA-1",bytes.length);check(calls[0]==before+1);check(last[0]==0);
        Path assets=root.resolve("shared/assets"),index=assets.resolve("indexes/5.json"),object=assets.resolve("objects/"+hash.substring(0,2)+"/"+hash);
        Files.createDirectories(index.getParent());Files.createDirectories(object.getParent());Files.write(object,bytes);
        Files.writeString(index,Json.encode(Json.map("objects",Json.map("synthetic/file",Json.map("hash",hash,"size",bytes.length)))));
        OfficialGameInstall.verifyAssets(assets,index);checks++;
        Files.delete(object);reject(()->OfficialGameInstall.verifyAssets(assets,index));
        Files.write(object,new byte[bytes.length]);reject(()->OfficialGameInstall.verifyAssets(assets,index));
        Files.write(object,bytes);OfficialGameInstall.verifyAssets(assets,index);checks++;
        check(Files.readString(save).equals("do not replace"));
        reject(()->OfficialGameInstall.ensure(root.toString(),new org.ps4java.auth.AccountSession.Ui(){public void display(String c,String u,String m){}public boolean pollCancel(){return false;}}));
        System.out.println("ALPHA_INSTALL_PC_PASS checks="+checks+" assetRepairDetection=true resume=true corruptCacheRecovery=true completePartialRecovery=true savesPreserved=true ownershipGate=true physicalPs4=false");
    }
}
