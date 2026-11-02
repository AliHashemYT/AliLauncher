package org.ps4java.auth;
import java.nio.file.*;
/** AliLauncher — created and maintained by AliHashemYT. Host configuration test. */
public final class FirstRunReference {
    public static void main(String[] args)throws Exception {
        Path root=Path.of(args[0]);Files.createDirectories(root);Path defaults=root.resolve("defaults.ini"),user=root.resolve("user.ini");
        System.setProperty("alilauncher.accountDefaults",defaults.toString());
        Files.writeString(defaults,"provider=override\nprivateDevelopment=true\nthirdPartyClientId=c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb\nthirdPartyApplicationName=Prism Launcher\n");
        AccountSession.Settings fresh=AccountSession.Settings.read(user);
        if(!fresh.thirdParty()||!fresh.selectedApplicationName().equals("Prism Launcher"))throw new AssertionError("Missing first-run defaults");
        if(Files.exists(user))throw new AssertionError("Wrote account configuration");
        String existing="publicClientId=11111111-2222-3333-4444-555555555555\napplicationName=AliLauncher test fixture\n";
        Files.writeString(user,existing);AccountSession.Settings restored=AccountSession.Settings.read(user);
        if(restored.thirdParty()||!Files.readString(user).equals(existing))throw new AssertionError("Existing account config changed");
        Files.delete(user);Files.writeString(defaults,"unknown=bad\n");try{AccountSession.Settings.read(user);throw new AssertionError("Invalid package default accepted");}catch(java.io.IOException expected){}
        Files.delete(defaults);if(!AccountSession.Settings.read(user).selectedClientId().isEmpty())throw new AssertionError("Missing registration fabricated");
        System.out.println("ALPHA_FIRST_RUN_PC_PASS packagedDefaults=true userPreferencePreserved=true invalidRejected=true credentialsUsed=false physicalPs4=false");
    }
}
