package org.ps4java.services;

import java.io.*;
import java.nio.file.*;
import java.util.*;

/** AliLauncher, created and maintained by AliHashemYT.
 * 2.71: every Minecraft version ever, with one plain sentence about each one on the PS4, and the jobs behind the
 * buttons "Check" and "Make game". The list comes from Mojang; without internet the saved copy or the one in the
 * package is shown, whichever is newer. */
final class VersionCatalog {
    static final String CACHE="catalog/mojang-manifest-v2.json",PACKED="launcher/catalog/mojang-manifest-v2.json";
    private static final String[]MONTHS={"Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"};
    /** Release times of the versions where the way Minecraft starts changed. Snapshot names cannot be sorted; times can. */
    static final String ERA16="2013-06-13",ERA113="2018-07-18",AFTER1204="2023-12-07T12:56:21",AFTER262="2026-06-16T12:03:34";
    final LauncherServicesWorker w;final Path root;
    VersionCatalog(LauncherServicesWorker w){this.w=w;root=w.rootDirectory();}

    private static Map<String,Object>checked(Object raw)throws IOException{
        Map<String,Object>m=Json.object(raw);List<Object>all=Json.array(m.get("versions"));if(all.isEmpty())throw new IOException("Version list damaged");
        for(Object v:all)if(Json.text(Json.object(v),"id","").isEmpty()||Json.text(Json.object(v),"sha1","").isEmpty()&&Json.text(Json.object(v),"url","").isEmpty())throw new IOException("Version list damaged");
        return m;
    }
    static String newest(Map<String,Object>manifest)throws IOException{String best="";for(Object v:Json.array(manifest.get("versions"))){String t=Json.text(Json.object(v),"releaseTime","");if(t.compareTo(best)>0)best=t;}return best;}
    private static Map<String,Object>read(Path p){try{return checked(Json.parse(LauncherServicesWorker.readText(p,8*1024*1024)));}catch(Exception missing){return null;}}
    /** The newest copy on this PS4, or null. */
    static Map<String,Object>saved(Path root)throws IOException{
        Map<String,Object>mine=read(root.resolve(CACHE)),packed=read(Places.APP.resolve(PACKED));
        return mine==null||packed!=null&&newest(packed).compareTo(newest(mine))>0?packed:mine;
    }
    /** From Mojang. A broken answer never replaces the saved list. */
    private Map<String,Object>online()throws Exception{
        Map<String,Object>m;try{m=checked(w.get(LauncherServicesWorker.MANIFEST));}catch(LauncherServicesWorker.NetworkProblem|LauncherServicesWorker.Stopped e){throw e;}catch(IOException|RuntimeException damaged){w.control();throw new IOException("Mojang's version list could not be read. Try again later.");}
        LauncherServicesWorker.atomic(root.resolve(CACHE),Json.encode(m));return m;
    }
    static Map<String,Object>entry(Map<String,Object>manifest,String id)throws IOException{
        if(manifest!=null)for(Object v:Json.array(manifest.get("versions")))if(Json.text(Json.object(v),"id","").equals(id))return Json.object(v);return null;
    }
    /** The manifest row of a version: online first, so a replaced version file is noticed; offline from the saved list. */
    Map<String,Object>find(String id)throws Exception{
        w.mkdir(root.resolve("catalog"));Map<String,Object>row;Exception offline=null;
        try{row=entry(online(),id);}catch(LauncherServicesWorker.Stopped stop){throw stop;}catch(Exception e){offline=e;row=entry(saved(root),id);}
        if(row==null){if(offline!=null)throw offline;throw new IOException("Official version not found");}return row;
    }
    static boolean newerThanBaseline(Path root,String version){
        try{Map<String,Object>row=entry(saved(root),version);Game25Admission.Contract c=Game25Admission.contract();return row!=null&&Json.text(row,"releaseTime","").compareTo(c==null?Game25Admission.BASELINE_TIME:c.baselineTime)>0;}catch(IOException damaged){return false;}
    }

