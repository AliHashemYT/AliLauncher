package org.ps4java.auth;
import java.io.IOException;
import java.nio.file.Path;

/** Bound in the launcher service JVM before its account startup state machine. */
public final class NativeAccountUi implements AccountSession.Ui,AutoCloseable {
    private boolean remember;
    private final boolean passwordVault;
    private String disclosedName;
    private boolean disclosedThirdParty;
    public NativeAccountUi()throws IOException{this(Path.of("/data/ps4java/launcher/v1"));}
    NativeAccountUi(Path root)throws IOException{
        boolean personal=AccountSession.Settings.privatePersonal(AccountSession.Settings.PRIVATE_CAPABILITY)!=null;
        remember=personal?false:SessionPolicy.remember(root);passwordVault=personal?false:SessionPolicy.passwordVault(root);
    }
    private static native void registrationNotice(String applicationName,boolean thirdParty,boolean remembered);
    private static native void showCode(String userCode,String verificationUri,String safeMessage);
    private static native boolean cancelled();
    private static native void showStage(String safeStage);
    private static native void storageNotice(String safeStatus);
    public void storageStatus(String text){
        if(text.startsWith("Remembered login unavailable:")||text.startsWith("PS4 account save failed."))remember=false;
        if(text.startsWith("Remember login uses a separate encrypted")||text.startsWith("Account saved in its separate"))remember=true;
        if(disclosedName!=null)registrationNotice(disclosedName,disclosedThirdParty,remember);
        storageNotice(text);
    }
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
        // The user explicitly selected this private override in Account settings.
        // Identify the registration on the QR page; there is no extra consent dialog.
        disclosedName=name;disclosedThirdParty=thirdParty;registrationNotice(name,thirdParty,remember);return true;
    }
    public int sessionChoice(boolean existing,boolean crypto){
        return SessionPolicy.legacyChoice(existing,crypto,passwordVault);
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
