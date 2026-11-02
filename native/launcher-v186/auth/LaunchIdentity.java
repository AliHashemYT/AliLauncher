package org.ps4java.auth;

import java.nio.charset.StandardCharsets;
import java.io.PrintStream;
import java.util.*;

/** Unserializable launch capability; only AccountSession can construct a verified identity. */
public final class LaunchIdentity implements AutoCloseable {
    private final boolean owned;private final String username,uuid;
    private char[]token;private final long expires;private final AccountSession.Clock clock;
    private LaunchIdentity(boolean owned,String name,String id,String access,long expires,AccountSession.Clock clock){
        this.owned=owned;username=name;uuid=id;token=access.toCharArray();this.expires=expires;this.clock=clock;
    }
    static LaunchIdentity verified(String n,String id,String token,long expires,AccountSession.Clock clock){return new LaunchIdentity(true,n,id,token,expires,clock);}
    static LaunchIdentity demo(){
        String n="PS4JavaDemo",id=UUID.nameUUIDFromBytes(("OfflinePlayer:"+n).getBytes(StandardCharsets.UTF_8)).toString().replace("-","");
        return new LaunchIdentity(false,n,id,"",Long.MAX_VALUE,AccountSession.SYSTEM);
    }
    public boolean ownershipVerified(){return owned;}
    public String gameMode(){return owned?"Licensed Java Edition":"Official Demo";}
    public String username(){return username;}
    public String uuid(){return uuid;}
    public boolean expired(){return owned&&(token==null||clock.nanos()>=expires);}
    /**
     * Sensitive result: invoke Minecraft/Fabric in this same process. Never print,
     * persist, send to a worker, or pass through loadexec arguments.
     */
    public String[]arguments(String[]base)throws AccountSession.AuthException{
        if(token==null||expired())throw new AccountSession.AuthException(AccountSession.Failure.TOKEN_EXPIRED);
        List<String>out=new ArrayList<>();Set<String>values=new HashSet<>(Arrays.asList("--username","--uuid","--accessToken","--userType","--xuid","--clientId"));
        for(int i=0;i<base.length;i++){
            String a=base[i];if(values.contains(a)){if(i+1>=base.length||base[i+1].startsWith("--"))throw new IllegalArgumentException("Invalid identity launch option");i++;continue;}
            // Existing account/privacy restrictions are independent of game ownership.
            // Do not turn multiplayer or chat on merely because an entitlement exists.
            if(a.equals("--demo"))continue;
            if(a.startsWith("--accessToken=")||a.startsWith("--username=")||a.startsWith("--uuid=")||a.startsWith("--userType="))throw new IllegalArgumentException("Unsupported inline identity launch option");
            out.add(a);
        }
        Collections.addAll(out,"--username",username,"--uuid",uuid,"--accessToken",new String(token),"--userType",owned?"msa":"legacy");
        if(!owned){out.add("--demo");if(!out.contains("--disableMultiplayer"))out.add("--disableMultiplayer");if(!out.contains("--disableChat"))out.add("--disableChat");}
        return out.toArray(new String[0]);
    }
    public interface Entry {void run(String[]arguments)throws Throwable;}
    /** Keep the account token filtered while Knot performs discovery as well as game execution. */
    public PrintStream guarded(PrintStream destination){return new PrintStream(new AuthLogGuard(destination,token==null?new char[0]:token),true,StandardCharsets.UTF_8);}
    /** Preferred handoff: no process boundary; current stdout/stderr are token-filtered. */
    public void invoke(String[]base,Entry entry)throws Throwable{
        String[]arguments=arguments(base);PrintStream beforeOut=System.out,beforeErr=System.err;
        AuthLogGuard output=new AuthLogGuard(beforeOut,token),error=new AuthLogGuard(beforeErr,token);
        PrintStream guardedOut=new PrintStream(output,true,StandardCharsets.UTF_8),guardedErr=new PrintStream(error,true,StandardCharsets.UTF_8);
        try{
            System.setOut(guardedOut);System.setErr(guardedErr);entry.run(arguments);
        }finally{
            System.setOut(beforeOut);System.setErr(beforeErr);guardedOut.close();guardedErr.close();Arrays.fill(arguments,null);
        }
    }
    @Override public void close(){if(token!=null){Arrays.fill(token,'\0');token=null;}}
    @Override public String toString(){return "LaunchIdentity[mode="+gameMode()+", token=<redacted>]";}
}