    static final class Label{final String status,text;Label(String status,String text){this.status=status;this.text=text;}}
    /** Everything that does not change while one list is made. */
    final class Facts{
        final Game25Admission.Contract contract=Game25Admission.contract();final String baseline=contract==null?Game25Admission.BASELINE_TIME:contract.baselineTime;
        final Set<String>listed=new HashSet<>(Places.listed25());final Map<String,Places.Generic>generic=Places.generic17();
        Label label(String id,String type,String time,String sha1){
            if(id.equals("1.20.1")||id.equals("1.8.9")||id.equals("26.3")||listed.contains(id))return new Label("ready","Works on this PS4.");
            Places.Generic g=generic.get(id);
            if(g!=null)return g.stable?new Label("ready","Works on this PS4."):new Label("try","You can try it. It may have problems on the PS4.");
            if(time.compareTo(baseline)>0){
                if(contract==null)return new Label("no","New. It needs an AliLauncher update.");
                if(!Places.valid25(id))return new Label("no","Its version file is not one this launcher knows.");
                Game25Admission.Verdict v=Game25Admission.read(contract,id,sha1);
                if(v!=null)return v.same?new Label("try","New. Same parts as "+contract.baselineId+". Not tested on PS4 yet."):new Label("no",v.reason.isEmpty()?"New. It needs an AliLauncher update.":v.reason);
                if(Game25Admission.passedA(contract,root,id,sha1))return new Label("try","New. It looks like "+contract.baselineId+". Not tested on PS4 yet.");
                return new Label("check","New. Press Check to see if it can start here.");
            }
            return new Label("no",reason(id,type,time));
        }
    }
    /** Why an older version is not playable. "Not built yet", never "impossible". */
    static String reason(String id,String type,String time){
        if(type.equals("old_alpha")||type.equals("old_beta")||time.compareTo(ERA16)<0)return "Very old. It starts in another way that is not built for PS4.";
        if(time.compareTo(ERA113)<0)return type.equals("snapshot")?"A test version from long ago. Not built for PS4. 1.8.9 works.":"It needs the old graphics library. Only 1.8.9 is built for PS4.";
        if(time.compareTo(AFTER1204)<=0)return type.equals("snapshot")?"A test version. Not built for PS4. Pick the finished version.":"Not built for PS4 yet. 1.20.1 works.";
        if(time.compareTo(AFTER262)<0||type.equals("release"))return "It needs a window system that is not built for PS4. "+Game25Admission.BASELINE_ID+" works.";
        return "An old test version of something newer. Use the finished version.";
    }
    static String word(String type){switch(type){case "release":return "Release";case "snapshot":return "Snapshot";case "old_beta":return "Beta";case "old_alpha":return "Alpha";default:return "Other";}}
    static String day(String time){
        try{int m=Integer.parseInt(time.substring(5,7));return Integer.parseInt(time.substring(8,10))+" "+MONTHS[m-1]+" "+Integer.parseInt(time.substring(0,4));}catch(RuntimeException odd){return "";}
    }

    Object list(Map<String,Object>q)throws Exception{
        w.mkdir(root.resolve("catalog"));Map<String,Object>manifest;boolean stale=false,cacheOnly=Json.flag(q,"cacheOnly",false);
        if(cacheOnly&&(manifest=saved(root))!=null)stale=true;
        else try{manifest=online();}
        catch(LauncherServicesWorker.Stopped stop){throw stop;}
        catch(Exception offline){manifest=saved(root);if(manifest==null||Json.flag(q,"requireRefresh",false))throw offline;stale=true;}
        String query=Json.text(q,"query","").toLowerCase(Locale.ROOT).strip(),filter=Json.text(q,"type","all"),sort=Json.text(q,"sort","newest");if(filter.isEmpty())filter="all";
        if(!sort.equals("newest")&&!sort.equals("oldest")&&!sort.equals("name"))throw new IOException("Unknown catalog sort");
        List<Object>all=Json.array(manifest.get("versions")),found=new ArrayList<>();Facts facts=new Facts();
        for(Object value:all){
            Map<String,Object>v=Json.object(value);String id=Json.text(v,"id",""),type=Json.text(v,"type",""),time=Json.text(v,"releaseTime",""),sha1=Json.text(v,"sha1","");if(!id.toLowerCase(Locale.ROOT).contains(query))continue;
            if(filter.equals("old")?!type.startsWith("old_"):!filter.equals("all")&&!filter.equals("works")&&!type.equals(filter))continue;
            Label label=facts.label(id,type,time,sha1);boolean playable=label.status.equals("ready")||label.status.equals("try");if(filter.equals("works")&&!playable)continue;
            found.add(Json.map("id",id,"title",id,"type",type,"version",word(type),"description",label.text,"filename",day(time),"releaseTime",time,"metadataUrl",Json.text(v,"url",""),"sha1",sha1,"ps4Compatibility",label.status,"canLaunch",playable,"loaders",id.equals("1.20.1")?Arrays.asList("vanilla","fabric-experimental"):Collections.emptyList()));
        }
        if(sort.equals("oldest"))Collections.reverse(found);else if(sort.equals("name"))found.sort((a,b)->{try{return Json.text(Json.object(a),"id","").compareToIgnoreCase(Json.text(Json.object(b),"id",""));}catch(IOException e){throw new IllegalArgumentException(e);}});
        long offset=Math.max(0,Math.min(100000,Json.number(q,"offset",0))),limit=Math.max(1,Math.min(2048,Json.number(q,"limit",2048)));int start=(int)Math.min(offset,found.size()),end=(int)Math.min(offset+limit,found.size());
        return Json.map("source",LauncherServicesWorker.MANIFEST,"stale",stale,"message",all.size()+" versions. "+(!stale?"Updated today.":cacheOnly?"This is the saved list.":"No internet. Showing the saved list."),
            "catalogTotal",all.size(),"total",found.size(),"offset",start,"versions",new ArrayList<>(found.subList(start,end)),"latest",manifest.get("latest"),"runtimeSupport","Each row says what this PS4 can do with it.");
    }

