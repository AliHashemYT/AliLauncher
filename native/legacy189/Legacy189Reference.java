package org.ps4java.legacy189;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import org.ps4java.services.Json;

/** PC-only tests. Never supplies credentials or starts proprietary game code. */
public final class Legacy189Reference {
    interface Checked {void run()throws Exception;}
    static final List<String> checks=new ArrayList<>();
    static void rejected(String name,Checked action)throws Exception {try{action.run();throw new AssertionError("Accepted: "+name);}catch(IOException expected){checks.add(name);}}
    static void require(boolean value,String name){if(!value)throw new AssertionError(name);checks.add(name);}
    static String sha(byte[] bytes)throws Exception{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-1").digest(bytes));}
    public static void main(String[] args)throws Exception{
        Path root=Path.of(args[1]);Files.createDirectories(root);
        if(args[0].equals("live")){
            Legacy189Content content=new Legacy189Content(root,(stage,n,total)->{if(n%100==0)System.out.println(stage+" "+n+"/"+total);});
            // Reference-only public-file preparation, deliberately no login or game launch.
            long begin=System.nanoTime();Map<String,Object> result=content.prepareReviewedContent();content.verify();
            result=new LinkedHashMap<>(result);result.put("status","PC_only_official_content_preparation_pass");result.put("elapsedMs",(System.nanoTime()-begin)/1000000);result.put("authenticationPerformed",false);result.put("gameStarted",false);result.put("physicalPs4",false);
            Files.writeString(root.resolve("reference-result.json"),Json.encode(result));System.out.println("Official content and every installed hash verified; game not launched.");return;
        }
        byte[] good="verified public file fixture".getBytes(StandardCharsets.UTF_8);String sha=sha(good);String url="https://libraries.minecraft.net/test/fixture.jar";
        int[] requests={0};Legacy189Content content=new Legacy189Content(root,u->{requests[0]++;return new ByteArrayInputStream(good);},null);
        Map<String,Object> descriptor=Json.map("url",url,"sha1",sha,"size",good.length);Path file=root.resolve("fixture.jar");content.materialize(descriptor,file);
        require(Arrays.equals(good,Files.readAllBytes(file)),"verified_file_commits");int before=requests[0];content.materialize(descriptor,file);require(before==requests[0],"verified_cache_reused");
        byte[] preserved=Files.readAllBytes(file);Legacy189Content bad=new Legacy189Content(root,u->new ByteArrayInputStream("incorrect data".getBytes(StandardCharsets.UTF_8)),null);
        rejected("hash_or_size_failure_keeps_existing_file",()->bad.materialize(Json.map("url",url,"sha1","0".repeat(40),"size",good.length),file));require(Arrays.equals(preserved,Files.readAllBytes(file)),"previous_good_file_preserved");
        rejected("missing_hash",()->content.materialize(Json.map("url",url,"size",good.length),file));
        rejected("missing_size",()->content.materialize(Json.map("url",url,"sha1",sha),file));
        rejected("size_overflow",()->content.materialize(Json.map("url",url,"sha1",sha,"size",Legacy189Content.MAX_FILE+1),file));
        for(String name:List.of("../outside","a/../b","/absolute","C:/outside","a\\b","a//b","a/./b","a/","a\0b","NUL","a. "))rejected("unsafe_path_"+checks.size(),()->Legacy189Content.relative(root,name));
        for(String location:List.of("http://libraries.minecraft.net/test.jar","https://evil.example/test.jar","https://libraries.minecraft.net.evil.example/test.jar","https://user@libraries.minecraft.net/x","https://libraries.minecraft.net:444/x","https://libraries.minecraft.net/x?q=secret"))rejected("unsafe_url_"+checks.size(),()->Legacy189Content.uri(location));
        require(Legacy189Content.applicable(Json.map()),"no_rules_allowed");
        require(!Legacy189Content.applicable(Json.map("rules",List.of(Json.map("action","allow","os",Json.map("name","linux"))))),"orbis_does_not_select_linux_rule");
        require(Legacy189Content.applicable(Json.map("rules",List.of(Json.map("action","allow"),Json.map("action","disallow","os",Json.map("name","osx"))))),"general_allow_excludes_macos_only");
        require(!Legacy189Content.applicable(Json.map("rules",List.of(Json.map("action","allow"),Json.map("action","disallow")))),"last_matching_rule_wins");
        rejected("unknown_rule_action",()->Legacy189Content.applicable(Json.map("rules",List.of(Json.map("action","enable")))));
        rejected("unknown_features_fail_closed",()->Legacy189Content.applicable(Json.map("rules",List.of(Json.map("action","allow","features",Json.map("unknown",true))))));
        require(Legacy189Content.arguments("--username ${auth_player_name} --gameDir ${game_directory}").size()==4,"argument_templates_tokenized_before_substitution");
        rejected("unknown_launch_placeholder",()->Legacy189Content.arguments("--test ${token_dump}"));
        rejected("malformed_launch_placeholder",()->Legacy189Content.arguments("--test prefix${auth_access_token}"));
        rejected("unreviewed_argument_quotes",()->Legacy189Content.arguments("--test \"quoted\""));
        rejected("unauthenticated_download_gate",()->content.prepare(null));
        rejected("unowned_account_download_gate",()->content.prepare(()->false));
        Map<String,Object> virtualIndex=Json.map("virtual",true,"objects",Json.map("sounds/test.ogg",Json.map("hash",sha,"size",good.length),"sounds/alias.ogg",Json.map("hash",sha,"size",good.length)));
        List<Object> inventory=new ArrayList<>();Map<String,Object> summary=content.prepareAssets(virtualIndex,root.resolve("assets"),inventory,"fixture");
        require(Json.number(summary,"assets",0)==2&&Json.number(summary,"uniqueAssets",0)==1,"duplicate_assets_share_verified_object");
        require(Arrays.equals(good,Files.readAllBytes(root.resolve("assets/virtual/fixture/sounds/test.ogg")))&&Arrays.equals(good,Files.readAllBytes(root.resolve("assets/virtual/fixture/sounds/alias.ogg"))),"legacy_virtual_asset_paths_materialized");
        rejected("malicious_virtual_asset_path",()->content.prepareAssets(Json.map("objects",Json.map("../outside",Json.map("hash",sha,"size",good.length))),root.resolve("assets"),new ArrayList<>(),"fixture"));
        rejected("unsupported_instance_resources_mapping",()->content.prepareAssets(Json.map("map_to_resources",true,"objects",Json.map()),root.resolve("assets"),new ArrayList<>(),"fixture"));
        rejected("invalid_asset_hash",()->content.prepareAssets(Json.map("objects",Json.map("safe/path",Json.map("hash","bad","size",good.length))),root.resolve("assets"),new ArrayList<>(),"fixture"));
        require(Legacy189Content.profiles().size()==4,"four_profile_targets_exist_honestly");
        for(Object profile:Legacy189Content.profiles())require(!Json.flag(Json.object(profile),"nativeLaunchEnabled",true),"unverified_target_cannot_claim_native_launch");
        try(var files=Files.walk(root)){require(files.noneMatch(p->p.toString().endsWith(".download")||p.toString().endsWith(".pending")),"failed_transfer_temporary_files_removed");}
        Map<String,Object> result=Json.map("schema",1,"status","PC_only_fixture_pass","checks",checks,"physicalPs4",false,"gameStarted",false,"ownershipBypassed",false,"tokensUsed",false);
        Files.writeString(root.resolve("reference-result.json"),Json.encode(result));System.out.println(Json.encode(result));
    }
}
