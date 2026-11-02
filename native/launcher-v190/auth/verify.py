from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def bind(p):
 p=Path(p).resolve();return dict(path=str(p),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
 out=Path('H:/PS4-Java-Builds/native-launcher-auth-1.86')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 env=dict(os.environ)
 for k in ['_JAVA_OPTIONS','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH']:env.pop(k,None)
 sources=[ROOT/'native/launcher-v186/services/Json.java',*HERE.glob('*.java')];commands=[]
 def run(c,label):
  c=list(map(str,c));r=subprocess.run(c,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120);p=out/(label+'.log');p.write_text(r.stdout+r.stderr);commands.append(dict(command=c,exitCode=r.returncode,log=bind(p)));print(label,r.returncode,flush=True);assert not r.returncode,p.read_text()
 run([JDK/'javac.exe','--release','17','-d',out/'classes',*sources],'compile-exact-auth')
 run([JDK/'java.exe','-Xverify:all','-cp',out/'classes','org.ps4java.auth.AuthReference',out/'state'],'execute-auth-fixtures')
 image=json.loads((ROOT/'artifacts/java-minecraft-world-image-v3.json').read_text())
 run([JDK/'javac.exe','--system','none','--module-path',Path(image['outputDirectory'])/'jmods','-d',out/'image-classes',*[p for p in sources if p.name!='AuthReference.java']],'compile-against-native-Java-image')
 target=ROOT/'artifacts/native-launcher-auth-reference-1.86-v3.json';assert not target.exists()
 result=dict(schema=1,status='PC_verified_auth_protocol_encrypted_vault_refresh_override_native_image_compile_physical_PS4_pending',outputDirectory=str(out),commands=commands,sources=[bind(p)for p in sources]+[bind(__file__)]+[bind(p)for p in (HERE/'qrcodegen').glob('*')]+[bind(HERE/'native_ui.cpp')],publicClientRegistrationConfigured=False,physicalPS4Authentication=False,liveMicrosoftRequests=False,realCredentialsWrittenToDisk=False,syntheticEncryptedVaultFixture=True,credentialsCrossLoadExec=False,explicitDemoFallbackOnly=True,ownershipBeforeRemovingDemo=True,defaultTlsAndHostnameValidation=True,encryptedRefreshStorage='AES-256-GCM; PBKDF2-HMAC-SHA256 600000; random 16-byte salt and 12-byte nonce; user passphrase; no OS keystore claim',privateOverrideRequiresExplicitNativeConfirmation=True,qrPayload='verification_uri only; visible user_code entered separately',qrUpstreamCommit=(HERE/'qrcodegen/COMMIT.txt').read_text().strip())
 target.write_text(json.dumps(result,indent=2)+'\n');print(target)
if __name__=='__main__':main()
