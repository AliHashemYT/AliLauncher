package org.ps4java.auth;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.io.*;
import java.lang.reflect.*;
import java.util.*;
/** AliLauncher by AliHashemYT. Actual auth logic with offline HTTP fixtures only. */
public final class PrivateOverrideReference {
    static int checks;
    static void check(boolean v,String message){checks++;if(!v)throw new AssertionError(message);}
    static void reject(AuthReference.Throwing f)throws Exception{try{f.run();throw new AssertionError("Bad private capability accepted");}catch(IOException expected){checks++;}}
    static final class Ui implements AccountSession.Ui {
        String name,status;boolean third;int confirmations,codes;
        public void display(String c,String u,String m){codes++;check(!m.contains(AuthReference.DC),"Device secret displayed");}
        public boolean pollCancel(){return false;}
        public boolean confirmRegistration(String n,String id,boolean t){name=n;third=t;confirmations++;return true;}
        public void storageStatus(String s){status=s;}
        public int sessionChoice(boolean v,boolean c){throw new AssertionError("Private auth opened persistent session UI");}
        public char[] vaultPassword(boolean c){throw new AssertionError("Private auth opened vault");}
    }
    public static void main(String[] args)throws Exception {
        Path root=Path.of(args[0]);Files.createDirectories(root);Path capsule=root.resolve("private-personal.ini"),user=root.resolve("account-public.ini"),absent=root.resolve("no-private.ini");
        System.setProperty("alilauncher.registrationPolicy",root.resolve("no-policy.json").toString());System.setProperty("alilauncher.accountDefaults",root.resolve("no-defaults.ini").toString());
        String source=Files.readString(Path.of(args[1]),StandardCharsets.US_ASCII);
        String permanent="publicClientId=00000000-0000-0000-0000-000000000000\napplicationName=AliLauncher\nprovider=own\n";
        Files.writeString(user,permanent);Files.writeString(capsule,source,StandardCharsets.US_ASCII);
        AccountSession.Settings own=AccountSession.Settings.readWithPrivateCapability(user,absent);
        check(!own.thirdParty()&&!own.privatePersonalMemoryOnly,"Production owned config changed");
        AccountSession.Settings selected=AccountSession.Settings.readWithPrivateCapability(user,capsule);
        check(selected.thirdParty()&&selected.privatePersonalMemoryOnly&&selected.privateDevelopment,"Private scope lost");
        check(selected.publicClientId.equals(own.publicClientId),"Permanent ID lost");
        check(selected.selectedClientId().equals("c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"),"Wrong private ID");
        check(selected.selectedApplicationName().equals("Prism Launcher"),"Incorrect consent name");
        check(Files.readString(user).equals(permanent),"Permanent config changed");
        // Plain user-config overrides remain rejected without a package capability.
        Files.writeString(user,"provider=override\nprivateDevelopment=true\nthirdPartyClientId="+selected.selectedClientId()+"\nthirdPartyApplicationName=Prism Launcher\n");
        reject(()->AccountSession.Settings.readWithPrivateCapability(user,absent));
        // A valid package does not parse or replace unrelated persisted settings.
        Files.writeString(user,"opaque permanent account configuration sentinel");
        check(AccountSession.Settings.readWithPrivateCapability(user,capsule).privatePersonalMemoryOnly,"Private config depends on global data");
        String[] flags={"nonDistributable","memoryOnly","explicitlySelected","privateDevelopment"};
        for(String key:flags){Files.writeString(capsule,source.replace(key+"=true",key+"=false"));reject(()->AccountSession.Settings.readWithPrivateCapability(user,capsule));}
        for(String bad:List.of(source.replace("mode=private-personal","mode=public"),source.replace("provider=override","provider=own"),source.replace("allowedClientId="+selected.selectedClientId(),"allowedClientId=11111111-2222-3333-4444-555555555555"),source+"memoryOnly=true\n",source+"accessToken=not-a-real-token\n",source.replace("memoryOnly=true\n",""),source.replace("applicationName=AliLauncher","applicationName="),"x".repeat(2049))){Files.writeString(capsule,bad);reject(()->AccountSession.Settings.readWithPrivateCapability(user,capsule));}
        Files.writeString(capsule,source,StandardCharsets.US_ASCII);
        // Actual private entry invokes the same complete service/entitlement chain.
        // PlatformSession native methods are UNBOUND on PC: touching them fails.
        AccountSession.clearMemoryRefresh();AuthReference.Time clock=new AuthReference.Time();AuthReference.Wire wire=AuthReference.chain(clock);Ui ui=new Ui();
        final AuthReference.Wire initialWire=wire;
        AccountSession.Transport transport=(method,url,headers,body)->{
            if(url.equals(AccountSession.DEVICE)||url.equals(AccountSession.TOKEN))check(new String(body,StandardCharsets.UTF_8).contains("client_id="+selected.selectedClientId()),"Wrong application sent to Microsoft");
            return initialWire.call(method,url,headers,body);
        };
        LaunchIdentity identity=AccountSession.authorizePrivatePersonal(selected,ui,transport,clock);
        check(wire.calls==7&&wire.steps.isEmpty(),"Private service chain incomplete");
        check(identity.ownershipVerified()&&identity.gameMode().equals("Licensed Java Edition"),"Unverified private identity");
        check(ui.third&&ui.name.equals("Prism Launcher")&&ui.confirmations==1&&ui.codes==1,"Consent identity hidden");
        check(ui.status.contains("memory only")&&AccountSession.canRefresh(),"Memory refresh unavailable");
        check(Files.readString(user).equals("opaque permanent account configuration sentinel"),"Persistent user data changed");
        // Even an accidental generic save call must return before native SaveData.
        Method save=AccountSession.class.getDeclaredMethod("savePlatform",AccountSession.Settings.class,char[].class,AccountSession.Ui.class);save.setAccessible(true);
        save.invoke(null,selected,"fixture-only-refresh".toCharArray(),ui);
        identity.close();AccountSession.clearMemoryRefresh();check(!AccountSession.canRefresh(),"Private signout retained memory refresh");
        AuthReference.fails(AccountSession.Failure.REGISTRATION_REQUIRED,()->AccountSession.authorizePrivatePersonal(own,new Ui(),new AuthReference.Wire(new AuthReference.Time()),new AuthReference.Time()));
        clock=new AuthReference.Time();wire=AuthReference.chain(clock);List<AuthReference.Step> steps=new ArrayList<>(wire.steps);steps.set(5,new AuthReference.Step(AccountSession.OWNERSHIP,200,Map.of("items",List.of()),0));wire.steps.clear();wire.steps.addAll(steps);
        final AuthReference.Time noOwnerClock=clock;final AuthReference.Wire noOwnerWire=wire;
        AuthReference.fails(AccountSession.Failure.NO_JAVA_ENTITLEMENT,()->AccountSession.authorizePrivatePersonal(selected,new Ui(),noOwnerWire,noOwnerClock));
        check(wire.calls==6&&!AccountSession.canRefresh(),"Ownership failure yielded persistent/refresh success");
        clock=new AuthReference.Time();wire=AuthReference.chain(clock);steps=new ArrayList<>(wire.steps);steps.set(4,new AuthReference.Step(AccountSession.MINECRAFT,403,Map.of("error","Forbidden"),0));wire.steps.clear();wire.steps.addAll(steps);
        final AuthReference.Time deniedClock=clock;final AuthReference.Wire deniedWire=wire;
        AuthReference.fails(AccountSession.Failure.MINECRAFT_SERVICE_FORBIDDEN,()->AccountSession.authorizePrivatePersonal(selected,new Ui(),deniedWire,deniedClock));
        check(wire.calls==5&&!AccountSession.canRefresh(),"403 was disguised as ownership success");
        check(Files.list(root).count()==2,"Private auth created an account/vault file");
        System.out.println("PRIVATE_OVERRIDE_PC_PASS checks="+checks+" productionDefaultPreserved=true privateCapabilityRequired=true consentIdentified=true realAuthLogicFixture=true ownershipRequired=true platformNativesUnbound=true globalCredentialsUntouched=true privateMemorySignout=true liveRequests=false physicalPs4=false");
    }
}
