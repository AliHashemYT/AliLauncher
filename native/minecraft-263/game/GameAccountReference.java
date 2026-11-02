/* AliLauncher by AliHashemYT. Supplied test capabilities, never real accounts. */
package org.ps4java.auth;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
public final class GameAccountReference {
    static native void payload(byte[] b);
    static native int marks();
    static int checks;
    static String token="fixture-access-value-not-a-real-token";
    static String envelope(boolean owned,long expires){return "{\"schema\":1,\"javaOwnership\":"+owned+",\"name\":\"FixturePlayer\",\"uuid\":\"0123456789abcdef0123456789abcdef\",\"access\":\""+token+"\",\"expiresEpochMs\":"+expires+"}";}
    static void check(boolean ok){checks++;if(!ok)throw new AssertionError("Game account reference check "+checks);}
    static void rejected(byte[] bytes,String[] args)throws Throwable{
        payload(bytes);boolean[] called={false};boolean rejected=false;
        try{LauncherAccount.invokeOwned(args,a->{called[0]=true;});}catch(Exception expected){rejected=true;}
        check(rejected&&!called[0]);
    }
    public static void main(String[] arguments)throws Throwable{
        System.load(arguments[0]);long future=System.currentTimeMillis()+60000;
        PrintStream originalOut=System.out,originalErr=System.err;ByteArrayOutputStream captured=new ByteArrayOutputStream();PrintStream capture=new PrintStream(captured,true,StandardCharsets.UTF_8);
        System.setOut(capture);System.setErr(capture);
        try{
            rejected(null,new String[0]);rejected(new byte[4097],new String[0]);rejected("{}".getBytes(StandardCharsets.UTF_8),new String[0]);
            rejected(envelope(false,future).getBytes(StandardCharsets.UTF_8),new String[0]);
            rejected(envelope(true,System.currentTimeMillis()-1000).getBytes(StandardCharsets.UTF_8),new String[0]);
            rejected(envelope(true,future+86400000L).getBytes(StandardCharsets.UTF_8),new String[0]);
            rejected(envelope(true,future).replace("FixturePlayer","../invalid").getBytes(StandardCharsets.UTF_8),new String[0]);
            for(String forbidden:new String[]{"--demo","--demo=true","--accessToken","--accessToken=bad","--username","--uuid"})rejected(envelope(true,future).getBytes(StandardCharsets.UTF_8),new String[]{forbidden});
            payload(envelope(true,future).getBytes(StandardCharsets.UTF_8));
            LauncherAccount.invokeOwned(new String[]{"--version","26.3"},a->{
                List<String> list=Arrays.asList(a);check(!list.contains("--demo"));check(list.get(list.indexOf("--accessToken")+1).equals(token));check(list.get(list.indexOf("--username")+1).equals("FixturePlayer"));
                for(char c:token.toCharArray()){System.out.print(c);System.out.flush();}
                System.err.println(token);check(marks()>0);
            });
            check(System.out==capture&&System.err==capture);
            payload(envelope(true,future).getBytes(StandardCharsets.UTF_8));boolean failed=false;
            try{LauncherAccount.invokeOwned(new String[0],a->{throw new IOException("injected failure "+token);});}catch(LauncherAccount.GameLaunchFailure expected){failed=true;check(!expected.toString().contains(token));}
            check(failed&&System.out==capture&&System.err==capture);
        }finally{System.setOut(originalOut);System.setErr(originalErr);}
        String logged=captured.toString(StandardCharsets.UTF_8);check(!logged.contains(token)&&logged.contains("<redacted-account-token>"));
        System.out.println("GAME_ACCOUNT_REFERENCE_PASSED checks="+checks+" hostOnly=true realAccountUsed=false");
    }
}
