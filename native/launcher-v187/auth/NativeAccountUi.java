package org.ps4java.auth;
import java.io.IOException;

/** Bound in the launcher service JVM before its account startup state machine. */
public final class NativeAccountUi implements AccountSession.Ui,AutoCloseable {
    private static native void showCode(String userCode,String verificationUri,String safeMessage);
    private static native boolean cancelled();
    private static native void showStage(String safeStage);
    private static native int finish();
    private static native int abortToLauncher();
    public void returnToLauncher()throws IOException{int code=abortToLauncher();throw new IOException("Authentication stopped; launcher restart returned code "+code);}
    private static native int choose(String title,String detail,String option0,String option1,String option2);
    public int problem(String reason){return choose("MICROSOFT SIGN-IN REQUIRED",reason,"Retry sign-in","Account settings","Quit launcher");}
    public int installationProblem(String reason){return choose("OFFICIAL MINECRAFT INSTALLATION",reason,"Retry / repair installation","Account settings","Quit launcher");}
    private static native char[] password(boolean creating);
    public void display(String code,String uri,String message){showCode(code,uri,message);}
    public boolean pollCancel(){return cancelled();}
    public void stage(String stage){showStage(stage);}
    public boolean confirmRegistration(String name,String id,boolean thirdParty){
        if(!thirdParty)return true;
        return choose("PRIVATE DEVELOPMENT / THIRD-PARTY APP","Expected app: "+name+" | "+id+". Not independently verified. Check the EXACT app name on Microsoft's page before approving. Cancel on mismatch. Do not redistribute this borrowed registration.","I will check the exact app name","Cancel","Cancel")==0;
    }
    public int sessionChoice(boolean existing,boolean crypto){
        if(existing)return choose("SAVED ACCOUNT",crypto?"Unlock using your local vault password; never your Microsoft password.":"Encryption unavailable. Select memory-only explicitly or sign out.",crypto?"Unlock and refresh":"Unavailable","Memory-only sign-in","Sign out locally");
        return choose("ACCOUNT SESSION",crypto?"Remembering requires a separate local vault password of 12-128 characters.":"Encryption unsupported on this runtime. Only memory-only sign-in is available.","Memory-only sign-in",crypto?"Remember encrypted":"Unavailable","Cancel");
    }
    public char[] vaultPassword(boolean creating){
        char[] first=password(creating);if(first==null)return null;
        if(first.length<12||first.length>128){java.util.Arrays.fill(first,'\0');stage("Vault password must contain 12-128 characters.");return null;}
        if(!creating)return first;
        char[] again=password(false);boolean same=again!=null&&java.util.Arrays.equals(first,again);if(again!=null)java.util.Arrays.fill(again,'\0');
        if(!same){java.util.Arrays.fill(first,'\0');stage("Vault passwords did not match. Nothing was saved.");return null;}return first;
    }
    public void close()throws IOException{if(finish()!=0)throw new IOException("Native sign-in screen did not release its display/input handles");}
}