    private static String asked(Map<String,Object>q)throws IOException{String id=Json.text(q,"version","");if(id.isEmpty()||id.length()>64)throw new IOException("Official version not found");return id;}
    /** "Check": may this version start here? The answer is a sentence, not an error. Only a missing connection is one. */
    Object check(Map<String,Object>q)throws Exception{
        String id=asked(q);w.progress("game-check",0,1,"");
        Facts facts=new Facts();Map<String,Object>row=entry(saved(root),id);
        boolean known=facts.listed.contains(id)||facts.generic.containsKey(id)||Places.reviewed(id);
        if(!known){
            row=find(id);facts=new Facts();
            if(facts.contract!=null&&Places.valid25(id)&&Json.text(row,"releaseTime","").compareTo(facts.baseline)>0){
                String sha1=Json.text(row,"sha1","");
                if(Game25Admission.read(facts.contract,id,sha1)==null)try{
                    Map<String,Object>metadata=metadata(row,id);Official25Install.judgeA(facts.contract,root,id,sha1,metadata);
                    // Its game file is already here, from an earlier AliLauncher: the whole answer is possible now.
                    Path client=Places.version25(id).resolve("client.jar");Map<String,Object>file=Json.object(Json.object(metadata.get("downloads")).get("client"));
                    if(OfficialGameInstall.valid(client,Json.text(file,"sha1",""),Json.number(file,"size",-1)))Official25Install.judgeB(w,facts.contract,id,sha1,client);
                }catch(Official25Install.Refused no){}
            }
        }
        if(row==null)row=Json.map("type","release","releaseTime","","sha1","");
        Label label=facts.label(id,Json.text(row,"type",""),Json.text(row,"releaseTime",""),Json.text(row,"sha1",""));boolean playable=label.status.equals("ready")||label.status.equals("try");
        return Json.map("version",id,"status",label.status,"canLaunch",playable,"message",(playable?"Yes. ":"No. ")+label.text);
    }
    /** The version's own file, checked against the manifest. */
    Map<String,Object>metadata(Map<String,Object>row,String id)throws Exception{
        Map<String,Object>m=Json.object(Json.parse(LauncherServicesWorker.readText(w.download(Json.text(row,"url",""),Json.text(row,"sha1",""),"SHA-1",-1),8*1024*1024)));
        if(!id.equals(Json.text(m,"id","")))throw new IOException("Version metadata identity mismatch");return m;
    }
    /** "Make game" and "Fix": every file of one version. Reviewed versions are downloaded at sign-in. */
    Object install(Map<String,Object>q)throws Exception{
        String id=asked(q);
        if(Places.generic17().containsKey(id)){owner();Generic17Install.install(w,id);}
        else if(!id.equals("1.20.1")&&!id.equals("1.8.9")&&!id.equals("26.3")){
            if(!Places.listed25().contains(id)){
                Facts facts=new Facts();Map<String,Object>row=entry(saved(root),id);
                if(row==null)row=find(id);
                if(facts.contract==null||Json.text(row,"releaseTime","").compareTo(facts.baseline)<=0)throw new Official25Install.Refused(facts.label(id,Json.text(row,"type",""),Json.text(row,"releaseTime",""),Json.text(row,"sha1","")).text);
                owner();Official25Install.installOne(w,id);
            }else if(!Official25Install.installed(id,true)){owner();Official25Install.installOne(w,id);}
        }
        return Json.map("version",id,"installed",true,"message","Ready");
    }
    private static void owner()throws IOException{if(!owned.getAsBoolean())throw new IOException("Sign in with an account that owns Minecraft first.");}
    /** Replaced only by the PC tests. */
    static java.util.function.BooleanSupplier owned=org.ps4java.auth.LauncherAccount::ready;
}
