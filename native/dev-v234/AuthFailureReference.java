package org.ps4java.auth;
import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
/** AliLauncher — created and maintained by AliHashemYT. Pending Dev2.34; no live accounts/HTTP. */
public final class AuthFailureReference {
    static int checks;
    static void check(boolean value){checks++;if(!value)throw new AssertionError("check "+checks);}
    static AccountSession.AuthException rejected(String endpoint,int status,String response,AccountSession.Failure expected)throws Exception {
        byte[] bytes=response.getBytes(StandardCharsets.UTF_8),request="sensitive fixture body".getBytes(StandardCharsets.UTF_8);
        AccountSession.Transport transport=(method,url,headers,body)->new AccountSession.Response(status,bytes);
        try{AccountSession.request(transport,"POST",endpoint,new HashMap<>(),request,AccountSession.Failure.AUTHORIZATION_FAILED);throw new AssertionError("Rejected response accepted");}
        catch(AccountSession.AuthException error){
            check(error.failure==expected);check(error.getCause()==null);check(!error.toString().contains("sensitive fixture"));
            check(Arrays.equals(bytes,new byte[bytes.length]));check(Arrays.equals(request,new byte[request.length]));return error;
        }
    }
    public static void main(String[] args)throws Exception {
        AccountSession.AuthException generic=rejected(AccountSession.MINECRAFT,403,"{\"error\":\"Forbidden\",\"errorMessage\":\"sensitive fixture details\"}",AccountSession.Failure.MINECRAFT_SERVICE_FORBIDDEN);
        check(generic.getMessage().contains("Ownership was not checked"));check(generic.getMessage().contains("AppID approval may be pending"));
        rejected(AccountSession.MINECRAFT,403,"<html>sensitive fixture forbidden</html>",AccountSession.Failure.MINECRAFT_SERVICE_FORBIDDEN);
        AccountSession.AuthException registration=rejected(AccountSession.MINECRAFT,403,"{\"errorMessage\":\"Invalid app registration\"}",AccountSession.Failure.REGISTRATION_REJECTED);
        AccountSession.AuthException revoked=rejected(AccountSession.TOKEN,400,"{\"error\":\"invalid_grant\",\"error_description\":\"sensitive fixture details\"}",AccountSession.Failure.REFRESH_REVOKED);
        AccountSession.AuthException other=rejected(AccountSession.TOKEN,400,"{\"error\":\"invalid_scope\"}",AccountSession.Failure.AUTHORIZATION_FAILED);
        for(AccountSession.AuthException error:new AccountSession.AuthException[]{generic,registration,other,new AccountSession.AuthException(AccountSession.Failure.NETWORK_OR_TLS),new AccountSession.AuthException(AccountSession.Failure.NO_JAVA_ENTITLEMENT)}){
            int[] removed={0};try{AccountSession.forgetOnlyRevokedRefresh(error,()->removed[0]++);throw new AssertionError("Failure swallowed");}
            catch(AccountSession.AuthException same){check(same==error);check(removed[0]==0);}
        }
        int[] removed={0};AccountSession.forgetOnlyRevokedRefresh(revoked,()->removed[0]++);check(removed[0]==1);
        // Full chain stops at the denied login endpoint; entitlement/profile are untouched.
        AuthReference.Time time=new AuthReference.Time();AuthReference.Wire wire=AuthReference.chain(time);
        java.util.List<AuthReference.Step> steps=new ArrayList<>(wire.steps);steps.set(4,new AuthReference.Step(AccountSession.MINECRAFT,403,Map.of("error","Forbidden"),0));wire.steps.clear();wire.steps.addAll(steps);
        try{AccountSession.authorize(AccountSession.Settings.publicClient(AuthReference.CLIENT),new AuthReference.View(),wire,time);throw new AssertionError("Denied service yielded identity");}
        catch(AccountSession.AuthException failure){check(failure.failure==AccountSession.Failure.MINECRAFT_SERVICE_FORBIDDEN);check(wire.calls==5);check(wire.steps.size()==2);}
        System.out.println("AUTH_FAILURE_PC_PASS checks="+checks+" generic403Distinct=true approvalNotClaimed=true ownershipNotQueried=true savedCredentialPreserved=true onlyInvalidGrantForgets=true responseAndRequestWiped=true liveRequests=false physicalPs4=false");
    }
}
