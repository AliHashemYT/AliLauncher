// AliLauncher — created and maintained by AliHashemYT.
package org.ps4java.auth;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
/** Actual authorization/refresh logic with offline HTTP and per-client storage.
 * Synthetic credentials only; does NOT prove PS4 encryption or native storage.
 */
public final class ScopedSessionReference {
    static int checks;
    static void check(boolean b,String reason){checks++;if(!b)throw new AssertionError(reason);}
    static final String OWN="00000000-0000-0000-0000-000000000000";
    static final class Ui implements AccountSession.Ui {
        int codes,confirmed;String status,name;
        public void display(String c,String u,String m){codes++;}
        public boolean pollCancel(){return false;}
        public void storageStatus(String s){status=s;}
        public boolean confirmRegistration(String n,String id,boolean third){confirmed++;name=n;check(third&&n.equals("Prism Launcher"),"Registered application hidden");return true;}
        public int sessionChoice(boolean v,boolean c){throw new AssertionError("Global vault choice used");}
        public char[] vaultPassword(boolean creating){throw new AssertionError("Global vault opened");}
    }
    static final class Store implements ClientSession.Store {
        final Map<String,byte[]> data=new HashMap<>();int probes,reads,writes,forgets,probeCode;boolean writeFails;
        String expected;
        Store(String client)throws IOException{expected=client;data.put(OWN,"OWN-ENCRYPTED-FIXTURE-SENTINEL".getBytes(StandardCharsets.US_ASCII));}
        void bound(String c){check(c.equals(expected),"Wrong client storage touched");}
        public int probe(String c){bound(c);probes++;return probeCode;}
        public char[] restore(String c)throws IOException{bound(c);reads++;byte[] b=data.get(c);return PlatformSession.decode(c,b==null?null:b.clone());}
        public void save(String c,char[]t)throws IOException{bound(c);if(writeFails)throw new IOException("Fixture save failure");writes++;data.put(c,PlatformSession.encode(c,t));}
        public void forget(String c){bound(c);forgets++;data.remove(c);}
        void preserved(){check(Arrays.equals(data.get(OWN),"OWN-ENCRYPTED-FIXTURE-SENTINEL".getBytes(StandardCharsets.US_ASCII)),"Own registration overwritten");}
    }
    static AuthReference.Wire refreshWire(AuthReference.Time clock){
        AuthReference.Wire w=AuthReference.chain(clock);w.steps.removeFirst();w.steps.removeFirst();w.steps.addFirst(new AuthReference.Step(AccountSession.TOKEN,200,AuthReference.token(),0));return w;
    }
    static void failure(AccountSession.Settings s,Ui ui,AuthReference.Wire w,AuthReference.Time t,Store store,AccountSession.Failure expected)throws Exception{
        AuthReference.fails(expected,()->AccountSession.authorizePrivatePersonal(s,ui,w,t,store));checks++;
    }
    public static void main(String[]args)throws Exception{
        Path root=Path.of(args[0]);Files.createDirectories(root);Path capsule=Path.of(args[1]);
        System.setProperty("alilauncher.registrationPolicy",root.resolve("none.json").toString());System.setProperty("alilauncher.accountDefaults",root.resolve("none.ini").toString());
        AccountSession.Settings s=AccountSession.Settings.readWithPrivateCapability(root.resolve("absent.ini"),capsule);check(s.privatePersonal&&s.thirdParty(),"Private capsule lost");
        String client=s.selectedClientId();Store store=new Store(client);Ui ui=new Ui();AuthReference.Time time=new AuthReference.Time();AuthReference.Wire w=AuthReference.chain(time);
        AccountSession.clearMemoryRefresh();LaunchIdentity id=AccountSession.authorizePrivatePersonal(s,ui,w,time,store);
        check(id.ownershipVerified()&&w.calls==7&&w.steps.isEmpty(),"First sign-in skipped ownership");check(ui.codes==1&&store.writes==1&&store.forgets==0,"First sign-in not saved");check(ui.status.contains("encrypted SaveData"),"Save status inaccurate");store.preserved();id.close();AccountSession.clearMemoryRefresh();
        // A new logical process restores from persisted bytes, not memoryRefresh.
        Ui returning=new Ui();AuthReference.Time nextTime=new AuthReference.Time();AuthReference.Wire next=refreshWire(nextTime);
        id=AccountSession.authorizePrivatePersonal(s,returning,next,nextTime,store);
        check(returning.codes==0&&next.calls==6&&next.steps.isEmpty(),"Returning session asked for device code");check(id.ownershipVerified()&&store.writes==2&&AccountSession.canRefresh(),"Refresh did not renew/verify");store.preserved();id.close();AccountSession.clearMemoryRefresh();
        // Non-revocation failures do NOT delete any client credential.
        for(int kind=0;kind<3;kind++){
            AuthReference.Time t=new AuthReference.Time();AuthReference.Wire bad=refreshWire(t);List<AuthReference.Step> steps=new ArrayList<>(bad.steps);
            AccountSession.Failure expected;
            if(kind==0){steps.set(3,new AuthReference.Step(AccountSession.MINECRAFT,403,Map.of("error","Forbidden"),0));expected=AccountSession.Failure.MINECRAFT_SERVICE_FORBIDDEN;}
            else if(kind==1){steps.set(4,new AuthReference.Step(AccountSession.OWNERSHIP,200,Map.of("items",List.of()),0));expected=AccountSession.Failure.NO_JAVA_ENTITLEMENT;}
            else{steps.set(0,new AuthReference.Step(AccountSession.TOKEN,400,Map.of("error","invalid_scope"),0));expected=AccountSession.Failure.AUTHORIZATION_FAILED;}
            bad.steps.clear();bad.steps.addAll(steps);int oldWrites=store.writes;byte[] before=store.data.get(client).clone();failure(s,new Ui(),bad,t,store,expected);
            check(store.forgets==0&&store.writes==oldWrites&&Arrays.equals(store.data.get(client),before),"Failure removed good saved grant");store.preserved();
        }
        // Explicit Microsoft revocation deletes ONLY this client then runs QR.
        AuthReference.Time rt=new AuthReference.Time();AuthReference.Wire revoked=AuthReference.chain(rt);revoked.steps.addFirst(new AuthReference.Step(AccountSession.TOKEN,400,Map.of("error","invalid_grant"),0));Ui revokedUi=new Ui();
        id=AccountSession.authorizePrivatePersonal(s,revokedUi,revoked,rt,store);check(store.forgets==1&&revokedUi.codes==1&&revoked.calls==8,"Revocation did not recover via legitimate login");store.preserved();id.close();AccountSession.clearMemoryRefresh();
        // A storage failure retains the current entitled session, never plaintext.
        Store unavailable=new Store(client);unavailable.probeCode=60;AuthReference.Time pt=new AuthReference.Time();Ui fallback=new Ui();
        id=AccountSession.authorizePrivatePersonal(s,fallback,AuthReference.chain(pt),pt,unavailable);check(unavailable.reads==0&&unavailable.writes==0&&fallback.status.contains("no plaintext"),"Probe failure used storage or hid reason");id.close();unavailable.preserved();AccountSession.clearMemoryRefresh();
        Store full=new Store(client);full.writeFails=true;AuthReference.Time ft=new AuthReference.Time();Ui saveFailure=new Ui();
        id=AccountSession.authorizePrivatePersonal(s,saveFailure,AuthReference.chain(ft),ft,full);check(id.ownershipVerified()&&full.writes==0&&saveFailure.status.contains("save failed"),"Save failure claimed persisted success");id.close();full.preserved();AccountSession.clearMemoryRefresh();
        Store corrupt=new Store(client);corrupt.data.put(client,PlatformSession.encode(OWN,"NOT-A-REAL-REFRESH".toCharArray()));AuthReference.Time ct=new AuthReference.Time();AuthReference.Wire noHttp=new AuthReference.Wire(ct);
        failure(s,new Ui(),noHttp,ct,corrupt,AccountSession.Failure.VAULT_LOCKED);check(noHttp.calls==0&&corrupt.forgets==0,"Corrupt/mismatched credential used or erased");corrupt.preserved();
        store.forget(client);check(!store.data.containsKey(client),"Selected-client signout failed");store.preserved();
        check(Files.list(root).count()==0,"Account logic wrote plaintext files");
        System.out.println("SCOPED_SESSION_PC_PASS checks="+checks+" freshQR=true restartRefreshNoQR=true ownershipRechecked=true wrongClientRejected=true failurePreservation=true scopedSignout=true noPlaintext=true syntheticHTTP=true PS4EncryptionProven=false");
    }
}
