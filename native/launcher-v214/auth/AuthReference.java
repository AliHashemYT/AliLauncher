package org.ps4java.auth;
import org.ps4java.services.Json;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.net.ssl.*;

/** Offline HTTP fixtures only. No credentials or network requests leave this process. */
public final class AuthReference {
    static final String CLIENT="12345678-1234-1234-1234-123456789abc";
    static final String MS="PRIVATE_MICROSOFT_TOKEN",XT="PRIVATE_XBOX_TOKEN",ST="PRIVATE_XSTS_TOKEN",MC="PRIVATE_MINECRAFT_TOKEN",DC="PRIVATE_DEVICE_CODE",RT="PRIVATE_REFRESH_TOKEN";
    static int assertions;
    static void check(boolean v,String msg){assertions++;if(!v)throw new AssertionError(msg);}
    static final class Time implements AccountSession.Clock {
        long n;public long nanos(){return n;}public long millis(){return 1790000000000L+n/1000000;}public void sleep(long ms){n+=ms*1000000;}
    }
    static final class View implements AccountSession.Ui {
        boolean cancel;int shown;String code,uri,message;
        public void display(String c,String u,String m){shown++;code=c;uri=u;message=m;check(!m.contains(DC),"Device secret shown");}
        public boolean pollCancel(){return cancel;}
    }
    static final class Step {
        final String endpoint;final int code;final Object body;final long delay;
        Step(String endpoint,int code,Object body,long delay){this.endpoint=endpoint;this.code=code;this.body=body;this.delay=delay;}
    }
    static final class Wire implements AccountSession.Transport {
        final Deque<Step>steps=new ArrayDeque<>();final Time time;final List<Long>pollTimes=new ArrayList<>();int calls;boolean broken;
        Wire(Time t){time=t;}
        Wire then(String e,int status,Object body){steps.add(new Step(e,status,body,0));return this;}
        public AccountSession.Response call(String method,String endpoint,Map<String,String>headers,byte[]body)throws Exception{
            calls++;AccountSession.allowed(endpoint);if(broken)throw new IOException("untrusted "+MC);
            Step step=steps.remove();check(step.endpoint.equals(endpoint),"Endpoint order");
            if(endpoint.equals(AccountSession.TOKEN)){String form=new String(body,StandardCharsets.UTF_8);if(form.contains("grant_type=refresh_token")){check(form.contains("refresh_token="+RT)&&!form.contains("device_code="),"Refresh grant incorrect");}else{pollTimes.add(time.nanos()/1000000);check(form.contains("device_code="+DC),"Token polling lacks device secret");}}
            if(endpoint.equals(AccountSession.OWNERSHIP)||endpoint.equals(AccountSession.PROFILE))check(headers.get("Authorization").equals("Bearer "+MC),"Unauthenticated ownership/profile");
            if(endpoint.equals(AccountSession.XBOX)||endpoint.equals(AccountSession.XSTS))check(headers.get("x-xbl-contract-version").equals("1"),"Xbox contract");
            time.n+=step.delay*1000000;
            return new AccountSession.Response(step.code,Json.encode(step.body).getBytes(StandardCharsets.UTF_8));
        }
    }
    static Map<String,Object>device(){return Json.map("device_code",DC,"user_code","ABCD-EFGH","verification_uri","https://microsoft.com/devicelogin","message","do not show "+DC,"expires_in",900,"interval",2);}
    static Map<String,Object>token(){return Json.map("access_token",MS,"refresh_token",RT,"token_type","Bearer","expires_in",3600);}
    static Map<String,Object>xbox(String token,String hash){return Json.map("Token",token,"NotAfter","2027-01-01T00:00:00Z","DisplayClaims",Json.map("xui",Arrays.asList(Json.map("uhs",hash))));}
    static Wire chain(Time t){return new Wire(t).then(AccountSession.DEVICE,200,device()).then(AccountSession.TOKEN,200,token()).then(AccountSession.XBOX,200,xbox(XT,"12345")).then(AccountSession.XSTS,200,xbox(ST,"12345")).then(AccountSession.MINECRAFT,200,Json.map("access_token",MC,"expires_in",3600)).then(AccountSession.OWNERSHIP,200,Json.map("items",Arrays.asList(Json.map("name","game_minecraft")))).then(AccountSession.PROFILE,200,Json.map("id","1234567890abcdef1234567890abcdef","name","OwnedPlayer"));}
    interface Throwing {void run()throws Exception;}
    static void fails(AccountSession.Failure expected,Throwing fn)throws Exception{
        try{fn.run();throw new AssertionError("Failure expected");}catch(AccountSession.AuthException e){check(e.failure==expected,"Wrong failure: "+e.failure);check(!e.toString().contains(MC)&&!e.toString().contains(DC)&&e.getCause()==null,"Secret/cause leaked");}
    }
    public static void main(String[]args)throws Exception{
        check(args.length==1,"fixture directory");Path root=Path.of(args[0]);Files.createDirectories(root);
        AccountSession.Settings settings=AccountSession.Settings.publicClient(CLIENT);
        Time time=new Time();View ui=new View();Wire wire=chain(time);LaunchIdentity identity=AccountSession.authorize(settings,ui,wire,time);
        check(identity.ownershipVerified()&&identity.gameMode().equals("Licensed Java Edition"),"Ownership not real");
        check(ui.shown==1&&ui.code.equals("ABCD-EFGH")&&ui.uri.startsWith("https://"),"Device UI");
        check(wire.steps.isEmpty(),"Flow incomplete");
        String[]base={"--version","1.20.1","--username","PS4JavaDemo","--uuid","offline","--accessToken","","--userType","legacy","--demo","--disableChat"};
        String[]launch=identity.arguments(base);List<String>a=Arrays.asList(launch);
        check(!a.contains("--demo")&&a.get(a.indexOf("--accessToken")+1).equals(MC)&&a.get(a.indexOf("--username")+1).equals("OwnedPlayer")&&a.get(a.indexOf("--userType")+1).equals("msa"),"Full launch identity");
        check(!a.contains("--disableChat"),"Old demo restriction leaked into licensed launch");
        check(!identity.toString().contains(MC),"toString token leak");identity.close();fails(AccountSession.Failure.TOKEN_EXPIRED,()->identity.arguments(base));
        ByteArrayOutputStream filtered=new ByteArrayOutputStream();AuthLogGuard guard=new AuthLogGuard(filtered,MC.toCharArray());
        guard.write(("before "+MC.substring(0,7)).getBytes(StandardCharsets.UTF_8));guard.flush();
        guard.write((MC.substring(7)+" after").getBytes(StandardCharsets.UTF_8));guard.close();
        check(!filtered.toString("UTF-8").contains(MC)&&filtered.toString("UTF-8").contains("<redacted-account-token>"),"Split/flush token log leak");
        LaunchIdentity demo=LaunchIdentity.demo();
        check(!demo.ownershipVerified()&&Arrays.asList(demo.arguments(base)).contains("--demo"),"Explicit demo lost restrictions");demo.close();
        Wire unused=new Wire(new Time());fails(AccountSession.Failure.REGISTRATION_REQUIRED,()->AccountSession.authorize(AccountSession.Settings.missing(),new View(),unused,new Time()));check(unused.calls==0,"Missing registration made network call");
        Time rtime=new Time();Wire rejected=new Wire(rtime).then(AccountSession.DEVICE,403,Json.map("error",MC));fails(AccountSession.Failure.REGISTRATION_REJECTED,()->AccountSession.authorize(settings,new View(),rejected,rtime));
        Time notOwnerTime=new Time();Wire notOwner=chain(notOwnerTime);List<Step>steps=new ArrayList<>(notOwner.steps);steps.set(5,new Step(AccountSession.OWNERSHIP,200,Json.map("items",Collections.emptyList()),0));notOwner.steps.clear();notOwner.steps.addAll(steps);
        fails(AccountSession.Failure.NO_JAVA_ENTITLEMENT,()->AccountSession.authorize(settings,new View(),notOwner,notOwnerTime));check(notOwner.calls==6,"Nonowner reached profile/full game");
        Time wrongTime=new Time();Wire wrong=chain(wrongTime);steps=new ArrayList<>(wrong.steps);steps.set(3,new Step(AccountSession.XSTS,200,xbox(ST,"999"),0));wrong.steps.clear();wrong.steps.addAll(steps);
        fails(AccountSession.Failure.IDENTITY_MISMATCH,()->AccountSession.authorize(settings,new View(),wrong,wrongTime));check(wrong.calls==4,"Mismatched XSTS identity used");
        Time expTime=new Time();Wire expired=chain(expTime);steps=new ArrayList<>(expired.steps);steps.set(4,new Step(AccountSession.MINECRAFT,200,Json.map("access_token",MC,"expires_in",1),0));steps.set(6,new Step(AccountSession.PROFILE,200,Json.map("id","1234567890abcdef1234567890abcdef","name","OwnedPlayer"),2000));expired.steps.clear();expired.steps.addAll(steps);
        fails(AccountSession.Failure.TOKEN_EXPIRED,()->AccountSession.authorize(settings,new View(),expired,expTime));
        Time slowTime=new Time();Wire slow=chain(slowTime);steps=new ArrayList<>(slow.steps);steps.add(1,new Step(AccountSession.TOKEN,400,Json.map("error","authorization_pending"),0));steps.add(2,new Step(AccountSession.TOKEN,400,Json.map("error","slow_down"),0));slow.steps.clear();slow.steps.addAll(steps);
        LaunchIdentity slowIdentity=AccountSession.authorize(settings,new View(),slow,slowTime);check(slow.pollTimes.equals(Arrays.asList(2000L,4000L,11000L)),"Polling/slow_down interval");slowIdentity.close();
        Time deadlineTime=new Time();Map<String,Object>shortDevice=device();shortDevice.put("expires_in",1);Wire shortWire=new Wire(deadlineTime).then(AccountSession.DEVICE,200,shortDevice);
        fails(AccountSession.Failure.DEVICE_EXPIRED,()->AccountSession.authorize(settings,new View(),shortWire,deadlineTime));check(shortWire.calls==1,"Expired code polled");
        Time declinedTime=new Time();Wire declined=new Wire(declinedTime).then(AccountSession.DEVICE,200,device()).then(AccountSession.TOKEN,400,Json.map("error","authorization_declined"));
        fails(AccountSession.Failure.DECLINED,()->AccountSession.authorize(settings,new View(),declined,declinedTime));
        View cancel=new View();cancel.cancel=true;Wire cancelled=new Wire(new Time());fails(AccountSession.Failure.CANCELLED,()->AccountSession.authorize(settings,cancel,cancelled,new Time()));check(cancelled.calls==0,"Cancel network call");
        Time brokenTime=new Time();Wire broken=new Wire(brokenTime);broken.broken=true;fails(AccountSession.Failure.NETWORK_OR_TLS,()->AccountSession.authorize(settings,new View(),broken,brokenTime));
        Time apiTime=new Time();Wire deniedApi=chain(apiTime);steps=new ArrayList<>(deniedApi.steps);steps.set(4,new Step(AccountSession.MINECRAFT,403,Json.map("errorMessage","Invalid app registration"),0));deniedApi.steps.clear();deniedApi.steps.addAll(steps);
        fails(AccountSession.Failure.REGISTRATION_REJECTED,()->AccountSession.authorize(settings,new View(),deniedApi,apiTime));
        for(String bad:Arrays.asList("http://api.minecraftservices.com/minecraft/profile","https://api.minecraftservices.com.evil.test/minecraft/profile","https://api.minecraftservices.com:443/minecraft/profile",AccountSession.PROFILE+"?access_token="+MC,"https://user:pass@api.minecraftservices.com/minecraft/profile")){
            fails(AccountSession.Failure.NETWORK_OR_TLS,()->AccountSession.allowed(bad));
        }
        // Default JSSE trust managers and TLS-level hostname checks; no permissive verifier.
        AccountSession.Https https=new AccountSession.Https();SSLSocket socket=(SSLSocket)((AccountSession.EndpointFactory)https.factory).checked(SSLContext.getDefault().getSocketFactory().createSocket());
        check("HTTPS".equals(socket.getSSLParameters().getEndpointIdentificationAlgorithm()),"TLS hostname checks not enabled");socket.close();
        Path config=root.resolve("account-public.ini");Files.writeString(config,"publicClientId="+CLIENT+"\napplicationName=Fixture own registration\n");check(AccountSession.Settings.read(config).publicClientId.equals(CLIENT),"Public registration read");
        Files.writeString(config,"publicClientId="+CLIENT+"\naccessToken="+MC+"\n");try{AccountSession.Settings.read(config);throw new AssertionError("Secret config accepted");}catch(IOException expected){}
        check(Files.list(root).count()==1,"Auth created secret session files");
        Files.writeString(config,"provider=override\nprivateDevelopment=true\nthirdPartyClientId="+CLIENT+"\nthirdPartyApplicationName=Fixture third-party registration\n");
        AccountSession.Settings override=AccountSession.Settings.read(config);check(override.thirdParty()&&override.selectedClientId().equals(CLIENT),"Explicit override selection");
        fails(AccountSession.Failure.CANCELLED,()->AccountSession.authorize(override,new View()));
        for(String invalid:Arrays.asList("provider=borrowed\n","provider=override\nprivateDevelopment=false\nthirdPartyClientId="+CLIENT+"\nthirdPartyApplicationName=Fixture\n","privateDevelopment=yes\n","provider=own\nprovider=own\n","publicClientId="+CLIENT+"\n","password=unsafe\n")){
            Files.writeString(config,invalid);try{AccountSession.Settings.read(config);throw new AssertionError("Unsafe settings accepted");}catch(IOException expected){assertions++;}
        }
        vaultChecks(root,settings);
        System.out.println("AUTH_REFERENCE_PASS assertions="+assertions+" registration403_nonowner_uhs_expiry_interval_slowdown_cancel_allowlist_TLS_identity_demo_override_vault_refresh_signout=true no_live_requests=true");
    }
    static void vaultChecks(Path root,AccountSession.Settings settings)throws Exception{
        check(RefreshVault.supported(),"PC crypto unavailable");Path vault=root.resolve("account.vault");char[]pass="local vault password fixture".toCharArray(),refresh=RT.toCharArray();
        RefreshVault.write(vault,CLIENT,pass,refresh);byte[]first=Files.readAllBytes(vault);check(!new String(first,StandardCharsets.ISO_8859_1).contains(RT),"Plaintext vault token");
        char[]read=RefreshVault.read(vault,CLIENT,pass);check(Arrays.equals(read,refresh),"Vault roundtrip");Arrays.fill(read,'\0');
        RefreshVault.write(vault,CLIENT,pass,refresh);byte[]second=Files.readAllBytes(vault);check(!Arrays.equals(first,second),"Salt/nonce reused");
        fails(AccountSession.Failure.VAULT_LOCKED,()->RefreshVault.read(vault,CLIENT,"incorrect password".toCharArray()));
        fails(AccountSession.Failure.VAULT_LOCKED,()->RefreshVault.read(vault,"22345678-1234-1234-1234-123456789abc",pass));
        second[second.length-1]^=1;Files.write(vault,second);fails(AccountSession.Failure.VAULT_LOCKED,()->RefreshVault.read(vault,CLIENT,pass));
        Files.write(vault,new byte[]{1,2,3});fails(AccountSession.Failure.VAULT_LOCKED,()->RefreshVault.read(vault,CLIENT,pass));
        Time time=new Time();Wire wire=chain(time);wire.steps.removeFirst();wire.steps.removeFirst();wire.steps.addFirst(new Step(AccountSession.TOKEN,200,token(),0));final char[][]next={null};
        LaunchIdentity refreshed=AccountSession.refresh(settings,new View(),wire,time,refresh,value->next[0]=value);check(refreshed.ownershipVerified()&&wire.steps.isEmpty()&&Arrays.equals(next[0],refresh),"Refresh skipped ownership/profile");refreshed.close();Arrays.fill(next[0],'\0');
        Time rejectedTime=new Time();Wire rejected=new Wire(rejectedTime).then(AccountSession.TOKEN,400,Json.map("error","invalid_grant","error_description",RT));
        fails(AccountSession.Failure.AUTHORIZATION_FAILED,()->AccountSession.refresh(settings,new View(),rejected,rejectedTime,refresh,value->{throw new AssertionError("Rejected refresh saved");}));
        RefreshVault.delete(vault);check(!Files.exists(vault),"Signout kept vault");check(Files.list(root).count()==1,"Temporary vault file retained");Arrays.fill(pass,'\0');Arrays.fill(refresh,'\0');
    }
}
