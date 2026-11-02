// AliLauncher — created and maintained by AliHashemYT. Private-personal recovery.
package org.ps4java.auth;

import org.ps4java.services.Json;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.time.Instant;
import java.util.*;
import javax.net.ssl.*;
import java.security.GeneralSecurityException;

/**
 * Launcher-owned authentication. Refresh credentials remain in its memory or encrypted vault;
 * only a short-lived Minecraft capability crosses the kernel shared-memory boundary.
 */
public final class AccountSession {
    private AccountSession() {}
    private static Settings refreshSettings;
    private static char[] memoryRefresh;
    private static boolean platformRemember;
    private static void retainRefresh(Settings settings,char[] next){clearMemoryRefresh();refreshSettings=settings;memoryRefresh=next.clone();}
    static void clearMemoryRefresh(){if(memoryRefresh!=null)Arrays.fill(memoryRefresh,'\0');memoryRefresh=null;refreshSettings=null;}
    static boolean canRefresh(){return memoryRefresh!=null&&refreshSettings!=null;}
    static LaunchIdentity refreshLauncher(Ui ui)throws AuthException {
        if(!canRefresh())throw new AuthException(Failure.TOKEN_EXPIRED);
        Settings settings=refreshSettings;char[] current=memoryRefresh.clone();
        try{return refresh(settings,ui,new Https(),SYSTEM,current,next->{try{retainRefresh(settings,next);if(platformRemember)savePlatform(settings,next,ui);}finally{Arrays.fill(next,'\0');}});}
        catch(AuthException e){throw e;}catch(Exception e){throw new AuthException(Failure.NETWORK_OR_TLS);}
        finally{Arrays.fill(current,'\0');}
    }
    static final String DEVICE="https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode";
    static final String TOKEN="https://login.microsoftonline.com/consumers/oauth2/v2.0/token";
    static final String XBOX="https://user.auth.xboxlive.com/user/authenticate";
    static final String XSTS="https://xsts.auth.xboxlive.com/xsts/authorize";
    static final String MINECRAFT="https://api.minecraftservices.com/authentication/login_with_xbox";
    static final String OWNERSHIP="https://api.minecraftservices.com/entitlements/mcstore";
    static final String PROFILE="https://api.minecraftservices.com/minecraft/profile";
    static final Set<String> ENDPOINTS=Collections.unmodifiableSet(new HashSet<>(Arrays.asList(DEVICE,TOKEN,XBOX,XSTS,MINECRAFT,OWNERSHIP,PROFILE)));
    static final Set<String> HOSTS=Collections.unmodifiableSet(new HashSet<>(Arrays.asList("login.microsoftonline.com","user.auth.xboxlive.com","xsts.auth.xboxlive.com","api.minecraftservices.com")));
    public enum Failure {
        REGISTRATION_REQUIRED,REGISTRATION_REJECTED,CANCELLED,DEVICE_EXPIRED,DECLINED,
        NETWORK_OR_TLS,INVALID_RESPONSE,XBOX_ACCOUNT_REQUIRED,XBOX_AUTHORIZATION,MINECRAFT_SERVICE_FORBIDDEN,REFRESH_REVOKED,
        IDENTITY_MISMATCH,NO_JAVA_ENTITLEMENT,PROFILE_REQUIRED,TOKEN_EXPIRED,AUTHORIZATION_FAILED,VAULT_LOCKED,VAULT_UNAVAILABLE
    }
    public static final class AuthException extends IOException {
        public final Failure failure;
        AuthException(Failure failure){super(message(failure));this.failure=failure;}
        AuthException(Failure failure,String host,int http,String reason){super(message(failure)+" Host: "+host+"; HTTP: "+http+"; reason: "+reason);this.failure=failure;}
        // No remote response text or nested transport exception may reach game logs.
        @Override public String toString(){return "OrbisCraft authentication: "+failure+" ("+getMessage()+")";}
    }
    static String message(Failure f){
        switch(f){
        case REGISTRATION_REQUIRED:return "Configure a Microsoft public-client registration in Account. Licensed play also requires Minecraft API access.";
        case REGISTRATION_REJECTED:return "The Microsoft application registration or Minecraft API access was rejected. No ownership has been verified.";
        case MINECRAFT_SERVICE_FORBIDDEN:return "Microsoft and Xbox sign-in succeeded. Minecraft Services denied this request (403). AppID approval may be pending, or another server policy rejected it. Ownership was not checked. Saved credentials are preserved.";
        case REFRESH_REVOKED:return "Microsoft rejected the saved refresh grant. Sign in again; no game was started.";
        case CANCELLED:return "Sign-in cancelled. No licensed game was started.";
        case DEVICE_EXPIRED:return "The sign-in code expired. Start sign-in again.";
        case DECLINED:return "Microsoft sign-in was declined.";
        case NETWORK_OR_TLS:return "Secure account connection failed. Certificate validation remains enabled.";
        case XBOX_ACCOUNT_REQUIRED:return "The Microsoft account needs an eligible Xbox profile.";
        case XBOX_AUTHORIZATION:return "Xbox authorization failed. Check account, age and family permissions.";
        case IDENTITY_MISMATCH:return "Xbox account identity did not match its authorization response.";
        case NO_JAVA_ENTITLEMENT:return "Minecraft Services did not confirm a Java Edition entitlement.";
        case PROFILE_REQUIRED:return "The account has no valid Minecraft Java profile.";
        case TOKEN_EXPIRED:return "The account session expired before game launch. Sign in again.";
        case VAULT_LOCKED:return "The encrypted account vault could not be unlocked or verified. No stored session was used.";
        case VAULT_UNAVAILABLE:return "Encrypted account storage is unavailable. Select memory-only sign-in explicitly.";
        default:return "The account service returned an invalid or unsuccessful response.";
        }
    }
    interface SavedCredential {void forget()throws IOException;}
    static void forgetOnlyRevokedRefresh(AuthException rejected,SavedCredential saved)throws IOException {
        // Minecraft approval/server-policy failures do not revoke the Microsoft
        // refresh credential. Only an explicit invalid_grant can discard it.
        if(rejected.failure!=Failure.REFRESH_REVOKED)throw rejected;
        saved.forget();
    }
    public interface Ui {
        /** Safe values only; user code is intended for local display, never file logging. */
        void display(String userCode,String verificationUri,String message);
        /** Called at least every100ms while waiting between polls. */
        boolean pollCancel();
        default void stage(String text) {}
        default void storageStatus(String text){stage(text);}
        /** The selected registration must be disclosed by the native UI before Microsoft consent. */
        default boolean confirmRegistration(String name,String id,boolean thirdParty){return !thirdParty;}
        /** Existing vault: 0 refresh, 1 memory-only device sign-in, 2 local sign-out; new: 0 memory-only, 1 encrypted remember, 2 cancel. */
        default int sessionChoice(boolean existingVault,boolean cryptoAvailable){return existingVault?1:0;}
        /** Local vault password, never the user's Microsoft password. null cancels. */
        default char[] vaultPassword(boolean creating){return null;}
    }
    public static final class Settings {
        static final Path PRIVATE_CAPABILITY=Path.of("/app0/launcher/private-personal.ini");
        public final String publicClientId,applicationName,provider,thirdPartyClientId,thirdPartyApplicationName;
        public final boolean privateDevelopment,privatePersonal;
        private Settings(String id,String name,boolean development,String selected,String otherId,String otherName){this(id,name,development,selected,otherId,otherName,false);}
        private Settings(String id,String name,boolean development,String selected,String otherId,String otherName,boolean personal){publicClientId=id;applicationName=name;privateDevelopment=development;provider=selected;thirdPartyClientId=otherId;thirdPartyApplicationName=otherName;privatePersonal=personal;}
        public static Settings missing(){return new Settings("","",false,"own","","");}
        static String guid(String id)throws AuthException{
            if(id==null||!id.matches("[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")||id.equals("00000000-0000-0000-0000-000000000000"))throw new AuthException(Failure.REGISTRATION_REQUIRED);
            return id.toLowerCase(Locale.ROOT);
        }
        public static Settings publicClient(String id)throws AuthException{
            return new Settings(guid(id),"Own Microsoft registration",false,"own","","");
        }
        public String selectedClientId(){return provider.equals("override")?thirdPartyClientId:publicClientId;}
        public String selectedApplicationName(){return provider.equals("override")?thirdPartyApplicationName:applicationName;}
        public boolean thirdParty(){return provider.equals("override");}
        static String name(String value)throws IOException{if(value.length()>96||!value.matches("[ -~]*")||!value.equals(value.trim()))throw new IOException("Invalid registered application name");return value;}
        /** Strict nonsecret schema. No passwords, tokens or device identifiers are accepted. */
        public static Settings read(Path file)throws IOException{
            return readWithPrivateCapability(file,PRIVATE_CAPABILITY);
        }
        // Only the package's fixed /app0 capability can enable this in production.
        // This package-private seam permits host fixtures outside any user data.
        static Settings readWithPrivateCapability(Path file,Path capability)throws IOException{
            Settings personal=privatePersonal(capability);if(personal!=null)return personal;
            Settings selected=readFile(file);
            Path policy=Path.of(System.getProperty("alilauncher.registrationPolicy","/app0/launcher/registration-policy.json"));
            boolean blocked=selected.thirdParty();
            if(Files.exists(policy,LinkOption.NOFOLLOW_LINKS)){
                if(Files.isSymbolicLink(policy)||!Files.isRegularFile(policy,LinkOption.NOFOLLOW_LINKS)||Files.size(policy)>16384)throw new IOException("Unsafe registration policy");
                Map<String,Object> rules=Json.object(Json.parse(Files.readString(policy,StandardCharsets.UTF_8)));
                for(Object entry:Json.array(rules.get("thirdPartyRegistrations"))){Map<String,Object> row=Json.object(entry);
                    if(selected.selectedClientId().equalsIgnoreCase(Json.text(row,"clientId","")))blocked=!Json.flag(row,"enabled",false)||!Json.flag(row,"aliLauncherPermissionVerified",false);
                }
            }
            if(!blocked)return selected;
            Path defaults=Path.of(System.getProperty("alilauncher.accountDefaults","/app0/launcher/account-default.ini"));
            if(Files.isRegularFile(defaults,LinkOption.NOFOLLOW_LINKS)){
                Settings own=readFile(defaults);
                if(!own.thirdParty()&&!own.selectedClientId().isEmpty())return own;
            }
            throw new IOException("Third-party Microsoft registration disabled; configure the AliLauncher registration. Existing account storage is preserved.");
        }
        static Settings privatePersonal(Path capability)throws IOException{
            if(!Files.exists(capability,LinkOption.NOFOLLOW_LINKS))return null;
            if(Files.isSymbolicLink(capability)||!Files.isRegularFile(capability,LinkOption.NOFOLLOW_LINKS)||Files.size(capability)>2048)
                throw new IOException("Unsafe private-personal package capability");
            Set<String> keys=Set.of("mode","nonDistributable","memoryOnly","storage","explicitlySelected","publicClientId","applicationName","privateDevelopment","provider","thirdPartyClientId","thirdPartyApplicationName","allowedClientId");
            Map<String,String> values=new HashMap<>();
            String text=Files.readString(capability,StandardCharsets.US_ASCII);
            for(String line:text.split("\\r?\\n")){
                if(line.isEmpty()||line.startsWith("#"))continue;
                int at=line.indexOf('=');if(at<1)throw new IOException("Invalid private-personal capability");
                String key=line.substring(0,at),value=line.substring(at+1);
                if(!keys.contains(key)||values.put(key,value)!=null)throw new IOException("Unknown or duplicate private-personal setting");
            }
            if(!values.keySet().equals(keys)||!values.get("mode").equals("private-personal")||!values.get("provider").equals("override")||
                !values.get("nonDistributable").equals("true")||!values.get("memoryOnly").equals("false")||!values.get("storage").equals("client-scoped-savedata")||
                !values.get("explicitlySelected").equals("true")||!values.get("privateDevelopment").equals("true"))
                throw new IOException("Private-personal capability is not explicit, client-scoped and non-distributable");
            String own=guid(values.get("publicClientId")),other=guid(values.get("thirdPartyClientId")),allowed=guid(values.get("allowedClientId"));
            String ownName=name(values.get("applicationName")),otherName=name(values.get("thirdPartyApplicationName"));
            if(!other.equals(allowed)||own.equals(other)||ownName.isEmpty()||otherName.isEmpty())throw new IOException("Private-personal registration mismatch");
            return new Settings(own,ownName,true,"override",other,otherName,true);
        }
        private static Settings readFile(Path file)throws IOException{
            if(!Files.exists(file,LinkOption.NOFOLLOW_LINKS)){
                // Immutable, explicitly selected package defaults. Existing user
                // configuration always wins; no account file or vault is replaced.
                file=Path.of(System.getProperty("alilauncher.accountDefaults","/app0/launcher/account-default.ini"));
                if(!Files.exists(file,LinkOption.NOFOLLOW_LINKS))return missing();
            }
            if(Files.isSymbolicLink(file)||!Files.isRegularFile(file,LinkOption.NOFOLLOW_LINKS)||Files.size(file)>2048)
                throw new IOException("Unsafe public sign-in configuration");
            String text=new String(Files.readAllBytes(file),StandardCharsets.UTF_8);Map<String,String> values=new HashMap<>();
            Set<String> keys=new HashSet<>(Arrays.asList("publicClientId","applicationName","privateDevelopment","provider","thirdPartyClientId","thirdPartyApplicationName"));
            for(String line:text.split("\\r?\\n")){
                if(line.isEmpty()||line.startsWith("#"))continue;
                int split=line.indexOf('=');if(split<1)throw new IOException("Invalid public sign-in configuration");String key=line.substring(0,split);
                if(!keys.contains(key)||values.put(key,line.substring(split+1))!=null)throw new IOException("Unknown or duplicate public sign-in setting");
            }
            String own=values.getOrDefault("publicClientId",""),other=values.getOrDefault("thirdPartyClientId",""),selected=values.getOrDefault("provider","own"),development=values.getOrDefault("privateDevelopment","false");
            if(!selected.equals("own")&&!selected.equals("override"))throw new IOException("Invalid sign-in provider");
            if(!development.equals("true")&&!development.equals("false"))throw new IOException("privateDevelopment must be true or false");
            if(!own.isEmpty())own=guid(own);if(!other.isEmpty())other=guid(other);
            String ownName=name(values.getOrDefault("applicationName","")),otherName=name(values.getOrDefault("thirdPartyApplicationName",""));
            if(selected.equals("override")&&(!development.equals("true")||other.isEmpty()||otherName.isEmpty()))throw new IOException("Private override requires privateDevelopment=true, a GUID and its actual registered application name");
            if(selected.equals("own")&&!own.isEmpty()&&ownName.isEmpty())throw new IOException("applicationName must match the registered application");
            return new Settings(own,ownName,development.equals("true"),selected,other,otherName);
        }
        @Override public String toString(){return selectedClientId().isEmpty()?"Microsoft registration missing":"Microsoft public-client registration configured";}
    }
    interface Clock {long nanos();long millis();void sleep(long millis)throws InterruptedException;}
    static final Clock SYSTEM=new Clock(){
        public long nanos(){return System.nanoTime();}public long millis(){return System.currentTimeMillis();}
        public void sleep(long ms)throws InterruptedException{Thread.sleep(ms);}
    };
    interface Transport {
        /** HTTP only. Production must use Https below; injected fixtures stay package-private. */
        Response call(String method,String endpoint,Map<String,String>headers,byte[]body)throws Exception;
    }
    static final class Response {
        final int status;final byte[]body;
        Response(int status,byte[]body){this.status=status;this.body=body;}
    }
    static URI allowed(String endpoint)throws AuthException{
        try{
            URI u=URI.create(endpoint);
            if(!ENDPOINTS.contains(endpoint)||!"https".equals(u.getScheme())||!HOSTS.contains(u.getHost())||
               u.getRawUserInfo()!=null||u.getRawQuery()!=null||u.getFragment()!=null||u.getPort()!=-1)
                throw new IllegalArgumentException();
            return u;
        }catch(IllegalArgumentException e){throw new AuthException(Failure.NETWORK_OR_TLS);}
    }
    /** JSSE trust roots plus TLS-level HTTPS hostname verification; redirects are rejected. */
    static final class Https implements Transport {
        final SSLSocketFactory factory;
        Https()throws GeneralSecurityException{
            try{org.ps4java.services.TrustedHttps.configure();}catch(GeneralSecurityException e){throw e;}catch(Exception e){throw new GeneralSecurityException("Packaged trust configuration unavailable");}
            factory=new EndpointFactory(SSLContext.getDefault().getSocketFactory());
        }
        public Response call(String method,String endpoint,Map<String,String>headers,byte[]body)throws Exception{
            allowed(endpoint);if(!method.equals("GET")&&!method.equals("POST"))throw new IOException("Authentication method");
            HttpsURLConnection c=(HttpsURLConnection)new URL(endpoint).openConnection();
            c.setSSLSocketFactory(factory);c.setInstanceFollowRedirects(false);c.setUseCaches(false);
            c.setConnectTimeout(15000);c.setReadTimeout(30000);c.setRequestMethod(method);
            c.setRequestProperty("User-Agent","OrbisCraft/2.27 (native PS4)");
            c.setRequestProperty("Accept","application/json");c.setRequestProperty("Accept-Encoding","identity");
            for(Map.Entry<String,String>header:headers.entrySet())c.setRequestProperty(header.getKey(),header.getValue());
            try{
                if(method.equals("POST")){c.setDoOutput(true);c.setFixedLengthStreamingMode(body.length);try(OutputStream out=c.getOutputStream()){out.write(body);}}
                int code=c.getResponseCode();if(code>=300&&code<400)throw new IOException("Account redirects rejected");
                String encoding=c.getContentEncoding();if(encoding!=null&&!encoding.isEmpty()&&!encoding.equalsIgnoreCase("identity"))throw new IOException("Account encoding rejected");
                InputStream raw=code>=400?c.getErrorStream():c.getInputStream();
                ByteArrayOutputStream bytes=new ByteArrayOutputStream();
                if(raw!=null)try(InputStream in=raw){byte[]buffer=new byte[8192];for(int n;(n=in.read(buffer))!=-1;){if(bytes.size()+n>1024*1024)throw new IOException("Account response limit");bytes.write(buffer,0,n);}Arrays.fill(buffer,(byte)0);}
                return new Response(code,bytes.toByteArray());
            }finally{c.disconnect();}
        }
    }
    static final class EndpointFactory extends SSLSocketFactory {
        final SSLSocketFactory delegate;EndpointFactory(SSLSocketFactory delegate){this.delegate=delegate;}
        java.net.Socket checked(java.net.Socket socket){if(socket instanceof SSLSocket){SSLSocket s=(SSLSocket)socket;SSLParameters p=s.getSSLParameters();p.setEndpointIdentificationAlgorithm("HTTPS");s.setSSLParameters(p);}return socket;}
        public String[]getDefaultCipherSuites(){return delegate.getDefaultCipherSuites();}
        public String[]getSupportedCipherSuites(){return delegate.getSupportedCipherSuites();}
        public java.net.Socket createSocket(java.net.Socket s,String h,int p,boolean a)throws IOException{return checked(delegate.createSocket(s,h,p,a));}
        public java.net.Socket createSocket(String h,int p)throws IOException{return checked(delegate.createSocket(h,p));}
        public java.net.Socket createSocket(String h,int p,java.net.InetAddress l,int lp)throws IOException{return checked(delegate.createSocket(h,p,l,lp));}
        public java.net.Socket createSocket(java.net.InetAddress h,int p)throws IOException{return checked(delegate.createSocket(h,p));}
        public java.net.Socket createSocket(java.net.InetAddress h,int p,java.net.InetAddress l,int lp)throws IOException{return checked(delegate.createSocket(h,p,l,lp));}
    }
    public static LaunchIdentity authorizeLauncher(Path publicConfig,Ui ui)throws IOException{
        Settings settings=Settings.read(publicConfig);
        if(settings.privatePersonal){
            try{return authorizePrivatePersonal(settings,ui,new Https(),SYSTEM);}
            catch(GeneralSecurityException error){throw new AuthException(Failure.NETWORK_OR_TLS);}
        }
        checkSettings(settings,ui);
        platformRemember=false;
        if(PlatformSession.enabled()){
            int code=PlatformSession.probe();
            if(code==0){
                platformRemember=true;char[] saved=null;
                try{saved=PlatformSession.restore(settings.selectedClientId());}
                catch(IOException badSave){ui.storageStatus("Saved account could not be read for this registration. QR sign-in required.");}
                try{
                    if(saved!=null){
                        try{return refresh(settings,ui,new Https(),SYSTEM,saved,next->{try{retainRefresh(settings,next);savePlatform(settings,next,ui);}finally{Arrays.fill(next,'\0');}});}
                        catch(AuthException rejected){
                            forgetOnlyRevokedRefresh(rejected,()->PlatformSession.forget());
                            ui.stage("Microsoft rejected the saved refresh grant. Sign in again.");
                        }
                    }
                    return authorize(settings,ui,new Https(),SYSTEM,next->{try{retainRefresh(settings,next);savePlatform(settings,next,ui);}finally{Arrays.fill(next,'\0');}});
                }catch(GeneralSecurityException e){throw new AuthException(Failure.NETWORK_OR_TLS);}
                finally{if(saved!=null)Arrays.fill(saved,'\0');}
            }
            ui.storageStatus(String.format(Locale.ROOT,"Automatic login unavailable: PS4 SaveData error 0x%08x. This sign-in stays in memory.",code));
        }
        Path vault=publicConfig.resolveSibling("account.vault");boolean existing=RefreshVault.exists(vault),supported=RefreshVault.supported();
        int choice=ui.sessionChoice(existing,supported);
        if(choice<0||choice>2)throw new AuthException(Failure.CANCELLED);
        if(existing&&choice==2){RefreshVault.delete(vault);ui.stage("Signed out locally. Stored refresh token deleted; Microsoft consent can be revoked on Microsoft's account page.");throw new AuthException(Failure.CANCELLED);}
        if(!existing&&choice==2)throw new AuthException(Failure.CANCELLED);
        boolean remember=existing?choice==0:choice==1;
        if(!remember){ui.stage("Memory-only session: no refresh token will be saved to disk.");try{return authorize(settings,ui,new Https(),SYSTEM,next->{retainRefresh(settings,next);Arrays.fill(next,'\0');});}catch(GeneralSecurityException e){throw new AuthException(Failure.NETWORK_OR_TLS);}}
        if(!supported)throw new AuthException(Failure.VAULT_UNAVAILABLE);
        char[] password=ui.vaultPassword(!existing);if(password==null)throw new AuthException(Failure.CANCELLED);
        char[] refreshed=null;
        try{
            if(password.length<12||password.length>128)throw new AuthException(Failure.VAULT_LOCKED);
            final char[][]next={null};LaunchIdentity identity;
            try{
                if(existing){refreshed=RefreshVault.read(vault,settings.selectedClientId(),password);identity=refresh(settings,ui,new Https(),SYSTEM,refreshed,value->next[0]=value);}
                else identity=authorize(settings,ui,new Https(),SYSTEM,value->next[0]=value);
                try{if(next[0]==null)throw new AuthException(Failure.VAULT_UNAVAILABLE);RefreshVault.write(vault,settings.selectedClientId(),password,next[0]);retainRefresh(settings,next[0]);ui.stage("Encrypted refresh token saved. The local vault password is required after a cold start.");return identity;}
                catch(IOException e){identity.close();throw e;}
            }finally{if(next[0]!=null)Arrays.fill(next[0],'\0');}
        }catch(AuthException e){throw e;}catch(GeneralSecurityException e){throw new AuthException(Failure.VAULT_UNAVAILABLE);}
        finally{Arrays.fill(password,'\0');if(refreshed!=null)Arrays.fill(refreshed,'\0');}
    }
    private static void savePlatform(Settings settings,char[]token,Ui ui){
        if(settings.privatePersonal){saveScoped(settings,token,ui,ClientSession.NATIVE);return;}
        try{if(!PlatformSession.enabled()){platformRemember=false;return;}PlatformSession.save(settings.selectedClientId(),token);ui.storageStatus("Account saved in PS4 encrypted SaveData. Later starts refresh automatically.");}
        catch(IOException storage){platformRemember=false;ui.storageStatus("PS4 account save failed. Current session works; next launch needs sign-in.");}
    }
    static void restoreRefreshForReturningLauncher(Path config){
        if(canRefresh())return;char[] token=null;
        try{Settings settings=Settings.read(config);
            if(settings.privatePersonal){
                if(ClientSession.NATIVE.probe(settings.selectedClientId())!=0)return;
                token=ClientSession.NATIVE.restore(settings.selectedClientId());
            }else{
                if(!PlatformSession.enabled()||PlatformSession.probe()!=0)return;
                token=PlatformSession.restore(settings.selectedClientId());
            }
            if(token!=null){retainRefresh(settings,token);platformRemember=true;}}
        catch(IOException unavailable){System.err.println("ACCOUNT_SAVED_REFRESH_RESTORE_UNAVAILABLE currentGameCapabilityRetained=true");}
        finally{if(token!=null)Arrays.fill(token,'\0');}
    }
    /** Restore only this registration's encrypted slot; never read legacy/global credentials. */
    static LaunchIdentity authorizePrivatePersonal(Settings settings,Ui ui,Transport transport,Clock clock)throws AuthException {
        return authorizePrivatePersonal(settings,ui,transport,clock,ClientSession.NATIVE);
    }
    static LaunchIdentity authorizePrivatePersonal(Settings settings,Ui ui,Transport transport,Clock clock,ClientSession.Store store)throws AuthException {
        if(settings==null||!settings.privatePersonal||!settings.privateDevelopment||!settings.thirdParty())throw new AuthException(Failure.REGISTRATION_REQUIRED);
        checkSettings(settings,ui);platformRemember=false;char[] saved=null;
        try {
            int probe=store.probe(settings.selectedClientId());
            if(probe!=0){
                ui.storageStatus(String.format(Locale.ROOT,"Remembered login unavailable: PS4 encrypted SaveData error 0x%08x. Current session will stay in memory; no plaintext fallback.",probe));
                return authorize(settings,ui,transport,clock,next->{try{retainRefresh(settings,next);}finally{Arrays.fill(next,'\0');}});
            }
            platformRemember=true;
            try{saved=store.restore(settings.selectedClientId());}
            catch(IOException damaged){throw new AuthException(Failure.VAULT_LOCKED);}
            RefreshSink sink=next->{try{retainRefresh(settings,next);saveScoped(settings,next,ui,store);}finally{Arrays.fill(next,'\0');}};
            if(saved!=null){
                try{return refresh(settings,ui,transport,clock,saved,sink);}
                catch(AuthException rejected){
                    if(rejected.failure!=Failure.REFRESH_REVOKED)throw rejected;
                    store.forget(settings.selectedClientId());clearMemoryRefresh();
                    ui.stage("Microsoft revoked this registration's saved grant. Sign in again; other accounts were preserved.");
                }
            }
            ui.storageStatus("Remember login uses a separate encrypted PS4 SaveData slot for this application registration.");
            return authorize(settings,ui,transport,clock,sink);
        } catch(AuthException error){throw error;}
        catch(IOException storage){throw new AuthException(Failure.VAULT_UNAVAILABLE);}
        finally{if(saved!=null)Arrays.fill(saved,'\0');}
    }
    private static void saveScoped(Settings settings,char[] token,Ui ui,ClientSession.Store store){
        try{store.save(settings.selectedClientId(),token);platformRemember=true;ui.storageStatus("Account saved in its separate PS4 encrypted SaveData slot. Later starts refresh automatically.");}
        catch(IOException storage){platformRemember=false;ui.storageStatus("PS4 account save failed. Current session stays in memory; next cold launch may need QR. Other accounts were preserved.");}
    }
    static void checkSettings(Settings settings,Ui ui)throws AuthException{
        if(settings==null||settings.selectedClientId().isEmpty())throw new AuthException(Failure.REGISTRATION_REQUIRED);
        if(ui==null)throw new AuthException(Failure.CANCELLED);
        if(!ui.confirmRegistration(settings.selectedApplicationName(),settings.selectedClientId(),settings.thirdParty()))throw new AuthException(Failure.CANCELLED);
    }
    public static LaunchIdentity authorize(Settings settings,Ui ui)throws AuthException{
        checkSettings(settings,ui);
        try{return authorize(settings,ui,new Https(),SYSTEM);}
        catch(AuthException e){throw e;}catch(Exception e){throw new AuthException(Failure.NETWORK_OR_TLS);}
    }
    static Map<String,Object> request(Transport transport,String method,String endpoint,Map<String,String>headers,byte[]body,Failure denied)throws AuthException{
        Response r=null;
        try{
            allowed(endpoint);r=transport.call(method,endpoint,headers,body);
            if(r.status==403&&endpoint.equals(MINECRAFT)){
                boolean invalidRegistration=false;
                try{Map<String,Object> error=Json.object(Json.parse(new String(r.body,StandardCharsets.UTF_8)));for(String field:Arrays.asList("errorMessage","message","error"))if(Json.text(error,field,"").equalsIgnoreCase("Invalid app registration"))invalidRegistration=true;}catch(IOException malformed){}
                throw new AuthException(invalidRegistration?Failure.REGISTRATION_REJECTED:Failure.MINECRAFT_SERVICE_FORBIDDEN,URI.create(endpoint).getHost(),403,invalidRegistration?"Invalid app registration; ownership was not checked":"minecraft_authorization_forbidden; ownership was not checked");
            }
            if(endpoint.equals(TOKEN)&&(r.status==400||r.status==401)){
                try{Map<String,Object> error=Json.object(Json.parse(new String(r.body,StandardCharsets.UTF_8)));
                    if(Json.text(error,"error","").equals("invalid_grant"))throw new AuthException(Failure.REFRESH_REVOKED,URI.create(endpoint).getHost(),r.status,"invalid_grant");
                }catch(IOException malformed){if(malformed instanceof AuthException)throw(AuthException)malformed;}
            }
            if(r.status<200||r.status>=300)throw new AuthException(denied,URI.create(endpoint).getHost(),r.status,"endpoint_rejected_request");
            try{return Json.object(Json.parse(new String(r.body,StandardCharsets.UTF_8)));}
            catch(IOException malformed){throw new AuthException(Failure.INVALID_RESPONSE,URI.create(endpoint).getHost(),r.status,"json_response_invalid");}
        }catch(AuthException e){throw e;}catch(Exception e){throw new AuthException(Failure.NETWORK_OR_TLS,URI.create(endpoint).getHost(),0,org.ps4java.services.TrustedHttps.reason(e));}
        finally{Arrays.fill(body,(byte)0);if(r!=null)Arrays.fill(r.body,(byte)0);}
    }
    static Map<String,String> headers(String content){Map<String,String>out=new LinkedHashMap<>();if(content!=null)out.put("Content-Type",content);return out;}
    static Map<String,Object> post(Transport t,String endpoint,Map<String,Object>body,Failure denied)throws AuthException{
        Map<String,String>h=headers("application/json");if(endpoint.equals(XBOX)||endpoint.equals(XSTS))h.put("x-xbl-contract-version","1");
        return request(t,"POST",endpoint,h,Json.encode(body).getBytes(StandardCharsets.UTF_8),denied);
    }
    static Map<String,Object> get(Transport t,String endpoint,String token,Failure denied)throws AuthException{
        Map<String,String>h=headers(null);h.put("Authorization","Bearer "+token);
        try{return request(t,"GET",endpoint,h,new byte[0],denied);}finally{h.clear();}
    }
    static String string(Map<String,Object>m,String key,int max)throws AuthException{
        try{String s=Json.text(m,key,"");if(s.isEmpty()||s.length()>max||s.indexOf('\0')>=0)throw new IOException();return s;}
        catch(IOException e){throw new AuthException(Failure.INVALID_RESPONSE);}
    }
    static long seconds(Map<String,Object>m,String key,long fallback,long maximum)throws AuthException{
        try{long n=Json.number(m,key,fallback);if(n<1||n>maximum)throw new IOException();return n;}
        catch(IOException e){throw new AuthException(Failure.INVALID_RESPONSE);}
    }
    static String form(String value){try{return URLEncoder.encode(value,"UTF-8");}catch(UnsupportedEncodingException impossible){throw new AssertionError();}}
    static void cancelled(Ui ui)throws AuthException{if(ui.pollCancel())throw new AuthException(Failure.CANCELLED);}
    static void waitUntil(long target,long expiry,Clock clock,Ui ui)throws AuthException{
        while(clock.nanos()<target){cancelled(ui);if(clock.nanos()>=expiry)throw new AuthException(Failure.DEVICE_EXPIRED);
            try{clock.sleep(Math.max(1,Math.min(100,(target-clock.nanos())/1000000)));}
            catch(InterruptedException e){Thread.currentThread().interrupt();throw new AuthException(Failure.CANCELLED);}
        }
        cancelled(ui);if(clock.nanos()>=expiry)throw new AuthException(Failure.DEVICE_EXPIRED);
    }
    static String userHash(Map<String,Object>reply)throws AuthException{
        try{List<Object>list=Json.array(Json.object(reply.get("DisplayClaims")).get("xui"));if(list.size()!=1)throw new IOException();
            String hash=string(Json.object(list.get(0)),"uhs",32);if(!hash.matches("[0-9]{1,32}"))throw new IOException();return hash;
        }catch(IOException e){if(e instanceof AuthException)throw(AuthException)e;throw new AuthException(Failure.INVALID_RESPONSE);}
    }
    static void notExpired(Map<String,Object>reply,Clock clock)throws AuthException{
        try{if(Instant.parse(string(reply,"NotAfter",64)).toEpochMilli()<=clock.millis())throw new AuthException(Failure.TOKEN_EXPIRED);}
        catch(AuthException e){throw e;}catch(Exception e){throw new AuthException(Failure.INVALID_RESPONSE);}
    }
    static LaunchIdentity authorize(Settings settings,Ui ui,Transport t,Clock clock)throws AuthException{
        return authorize(settings,ui,t,clock,null);
    }
    interface RefreshSink {void accept(char[]token);}
    static LaunchIdentity authorize(Settings settings,Ui ui,Transport t,Clock clock,RefreshSink sink)throws AuthException{
        if(settings==null||settings.selectedClientId().isEmpty())throw new AuthException(Failure.REGISTRATION_REQUIRED);
        if(ui==null)throw new AuthException(Failure.CANCELLED);cancelled(ui);
        Map<String,Object>device=request(t,"POST",DEVICE,headers("application/x-www-form-urlencoded"),
            ("client_id="+form(settings.selectedClientId())+"&scope="+form("XboxLive.signin offline_access")).getBytes(StandardCharsets.UTF_8),Failure.REGISTRATION_REJECTED);
        String deviceCode=string(device,"device_code",8192),userCode=string(device,"user_code",64);
        String uri=string(device,"verification_uri",256);
        if(!uri.equals("https://microsoft.com/devicelogin")&&!uri.equals("https://www.microsoft.com/link"))
            throw new AuthException(Failure.INVALID_RESPONSE);
        long interval=seconds(device,"interval",5,60),expires=seconds(device,"expires_in",900,1800);
        long deadline=clock.nanos()+expires*1000000000L,next=clock.nanos()+interval*1000000000L;
        // Never show an arbitrary server message; it may accidentally include device_code.
        ui.display(userCode,uri,"On another device, open this Microsoft address and enter the code. Cancel returns without signing in.");
        device.clear();String microsoft=null;char[]refreshToken=null;
        try{
            while(microsoft==null){
                waitUntil(next,deadline,clock,ui);
                byte[]body=("grant_type="+form("urn:ietf:params:oauth:grant-type:device_code")+"&client_id="+form(settings.selectedClientId())+"&device_code="+form(deviceCode)).getBytes(StandardCharsets.UTF_8);
                Response reply=null;Map<String,Object>r;
                try{
                    reply=t.call("POST",TOKEN,headers("application/x-www-form-urlencoded"),body);
                    if(reply.status==403)throw new AuthException(Failure.REGISTRATION_REJECTED,"login.microsoftonline.com",403,"token_endpoint_forbidden");
                    r=Json.object(Json.parse(new String(reply.body,StandardCharsets.UTF_8)));
                    if(reply.status>=200&&reply.status<300){
                        if(!"Bearer".equalsIgnoreCase(string(r,"token_type",32)))throw new AuthException(Failure.INVALID_RESPONSE);
                        seconds(r,"expires_in",0,86400);microsoft=string(r,"access_token",32768);if(sink!=null&&r.containsKey("refresh_token"))refreshToken=string(r,"refresh_token",32768).toCharArray();r.clear();break;
                    }
                    String error=Json.text(r,"error","");r.clear();
                    if(error.equals("authorization_pending")){}
                    else if(error.equals("slow_down"))interval=Math.min(120,interval+5);
                    else if(error.equals("access_denied")||error.equals("authorization_declined"))throw new AuthException(Failure.DECLINED);
                    else if(error.equals("expired_token"))throw new AuthException(Failure.DEVICE_EXPIRED);
                    else if(error.equals("invalid_client")||error.equals("unauthorized_client"))throw new AuthException(Failure.REGISTRATION_REJECTED,"login.microsoftonline.com",reply.status,error);
                    else throw new AuthException(Failure.AUTHORIZATION_FAILED,"login.microsoftonline.com",reply.status,error.equals("invalid_scope")||error.equals("unsupported_grant_type")?error:"oauth_request_rejected");
                    next=clock.nanos()+interval*1000000000L;
                }catch(AuthException e){throw e;}catch(java.net.SocketTimeoutException timeout){
                    interval=Math.min(120,interval*2);next=clock.nanos()+interval*1000000000L;
                }catch(Exception e){throw new AuthException(reply==null?Failure.NETWORK_OR_TLS:Failure.INVALID_RESPONSE,"login.microsoftonline.com",reply==null?0:reply.status,reply==null?org.ps4java.services.TrustedHttps.reason(e):"json_response_invalid");}
                finally{Arrays.fill(body,(byte)0);if(reply!=null)Arrays.fill(reply.body,(byte)0);}
            }
        }finally{deviceCode=null;userCode=null;}
        try{LaunchIdentity identity=minecraftIdentity(microsoft,ui,t,clock);if(sink!=null&&refreshToken!=null){sink.accept(refreshToken);refreshToken=null;}return identity;}
        finally{if(refreshToken!=null)Arrays.fill(refreshToken,'\0');}
    }
    static LaunchIdentity refresh(Settings settings,Ui ui,Transport t,Clock clock,char[]refresh,RefreshSink sink)throws AuthException{
        cancelled(ui);ui.stage("Refreshing the encrypted saved session");
        Map<String,Object>reply=request(t,"POST",TOKEN,headers("application/x-www-form-urlencoded"),
            ("grant_type=refresh_token&client_id="+form(settings.selectedClientId())+"&refresh_token="+form(new String(refresh))+"&scope="+form("XboxLive.signin offline_access")).getBytes(StandardCharsets.UTF_8),Failure.AUTHORIZATION_FAILED);
        char[]next=null;
        try{
            if(!"Bearer".equalsIgnoreCase(string(reply,"token_type",32)))throw new AuthException(Failure.INVALID_RESPONSE);seconds(reply,"expires_in",0,86400);
            String microsoft=string(reply,"access_token",32768);next=reply.containsKey("refresh_token")?string(reply,"refresh_token",32768).toCharArray():refresh.clone();reply.clear();
            LaunchIdentity identity=minecraftIdentity(microsoft,ui,t,clock);sink.accept(next);next=null;return identity;
        }finally{reply.clear();if(next!=null)Arrays.fill(next,'\0');}
    }
    static LaunchIdentity minecraftIdentity(String microsoft,Ui ui,Transport t,Clock clock)throws AuthException{
        cancelled(ui);ui.stage("Checking Xbox profile");
        Map<String,Object>xbox=post(t,XBOX,Json.map("Properties",Json.map("AuthMethod","RPS","SiteName","user.auth.xboxlive.com","RpsTicket","d="+microsoft),"RelyingParty","http://auth.xboxlive.com","TokenType","JWT"),Failure.XBOX_ACCOUNT_REQUIRED);
        ui.stage("Xbox Live authenticated");microsoft=null;String xboxToken=string(xbox,"Token",32768),hash=userHash(xbox);notExpired(xbox,clock);xbox.clear();
        cancelled(ui);ui.stage("Authorizing Minecraft");
        Map<String,Object>xsts=post(t,XSTS,Json.map("Properties",Json.map("SandboxId","RETAIL","UserTokens",Arrays.asList(xboxToken)),"RelyingParty","rp://api.minecraftservices.com/","TokenType","JWT"),Failure.XBOX_AUTHORIZATION);
        xboxToken=null;if(!hash.equals(userHash(xsts)))throw new AuthException(Failure.IDENTITY_MISMATCH);notExpired(xsts,clock);
        ui.stage("XSTS authenticated");String xstsToken=string(xsts,"Token",32768);xsts.clear();
        Map<String,Object>minecraft=post(t,MINECRAFT,Json.map("identityToken","XBL3.0 x="+hash+";"+xstsToken),Failure.REGISTRATION_REJECTED);xstsToken=null;hash=null;
        String access=string(minecraft,"access_token",32768);long tokenUntil=clock.nanos()+seconds(minecraft,"expires_in",0,86400)*1000000000L;minecraft.clear();
        ui.stage("Minecraft Services authenticated");cancelled(ui);ui.stage("Verifying Java Edition ownership");
        Map<String,Object>owned=get(t,OWNERSHIP,access,Failure.NO_JAVA_ENTITLEMENT);boolean entitlement=false;
        try{for(Object item:Json.array(owned.get("items"))){String name=Json.text(Json.object(item),"name","");if(name.equals("game_minecraft")||name.equals("product_minecraft"))entitlement=true;}}
        catch(IOException e){throw new AuthException(Failure.INVALID_RESPONSE);}finally{owned.clear();}
        if(!entitlement)throw new AuthException(Failure.NO_JAVA_ENTITLEMENT);
        cancelled(ui);Map<String,Object>profile=get(t,PROFILE,access,Failure.PROFILE_REQUIRED);
        String id=string(profile,"id",32),name=string(profile,"name",16);profile.clear();
        if(!id.matches("[a-fA-F0-9]{32}")||!name.matches("[a-zA-Z0-9_]{1,16}"))throw new AuthException(Failure.PROFILE_REQUIRED);
        if(clock.nanos()>=tokenUntil)throw new AuthException(Failure.TOKEN_EXPIRED);
        ui.stage("Java Edition ownership verified");
        return LaunchIdentity.verified(name,id.toLowerCase(Locale.ROOT),access,tokenUntil,clock);
    }
}
