package org.ps4java.forge189;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.ps4java.services.Json;

/** PC-only public-content preparation. Not included in the native launcher/game classpath. */
public final class Forge189Reference {
    public static void main(String[] args)throws Exception{
        if(args.length!=3)throw new IllegalArgumentException("content-root reviewed-lock verified-download-cache");
        Path root=Path.of(args[0]),reviewedLock=Path.of(args[1]),cache=Path.of(args[2]);
        Forge189Content.Transport local=url->{String name=Forge189Content.uri(url).getPath();name=name.substring(name.lastIndexOf('/')+1);if(name.endsWith("-installer.jar"))name="installer.jar";return Files.newInputStream(cache.resolve(name));};
        Forge189Content content=new Forge189Content(root,reviewedLock,cache.resolve("adaptation/forge17-adaptation.jar"),(s,c,t)->System.out.println(s+" "+c+"/"+t),local);
        boolean ownershipRejected=false;try{content.prepare(()->false);}catch(IOException expected){ownershipRejected=expected.getMessage().contains("ownership");}if(!ownershipRejected)throw new AssertionError("Missing ownership check");
        Map<String,Object> plan=content.prepareReviewedContent();
        if(Json.flag(plan,"nativeLaunchEnabled",true)||Json.flag(plan,"physicalPS4Verified",true)||Json.flag(plan,"authMaterialIncluded",true)||Json.flag(plan,"optifineIncluded",true))throw new AssertionError("Incorrect native/ownership/OptiFine claim");
        for(String path:List.of("../outside","shared/../outside","shared\\outside","/outside","C:/outside","shared/NUL.jar","shared/name. ","shared//empty")){
            boolean denied=false;try{Forge189Content.relative(root,path);}catch(IOException expected){denied=true;}if(!denied)throw new AssertionError("Path accepted: "+path);
        }
        for(String host:List.of("http://maven.minecraftforge.net/x","https://example.com/x","https://maven.minecraftforge.net@evil.example/x","https://libraries.minecraft.net/x?token=secret")){
            boolean denied=false;try{Forge189Content.uri(host);}catch(IOException expected){denied=true;}if(!denied)throw new AssertionError("URL accepted");
        }
        Path good=root.resolve("shared/1.8.9/forge-"+Forge189Content.FORGE_VERSION+"/installer.jar");String before=Forge189Content.hash(good,"SHA-256");
        Map<String,Object> lock=Json.object(Json.parse(Files.readString(reviewedLock))),descriptor=Json.object(lock.get("installer"));
        Path separate=Files.createTempDirectory("orbiscraft-forge189-integrity-").resolve("rejected.jar");Forge189Content corrupt=new Forge189Content(root,reviewedLock,cache.resolve("adaptation/forge17-adaptation.jar"),null,url->new ByteArrayInputStream(new byte[]{1,2,3}));
        boolean rejected=false;try{corrupt.materialize(separate,descriptor);}catch(IOException expected){rejected=true;}if(!rejected||Files.exists(separate)||!before.equals(Forge189Content.hash(good,"SHA-256")))throw new AssertionError("Failed transaction harmed existing file");
        System.out.println("FORGE189_CONTENT_REFERENCE "+Json.encode(Json.map("ownershipGateRejectedUnverified",true,"pinnedLibrariesPrepared",Json.array(plan.get("inventory")).size(),"pathAndHostValidationPass",true,"corruptDownloadRejectedExistingPreserved",true,"plan",root.resolve(Forge189Content.PLAN_PATH).toAbsolutePath().toString(),"physicalPS4Verified",false,"minecraftStarted",false)));
    }
}
