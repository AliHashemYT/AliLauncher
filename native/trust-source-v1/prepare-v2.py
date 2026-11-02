"""Preserve a rejected LF-only pin check; verify canonical raw Git blobs first."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent

def binding(path):
    path=Path(path).resolve();raw=path.read_bytes();return dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

original=HERE/'build.py';target=HERE/'build-v2.py';failure=ROOT/'artifacts/trust-source-pin-normalization-failed-v1.json'
assert not target.exists() and not failure.exists()
failure.write_text(json.dumps(dict(schema=1,status='lf_only_pin_check_rejected_canonical_crlf_certificate_sources',
    recipe=binding(original),sourceFilesModified=False,trustStoreGenerated=False,consoleTested=False,
    scope='Initial recipe normalized CRLF before hashing, but certificate files have canonical CRLF Git blobs. The revised recipe first requires exact raw Git-blob identity, then permits only LF checkout normalization matching that same pinned blob. No source pin is skipped.'),indent=2)+'\n')
text=original.read_text();old="        raw=path.read_bytes().replace(b'\\r\\n',b'\\n');assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\\0'+raw).hexdigest()==blobs[path.relative_to(SOURCE).as_posix()];return bind(path)"
assert text.count(old)==1
new='''        raw=path.read_bytes();expected=blobs[path.relative_to(SOURCE).as_posix()]
        def git_blob(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\\0'+data).hexdigest()
        mode='raw'
        if git_blob(raw)!=expected:
            assert git_blob(raw.replace(b'\\r\\n',b'\\n'))==expected,str(path);mode='LF_checkout_normalization'
        source_blob_checks.append(dict(path=str(path),pinnedGitBlob=expected,mode=mode));return bind(path)'''
text=text.replace(old,new).replace('inputs={};commands=[]','inputs={};commands=[];source_blob_checks=[]')
text=text.replace("Path('D:/PS4-Java-Builds/java-trust-source-v1')","Path('D:/PS4-Java-Builds/java-trust-source-v2')")
anchor="    bind(__file__);bind(HERE/'TrustStoreAudit.java')";assert text.count(anchor)==1
text=text.replace(anchor,"    bind(HERE/'build.py');bind(ROOT/'artifacts/trust-source-pin-normalization-failed-v1.json')\n"+anchor)
anchor='independentlyGeneratedStoresIdentical=True,audit=audit';assert text.count(anchor)==1
text=text.replace(anchor,'independentlyGeneratedStoresIdentical=True,sourceGitBlobChecks=source_blob_checks,allSourcePinsVerified=True,audit=audit')
target.write_text(text);print(str(target))
