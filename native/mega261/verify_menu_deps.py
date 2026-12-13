"""AliLauncher by AliHashemYT. Predict NoClassDefFoundError before the PS4 does.

Every JDK class named in the constant pool of Minecraft's own client.jar must exist in the
packaged Java 25 image, apart from an explicit, reasoned allow-list: the dedicated-server Swing
console (never constructed by the client) and JSR-305 annotations (absent annotations are
ignored by the VM). Libraries are reported, and gated where they are on the client route."""
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'launcher-v251'))
from common import ROOT, bind, output, report, run

JDK = re.compile(r'^(java|javax|jdk|sun|com/sun)/')
ALLOWED_CLIENT_SOURCES = re.compile(r'^net/minecraft/server/gui/|^net/minecraft/server/Main(\$|\.class$)'
                                    # JvmProfiler only selects JfrProfiler when the jdk.jfr module exists;
                                    # verify() asserts that module is absent, so the NoOp profiler is used.
                                    r'|^net/minecraft/util/profiling/jfr/')
ANNOTATIONS = re.compile(r'^javax/annotation/')
# Library classes reached by the client route whose JDK references must also resolve.
GATED_LIBRARY_PREFIXES = ('com/ibm/icu/text/','com/ibm/icu/impl/','com/mojang/authlib/','io/netty/channel/',
                          'org/apache/logging/log4j/core/config/','org/apache/logging/log4j/core/layout/')

# javac annotation processors shipped inside Log4j; javac loads them, the game never does.
BUILD_TIME_ONLY = ('org/apache/logging/log4j/core/config/plugins/processor/',)


def class_refs(data):
    count = struct.unpack('>H',data[8:10])[0]; i=10; k=1; utf={}; classes=[]; types=[]
    while k < count:
        tag = data[i]
        if tag == 1:
            n = struct.unpack('>H',data[i+1:i+3])[0]; utf[k] = data[i+3:i+3+n].decode('utf8','replace'); i += 3+n
        elif tag in (3,4): i += 5
        elif tag in (5,6): i += 9; k += 1
        elif tag == 7: classes.append(struct.unpack('>H',data[i+1:i+3])[0]); i += 3
        elif tag in (8,16,19,20): i += 3
        elif tag == 12: types.append(struct.unpack('>H',data[i+3:i+5])[0]); i += 5
        elif tag in (9,10,11,17,18): i += 5
        elif tag == 15: i += 4
        else: raise ValueError(tag)
        k += 1
    refs = set()
    for c in classes:
        s = utf[c].lstrip('[')
        refs.add(s[1:-1] if s.startswith('L') and s.endswith(';') else s)
    for t in types:
        refs.update(re.findall(r'L([A-Za-z0-9_/$]+);',utf[t]))
    return refs


def verify(stage):
    game = json.loads((ROOT/'artifacts/minecraft263-game261.json').read_text())
    desktop = json.loads((ROOT/'artifacts/desktop257.json').read_text())
    image = stage/'jre25/lib/modules'
    assert bind(image)['sha256']==desktop['image']['sha256']==game['preflight'][0]['file']['sha256']
    out = output('menu-deps261')
    tool = ROOT/'.deps/jdk25-host/jdk-25.0.1+8/bin/jimage.exe'
    result = run([tool,'list',image],out,'list-packaged-image')
    available = {w[:-6] for w in Path(result['log']['path']).read_text(encoding='utf8').split() if w.endswith('.class')}
    assert not any(w.startswith('jdk/jfr/') for w in available), 'jdk.jfr present: JfrProfiler would activate'
    blocking, tolerated, libraries = {}, {}, {}
    for row in game['preflight']:
        jar = Path(row['file']['path'])
        if jar.suffix != '.jar': continue
        assert bind(jar)==row['file']
        client = jar.name == 'client.jar'
        with zipfile.ZipFile(jar) as z:
            for entry in z.namelist():
                if not entry.endswith('.class') or entry.startswith('META-INF/'): continue
                missing = {r for r in class_refs(z.read(entry)) if JDK.match(r) and r not in available and not r.startswith('com/sun/jna/')}
                if not missing: continue
                for ref in missing:
                    key = f'{jar.name}:{ref}'
                    if ANNOTATIONS.match(ref): tolerated.setdefault(key,[]).append(entry)
                    elif client and ALLOWED_CLIENT_SOURCES.match(entry): tolerated.setdefault(key,[]).append(entry)
                    elif entry.startswith(BUILD_TIME_ONLY): libraries.setdefault(key,[]).append(entry)
                    elif client or entry.startswith(GATED_LIBRARY_PREFIXES): blocking.setdefault(key,[]).append(entry)
                    else: libraries.setdefault(key,[]).append(entry)
    if blocking:
        raise RuntimeError('Client-route classes reference JDK types absent from the image: '+
                           json.dumps({k:sorted(v)[:4] for k,v in sorted(blocking.items())},indent=1))
    report('menu-deps261.json',dict(imageSha256=desktop['image']['sha256'],blocking={},
           toleratedClientOrAnnotation=sorted(tolerated),unreachedLibraryReferences=sorted(libraries),hostOnly=True))
    print(f'0 blocking; {len(tolerated)} tolerated; {len(libraries)} library-only references recorded')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
