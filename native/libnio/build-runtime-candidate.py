"""Derive an isolated NIO-enabled Zero candidate from verified 1.29 inputs.

Never replaces the current runtime report or deploys a package. Only registry,
static table and the independently built metadata archive differ.
"""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('nio_console_recorder', ROOT/'scripts/record-zero-bootstrap-console.py')
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

def ar_members(path):
    """Read GNU/LLVM ar member bytes, excluding its generated symbol index."""
    raw = Path(path).read_bytes()
    r.require(raw[:8] == b'!<arch>\n', 'Invalid archive magic')
    offset = 8; names = b''; members = {}
    while offset < len(raw):
        head = raw[offset:offset+60]
        r.require(len(head) == 60 and head[58:60] == b'`\n', 'Invalid archive header')
        size = int(head[48:58]); label = head[:16].decode('ascii').strip()
        body = raw[offset+60:offset+60+size]
        r.require(len(body) == size, 'Truncated archive')
        offset += 60 + size + (size & 1)
        if label == '//': names = body; continue
        if label in ('/', '/SYM64/'): continue
        if label.startswith('#1/'):
            length = int(label[3:]); name = body[:length].rstrip(b'\0').decode(); body = body[length:]
        elif label.startswith('/'):
            start = int(label[1:]); stop = names.index(b'/\n', start); name = names[start:stop].decode()
        else: name = label.rstrip('/')
        r.require(name not in members, 'Duplicate archive member: '+name)
        members[name] = hashlib.sha256(body).hexdigest()
    r.require(offset == len(raw), 'Unexpected archive trailing bytes')
    return members

