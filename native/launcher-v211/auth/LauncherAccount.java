package org.ps4java.auth;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.ps4java.services.Json;

/** Account owner in the launcher JVM. The game only consumes a short-lived capability. */
public final class LauncherAccount {
    public enum State { INIT, RESTORE_SESSION, SIGN_IN_REQUIRED, ENTITLEMENT_CHECK, MAIN_LAUNCHER }
    private static LaunchIdentity identity;
    private static State state=State.INIT;
    private static native byte[] consume();
    private static native void publish(byte[] envelope);
    private static native void clear();
    private static native void markVerified(long expiresEpochMs);
    private LauncherAccount() {}
    public static synchronized boolean ready(){return identity!=null&&!identity.expired();}
    public static synchronized void signOut(){if(identity!=null)identity.close();identity=null;AccountSession.clearMemoryRefresh();clear();state=State.SIGN_IN_REQUIRED;}
    /** Called on the service thread; no UI surface is opened during background refresh. */
    public static synchronized int maintain(){
        if(identity==null)return 1;
        if(identity.expiresEpochMs()-System.currentTimeMillis()>120000L)return 0;
        if(!AccountSession.canRefresh())return identity.expired()?1:0;
        try{LaunchIdentity next=AccountSession.refreshLauncher(new AccountSession.Ui(){public void display(String c,String u,String m){}public boolean pollCancel(){return false;}});identity.close();identity=next;publishCurrent();return 0;}
        catch(IOException failure){System.err.println("ACCOUNT_REFRESH_FAILED state=SIGN_IN_REQUIRED reason="+org.ps4java.services.TrustedHttps.reason(failure));signOut();return 1;}
    }
    public static synchronized String state(){return state.name();}
    private static int installation(String directory,NativeAccountUi ui){
        for(;;)try{org.ps4java.services.OfficialGameInstall.ensure(directory,ui);return 0;}
        catch(Exception failure){int action=ui.installationProblem("Minecraft installation is incomplete. Account verified; cached downloads and saves are kept. "+org.ps4java.services.TrustedHttps.reason(failure));if(action==0)continue;return action==1?2:1;}
    }
    public static synchronized int startup(String directory) {
        state=State.RESTORE_SESSION;
        try(NativeAccountUi ui=new NativeAccountUi(Path.of(directory))) {
            byte[] transferred=consume();
            if(transferred!=null)try{identity=decode(transferred);markVerified(identity.expiresEpochMs());}
            catch(IOException invalid){clear();identity=null;}finally{Arrays.fill(transferred,(byte)0);}
            // Repair a returning account's content without discarding its valid identity.
            if(ready()){AccountSession.restoreRefreshForReturningLauncher(Path.of(directory).resolve("account-public.ini"));int code=installation(directory,ui);if(code==0)state=State.MAIN_LAUNCHER;return code;}
            state=State.SIGN_IN_REQUIRED;
            for(;;)try {
                identity=AccountSession.authorizeLauncher(Path.of(directory).resolve("account-public.ini"),new AccountSession.Ui(){
                    public void display(String code,String uri,String message){ui.display(code,uri,message);}
                    public boolean pollCancel(){return ui.pollCancel();}
                    public void storageStatus(String text){ui.storageStatus(text);}
                    public void stage(String text){if(text.startsWith("Verifying"))state=State.ENTITLEMENT_CHECK;ui.stage(text);}
                    public boolean confirmRegistration(String n,String id,boolean third){return ui.confirmRegistration(n,id,third);}
                    public int sessionChoice(boolean existing,boolean supported){return ui.sessionChoice(existing,supported);}
                    public char[] vaultPassword(boolean create){return ui.vaultPassword(create);}
                });
                publishCurrent();int code=installation(directory,ui);if(code==0)state=State.MAIN_LAUNCHER;return code;
            } catch(AccountSession.AuthException problem) {
                state=State.SIGN_IN_REQUIRED;int action=ui.problem(problem.getMessage());
                if(action==0)continue;return action==1?2:1;
            } catch(IOException storageOrHandoff) {
                state=State.SIGN_IN_REQUIRED;int action=ui.problem("Secure account storage or handoff is unavailable. No game was launched. "+org.ps4java.services.TrustedHttps.reason(storageOrHandoff));
                if(action==0)continue;return action==1?2:1;
            }
        } catch(IOException problem){state=State.SIGN_IN_REQUIRED;return 3;}
    }
    public static synchronized void publishCurrent()throws IOException {
        if(!ready())throw new AccountSession.AuthException(AccountSession.Failure.TOKEN_EXPIRED);
        byte[] bytes=identity.envelope();try{publish(bytes);markVerified(identity.expiresEpochMs());}finally{Arrays.fill(bytes,(byte)0);}
    }
    /** No HTTP, device-code flow or vault access is permitted from this game entry point. */
    public static LaunchIdentity game(boolean explicitDemo)throws IOException {
        if(explicitDemo)return LaunchIdentity.demo();
        byte[] bytes=consume();if(bytes==null)throw new IOException("No authenticated launcher handoff. Return to Account; no demo fallback was used.");
        try{LaunchIdentity next=decode(bytes);markVerified(next.expiresEpochMs());return next;}finally{Arrays.fill(bytes,(byte)0);}
    }
    /** Catch failures before game logging initializes; redact even an expired cached access token. */
    public static void logFailure(Throwable failure,String path){
        byte[] payload=null;char[] access=new char[0];
        try{
            Throwable first=failure;for(int n=0;n<12&&first.getCause()!=null;n++)first=first.getCause();
            // Public exception type only; never serialize an HTTP body, account or token here.
            String type=first.getClass().getName();
            if(type.matches("[A-Za-z0-9_.$]{1,160}"))Files.writeString(Path.of("/data/ps4java/launcher/v1/game-failure-type.ini"),"type="+type+"\n",StandardCharsets.US_ASCII);
            payload=consume();if(payload!=null){Map<String,Object> m=Json.object(Json.parse(new String(payload,StandardCharsets.UTF_8)));access=Json.text(m,"access","").toCharArray();}
            try(PrintStream out=new PrintStream(new AuthLogGuard(new FileOutputStream(path),access),true,StandardCharsets.UTF_8)){failure.printStackTrace(out);}
        }catch(Throwable loggingFailure){System.err.println("STARTUP_FAILURE type="+failure.getClass().getName()+" detailLogUnavailable=true");}
        finally{if(payload!=null)Arrays.fill(payload,(byte)0);Arrays.fill(access,'\0');}
    }
    static LaunchIdentity decode(byte[] bytes)throws IOException {
        if(bytes.length>4096)throw new IOException("Account handoff bounds");
        Map<String,Object> m=Json.object(Json.parse(new String(bytes,StandardCharsets.UTF_8)));
        if(Json.number(m,"schema",0)!=1||!Json.flag(m,"javaOwnership",false))throw new IOException("Unverified handoff");
        String name=Json.text(m,"name",""),id=Json.text(m,"uuid",""),token=Json.text(m,"access","");
        long until=Json.number(m,"expiresEpochMs",0),now=System.currentTimeMillis();
        if(!name.matches("[A-Za-z0-9_]{1,16}")||!id.matches("[0-9a-f]{32}")||token.isEmpty()||token.length()>3500||until<=now||until-now>86400000L)throw new IOException("Invalid or expired account handoff");
        return LaunchIdentity.verified(name,id,token,System.nanoTime()+(until-now)*1000000L,AccountSession.SYSTEM);
    }
}
