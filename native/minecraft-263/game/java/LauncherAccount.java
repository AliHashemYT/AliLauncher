/* AliLauncher — created and maintained by AliHashemYT.
 * Game-process consumer of the launcher's existing short-lived kernel capability.
 * No sign-in, refresh-vault access, HTTP or offline/full-game fallback here. */
package org.ps4java.auth;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import org.ps4java.services.Json;

public final class LauncherAccount {
    private static native byte[] consume();
    private static native void publish(byte[] bytes);
    private static native void clear();
    private static native void markVerified(long expiry);
    private LauncherAccount(){}
    public interface Entry { void run(String[] args)throws Throwable; }
    public static void invokeOwned(String[] base,Entry entry)throws Throwable {
        byte[] encoded=consume();
        if(encoded==null)throw new IOException("No authenticated launcher capability; no game or demo was launched");
        char[] token=null;String[] args=null;PrintStream beforeOut=System.out,beforeErr=System.err;
        PrintStream guardedOut=null,guardedErr=null;
        try {
            if(encoded.length>4096)throw new IOException("Account capability exceeds bounds");
            Map<String,Object> m=Json.object(Json.parse(new String(encoded,StandardCharsets.UTF_8)));
            if(Json.number(m,"schema",0)!=1||!Json.flag(m,"javaOwnership",false))throw new IOException("Launcher ownership verification missing");
            String name=Json.text(m,"name",""),uuid=Json.text(m,"uuid",""),access=Json.text(m,"access","");
            long expires=Json.number(m,"expiresEpochMs",0),now=System.currentTimeMillis();
            if(!name.matches("[A-Za-z0-9_]{1,16}")||!uuid.matches("[0-9a-f]{32}")||access.isEmpty()||access.length()>3500||expires<=now||expires-now>86400000L)throw new IOException("Invalid or expired launcher capability");
            token=access.toCharArray();
            guardedOut=new PrintStream(new AuthLogGuard(beforeOut,token),true,StandardCharsets.UTF_8);
            guardedErr=new PrintStream(new AuthLogGuard(beforeErr,token),true,StandardCharsets.UTF_8);
            System.setOut(guardedOut);System.setErr(guardedErr);markVerified(expires);
            List<String> values=new ArrayList<>(Arrays.asList(base));
            for(String s:values)if(s.equals("--demo")||s.startsWith("--demo=")||s.equals("--accessToken")||s.startsWith("--accessToken=")||s.equals("--username")||s.startsWith("--username=")||s.equals("--uuid")||s.startsWith("--uuid="))throw new IOException("Unexpected identity argument in game configuration");
            Collections.addAll(values,"--username",name,"--uuid",uuid,"--accessToken",access);
            args=values.toArray(String[]::new);entry.run(args);
        } catch(Throwable failure) {
            // Preserve the first real failure while its account filter is active.
            if(guardedErr!=null)failure.printStackTrace(guardedErr);
            else beforeErr.println("GAME263_ACCOUNT_FAILURE type="+failure.getClass().getName());
            throw new GameLaunchFailure(failure.getClass().getName());
        } finally {
            if(guardedOut!=null)guardedOut.flush();if(guardedErr!=null)guardedErr.flush();
            System.setOut(beforeOut);System.setErr(beforeErr);
            if(guardedOut!=null)guardedOut.close();if(guardedErr!=null)guardedErr.close();
            Arrays.fill(encoded,(byte)0);if(token!=null)Arrays.fill(token,'\0');if(args!=null)Arrays.fill(args,null);
        }
    }
    public static final class GameLaunchFailure extends Exception {
        GameLaunchFailure(String type){super("Minecraft26.3 failed: "+type);}
    }
}