def main():
    saved_path = ROOT/'artifacts/openjdk-zero-bootstrap-console-1.29.json'
    saved = r.read_json(saved_path)
    review = saved['successProvenance']
    _, rebuilt = r.build_receipts(saved['sourceDirectory'], saved['deliveryReceipt'],
        saved['preservationIndex'], saved['preservationIndexSha256'], review, '1.29',
        run_history_directory=saved['runHistoryEvidence']['sourceDirectory'])
    r.require(r.same_json(saved, rebuilt), 'Hardware prerequisite no longer binds')
    history = r.HistoricalInputs(saved['preservationIndex'], saved['preservationIndexSha256'],
        saved['buildEvidence'], saved['packageSha256'], '1.29')
    build = r.read_json(history.verify(saved['buildEvidence'], saved['buildEvidenceSha256']))
    baseline = build['zeroBuild']
    nio = r.read_json(history.verify(build['nioMetadataInputs']['targetBuild']['path'],
                                    build['nioMetadataInputs']['targetBuild']['sha256']))
    out = Path('D:/PS4-Java-Builds/zero-nio-candidate')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False); inputs = {}; commands = []
    def bind(path, expected=None):
        path = Path(path).resolve(); digest = r.digest(path)
        r.require(expected is None or digest == expected, 'Changed candidate input: '+str(path))
        row = {'path':str(path), 'sha256':digest}; inputs[str(path)] = row; return row
    def run(command, name):
        command = list(map(str, command)); bind(command[0])
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        log = out/(name+'.log'); log.write_text(result.stdout+result.stderr)
        commands.append({'command':command, 'exitCode':result.returncode, 'log':str(log)})
        r.require(result.returncode == 0, 'Candidate build failed: '+str(log))
        return result.stdout
    bind(__file__); bind(saved_path); bind(saved['preservationIndex'], saved['preservationIndexSha256'])
    bind(saved['buildEvidence'], saved['buildEvidenceSha256'])
    bind(build['nioMetadataInputs']['targetBuild']['path'], build['nioMetadataInputs']['targetBuild']['sha256'])
    for row in baseline['inputs']: bind(row['path'], row['sha256'])
    for row in nio['inputs']: bind(row['path'], row['sha256'])
    base_registry = baseline['builtinRegistry']; table = baseline['builtinTable']
    for key in ('source','object'): bind(base_registry[key], base_registry[key+'Sha256'])
    for key in ('source','object'): bind(table[key], table[key+'Sha256'])
    bind(baseline['hotspotArchive']['path'], baseline['hotspotArchive']['sha256'])
    bind(nio['archive']['path'], nio['archive']['sha256'])
    original = Path(base_registry['source']).read_text()
    gate = ' && strcmp(name, "JNI_OnLoad_zip")'
    r.require(original.count(gate) == 1, 'Unexpected registry whitelist')
    registry = out/'zero-builtin-registry.cpp'
    registry.write_text(original.replace(gate, gate+' && strcmp(name, "JNI_OnLoad_nio")'))
    registry_object = out/'zero-builtin-registry.o'
    registry_command = next(row['command'] for row in baseline['commands']
        if '-o' in row['command'] and row['command'][row['command'].index('-o')+1] == base_registry['object'])
    registry_command = list(registry_command)
    registry_command[registry_command.index('-c')+1] = str(registry)
    registry_command[registry_command.index('-o')+1] = str(registry_object)
    run(registry_command, 'compile-registry')
    old_table = Path(table['source']).read_text()
    prefix, entries = old_table.split('static const Ps4jvmBuiltinSymbol table[] = {\n', 1)
    rows, suffix = entries.split('};\n', 1)
    names = dict(re.findall(r'\{"([^"\n]+)", ([^\n]+)\},', rows))
    r.require(set(names) == set(table['symbols']) and len(names) == 246, 'Baseline table differs')
    new_symbols = nio['requiredLinkedSymbols']
    r.require(len(new_symbols) == 5 and not set(new_symbols)&set(names), 'Unexpected NIO symbol additions')
    generated_header = nio['generatedHeader']
    r.require(Path(generated_header['path']).name == 'sun_nio_fs_UnixNativeDispatcher.h', 'Unexpected metadata JNI header')
    bind(generated_header['path'], generated_header['sha256'])
    prefix += '#include "sun_nio_fs_UnixNativeDispatcher.h"\nextern "C" JNIEXPORT jint JNICALL JNI_OnLoad_nio(JavaVM*, void*);\n'
    for name in new_symbols: names[name] = 'reinterpret_cast<Ps4jvmBuiltinFunction>(&'+name+')'
    table_source = out/'zero-builtin-table.cpp'; table_object = out/'zero-builtin-table.o'
    table_source.write_text(prefix+'static const Ps4jvmBuiltinSymbol table[] = {\n'+
        ''.join('  {"'+name+'", '+names[name]+'},\n' for name in sorted(names))+'};\n'+suffix)
    command = list(table['compileCommand'])
    command[command.index('-c')+1] = str(table_source); command[command.index('-o')+1] = str(table_object)
    command[1:1] = ['-I', str(Path(generated_header['path']).parent)]
    run(command, 'compile-table')
    archive = out/'libhotspot-zero-nio.a'; shutil.copyfile(baseline['hotspotArchive']['path'], archive)
    before = ar_members(archive); member = Path(base_registry['object']).name
    r.require(member in before and before[member] == base_registry['objectSha256'], 'Registry archive member differs')
    llvm = ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
    run([llvm/'llvm-ar.exe','r',archive,registry_object], 'replace-private-registry')
    after = ar_members(archive)
    r.require(set(before) == set(after) and all(before[key] == after[key] for key in before if key != member)
              and after[member] == r.digest(registry_object), 'Private archive changed unrelated VM members')
    candidate = out/'libjvm-zero-nio-candidate.so'
    link = list(baseline['strictLink']['command'])
    for old,new in ((baseline['hotspotArchive']['path'],archive), (table['object'],table_object),
                    (baseline['candidate']['path'],candidate)):
        r.require(str(old) in link, 'Missing original strict-link argument'); link[link.index(str(old))] = str(new)
    link[link.index('-o'):link.index('-o')] = [nio['archive']['path']]
    for argument in link[1:]:
        if Path(argument).is_file() and Path(argument).resolve() not in (archive.resolve(), table_object.resolve()):bind(argument)
    run(link, 'strict-link')
    defined = run([llvm/'llvm-nm.exe','--extern-only','--defined-only',candidate], 'audit-symbols')
    actual = {line.split()[-1] for line in defined.splitlines() if line.split()}
    r.require(set(new_symbols+baseline['requiredLinkedSymbols']) <= actual, 'Required runtime/NIO symbol missing')
    for row in list(inputs.values()):bind(row['path'],row['sha256'])
    report = {'schema':1,'status':'compiled_and_strict_linked','sourceCommit':baseline['sourceCommit'],
        'directory':str(out),'baselineConsoleReceipt':bind(saved_path),'baselineRuntimeCandidate':baseline['candidate'],
        'inputs':list(inputs.values()),'commands':commands,'candidate':bind(candidate),
        'registrySource':bind(registry),'registryObject':bind(registry_object),
        'tableSource':bind(table_source),'tableObject':bind(table_object),'hotspotArchive':bind(archive),
        'preservedVmMembers':len(before)-1,'preservedVmMemberHashes':{key:before[key] for key in before if key!=member},
        'baselineBindingsPreserved':246,'staticBindings':251,'addedBindings':new_symbols,
        'nioArchive':nio['archive'],'generatedMetadataHeader':generated_header,
        'requiredMetadataJvmOptions':['-Dsun.nio.fs.chdirAllowed=true','-Duser.dir=/app0/runtime'],
        'consoleTested':False,'jniVmCreated':False,'targetJniExecuted':False,'javaNioMetadataVerified':False,
        'javaJarClasspathVerified':False,'nativePlay':False,
        'scope':'Separate strict-linked candidate. 246 baseline bindings and unrelated VM members preserved; four metadata JNI exports plus NIO static hook added. No console execution or Java NIO provider success claimed.'}
    (out/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
    report_path = ROOT/'artifacts/openjdk-zero-nio-candidate.json'
    r.require(not report_path.exists(), 'Candidate report already exists; preserve earlier candidate first')
    report_path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'bindings':251,'preservedVmMembers':len(before)-1,'report':str(report_path)}))

if __name__=='__main__':main()
