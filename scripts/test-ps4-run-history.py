"""Exercise actual native run-history helpers and read-only FTP run selection on PC."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from ftplib import error_perm

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / 'native/ps4/main.cpp'
READER = ROOT / 'scripts/read-ps4-diagnostics.py'
CLANG = ROOT / '.deps/llvm-mingw-20250709-ucrt-x86_64/bin/clang++.exe'
text = NATIVE.read_text(encoding='utf-8')
start = text.index('// BEGIN_PS4JAVA_RUN_HISTORY') + len('// BEGIN_PS4JAVA_RUN_HISTORY')
helpers = text[start:text.index('// END_PS4JAVA_RUN_HISTORY', start)]
spec = importlib.util.spec_from_file_location('ps4_history_reader', READER)
reader = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(ROOT / 'scripts'))
spec.loader.exec_module(reader)
passed = []

PRELUDE = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <direct.h>
#include <io.h>
#include <windows.h>
#include <cassert>
#include <fstream>
#include <sstream>
#include <string>
const char* root=nullptr;
char runId[96]="100-7-200";
#define PS4JAVA_APP_VERSION "1.22"
bool fail_open=false,fail_write=false,fail_rename=false,fail_sync=false;
int snapshot=1;
int sceKernelFsync(int fd);
int host_mkdir(const char* path,unsigned) {return _mkdir(path);}
int host_rename(const char* from,const char* to) {
    if(fail_rename){fail_rename=false;errno=EACCES;return -1;}
    if(MoveFileExA(from,to,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))return 0;
    errno=EIO;return -1;
}
FILE* host_fopen(const char* path,const char* mode) {
    if(fail_open && strstr(path,"/runs/") && strstr(path,"diagnostic.log")){errno=EACCES;return nullptr;}
    return fopen(path,mode);
}
#define mkdir host_mkdir
#define rename host_rename
#define fopen host_fopen
'''
AFTER = r'''
#undef mkdir
#undef rename
#undef fopen
int sceKernelFsync(int fd) {
    if(fail_sync && historyLogfile && fd==fileno(historyLogfile)){fail_sync=false;errno=EIO;return -1;}
    return _commit(fd);
}
void log(const char* name,int code) {appendHistory(name,code,false);}
std::string read(const std::string& path) {
    std::ifstream f(path,std::ios::binary);std::ostringstream out;out<<f.rdbuf();return out.str();
}
void replace(const std::string& path,const char* data) {std::ofstream f(path,std::ios::binary|std::ios::trunc);f<<data;assert(f.good());}
bool writeReportFile(const char* destination) {
    FILE* file=fopen(destination,"w");if(!file)return false;
    if(fail_write && strstr(destination,".tmp")){fail_write=false;fputs("{partial",file);fclose(file);errno=EIO;return false;}
    const bool ok=fprintf(file,"{\"appVersion\":\"1.22\",\"runId\":\"100-7-200\",\"snapshot\":%d,\"historyCode\":%d}",snapshot,historyCode)>0 &&
                  fflush(file)==0 && _commit(fileno(file))==0;
    return fclose(file)==0 && ok;
}
int main(int argc,char** argv) {
    assert(argc==3);root=argv[1];const int mode=atoi(argv[2]);
    const std::string latest=std::string(root)+"/capabilities.json";
    if(mode==4)fail_open=true;
    const int setup=initializeRunHistory();
    if(mode==3 || mode==4 || mode==8) {
        assert(setup!=0 && historyCode!=0);
        assert(writeReport(latest.c_str()));
        assert(read(latest).find("\"snapshot\":1")!=std::string::npos);
        assert(read(latest).find("\"historyCode\":0")==std::string::npos);
        if(mode==8)assert(!historyDirectory[0]);
        closeHistoryLog();return 0;
    }
    assert(setup==0 && historyLogfile);
    const std::string directory=historyDirectory;
    const std::string history=directory+"/capabilities.json",logpath=directory+"/diagnostic.log";
    appendHistory("main-entry diagnostic 1.22",0,true);appendHistory("run-id=100-7-200",0,true);
    appendHistory("Zero VM phase 606",0,true);
    assert(writeReport(latest.c_str()));const std::string saved=read(history),log_saved=read(logpath);
    assert(saved.find("\"snapshot\":1")!=std::string::npos);
    assert(log_saved.find("Zero VM phase 606")!=std::string::npos);
    if(mode==0) {
        replace(latest,"old 1.19 report");replace(std::string(root)+"/diagnostic.log","old 1.19 log");
        assert(read(history)==saved && read(logpath)==log_saved);
    } else if(mode==1) {
        closeHistoryLog();assert(initializeRunHistory()==0);
        assert(std::string(historyDirectory)==directory+"-1");
        appendHistory("main-entry diagnostic 1.22",0,true);appendHistory("run-id=100-7-200",0,true);
        snapshot=2;assert(writeReport(latest.c_str()));assert(read(history)==saved && read(logpath)==log_saved);
    } else if(mode==2 || mode==5) {
        snapshot=2;if(mode==2)fail_write=true;else fail_rename=true;
        assert(writeReport(latest.c_str()));assert(read(history)==saved);
        assert(read(latest).find("\"snapshot\":2")!=std::string::npos && historyCode!=0);
    } else if(mode==6) {
        fail_sync=true;snapshot=2;assert(writeReport(latest.c_str()));assert(historyCode==EIO);
        assert(read(latest).find("\"historyCode\":0")==std::string::npos);
    } else if(mode==7) {
        closeHistoryLog();assert(historyLogfile==nullptr);assert(openHistoryLog("a")==0);
        appendHistory("shell exit returned",7,false);assert(writeReport(latest.c_str()));
        assert(read(logpath).find("Zero VM phase 606")!=std::string::npos);
        assert(read(logpath).find("shell exit returned: 7")!=std::string::npos);
    } else assert(false);
    closeHistoryLog();assert(historyLogfile==nullptr);return 0;
}
'''

class FakeFTP:
    def __init__(self, files):
        self.files = files
        self.commands = []
        self.closed = False

    def connect(self, host, port):
        assert (host, port) == ('fixture.invalid', 2121)

    def login(self):
        pass

    def set_pasv(self, enabled):
        assert enabled

    def retrbinary(self, command, callback):
        self.commands.append(command)
        name = command.removeprefix('RETR ')
        if name not in self.files:
            raise error_perm('550 Missing project diagnostic')
        data = self.files[name]
        for offset in range(0, len(data), 8192):
            callback(data[offset:offset + 8192])

    def close(self):
        self.closed = True


with tempfile.TemporaryDirectory(prefix='ps4-run-history-', dir='D:/PS4-Java-Builds') as temporary:
    base = Path(temporary)
    cpp = base / 'history.cpp'
    exe = base / 'history.exe'
    cpp.write_text(PRELUDE + helpers + AFTER, encoding='utf-8')
    compile_command = [str(CLANG), '-std=c++17', '-O2', '-Wformat', '-Werror=format', str(cpp), '-o', str(exe)]
    compiled = subprocess.run(compile_command, capture_output=True, text=True)
    if compiled.returncode:
        raise RuntimeError(compiled.stdout + compiled.stderr)
    execution_env = os.environ.copy()
    execution_env['PATH'] = str(CLANG.parent) + os.pathsep + execution_env.get('PATH', '')
    labels = [
        'historical log and snapshot survive a legacy flat-file overwrite',
        'same version/run collision creates a fresh folder without overwriting the first',
        'interrupted snapshot serialization retains the previous complete snapshot',
        'blocked history parent fails explicitly while latest reporting continues',
        'history log open failure remains nonfatal and explicitly reported',
        'atomic replacement failure retains the previous snapshot and latest reporting',
        'history fsync failure is reported without aborting latest reporting',
        'exit closes history and a returned exit request can reopen in append mode',
        'exhausted collision suffixes never adopt or overwrite an existing directory',
    ]
    for mode, label in enumerate(labels):
        directory = base / ('native-' + str(mode))
        directory.mkdir()
        if mode == 3:
            (directory / 'runs').write_text('blocked parent')
        if mode == 8:
            for collision in range(16):
                name = '1.22-100-7-200' + (('-' + str(collision)) if collision else '')
                retained = directory / 'runs' / name
                retained.mkdir(parents=True)
                (retained / 'sentinel').write_text(name)
        executed = subprocess.run([str(exe), directory.as_posix(), str(mode)], capture_output=True, text=True, env=execution_env)
        if executed.returncode:
            raise RuntimeError(f'Native history case {mode} failed: ' + executed.stdout + executed.stderr)
        if mode == 8:
            for sentinel in (directory / 'runs').glob('*/sentinel'):
                assert sentinel.read_text() == sentinel.parent.name
        passed.append(label)

    log = b'stage=main-entry diagnostic 1.22\nstage=run-id=100-7-200\nstage=Zero VM phase 606\n'
    cap = {'appVersion': '1.22', 'runId': '100-7-200', 'probes': {'jvmZeroBootstrap': {'vmPhase': 606}}}
    files = {'/data/ps4java/runs/1.22-100-7-200/diagnostic.log': log,
             '/data/ps4java/runs/1.22-100-7-200/capabilities.json': json.dumps(cap).encode(),
             '/data/ps4java/diagnostic.log': b'stage=main-entry diagnostic 1.19\nstage=run-id=90-1-2\n',
             '/data/ps4java/capabilities.json': json.dumps({'appVersion': '1.19', 'runId': '90-1-2', 'probes': {}}).encode(),
             '/data/ps4java/hs_err_zero.log': b'latest shared error'}
    counter = 0

    def retrieve(run=None, source=None, errors=False):
        global counter
        counter += 1
        ftp = FakeFTP(files if source is None else source)
        args = argparse.Namespace(host='fixture.invalid', port=2121, run=run, jvm_errors=errors)
        result, destination = reader.read_diagnostics(args, base / ('ftp-' + str(counter)), lambda timeout: ftp)
        assert ftp.closed
        assert json.loads((destination / 'ftp-report.json').read_text()) == result
        return result, destination, ftp

    result, saved, ftp = retrieve('1.22-100-7-200')
    assert result['capabilityIdentity']['status'] == 'matched'
    assert result['probes']['jvmZeroBootstrap']['vmPhase'] == 606
    assert (saved / 'diagnostic.log').read_bytes() == log
    assert all('/runs/1.22-100-7-200/' in command for command in ftp.commands)
    assert len(ftp.commands) == 2
    assert result['files'][0]['sha256'] == hashlib.sha256(log).hexdigest()
    passed.append('exact historical FTP retrieval retains hashes and identity after flat files were replaced')

    result, _, ftp = retrieve()
    assert result['capabilityIdentity']['status'] == 'matched' and result['diagnosticsAppVersion'] == '1.19'
    assert len(ftp.commands) == 4 and all('/runs/' not in command for command in ftp.commands)
    passed.append('default latest-file retrieval remains compatible')

    collided = {key.replace('1.22-100-7-200/', '1.22-100-7-200-1/'): value for key, value in files.items()}
    result, _, _ = retrieve('1.22-100-7-200-1', collided)
    assert result['capabilityIdentity']['status'] == 'matched'
    passed.append('collision suffix preserves original version/run identity')

    wrong = dict(files)
    wrong['/data/ps4java/runs/1.22-100-7-200/diagnostic.log'] = b'stage=main-entry diagnostic 1.19\nstage=run-id=90-1-2\n'
    wrong['/data/ps4java/runs/1.22-100-7-200/capabilities.json'] = files['/data/ps4java/capabilities.json']
    result, _, _ = retrieve('1.22-100-7-200', wrong)
    assert result['capabilityIdentity']['status'] == 'rejected_mismatch' and 'probes' not in result
    passed.append('mutually matching files are rejected when they belong to a different selected folder')

    result, _, ftp = retrieve('1.22-100-7-200', errors=True)
    assert all('/runs/1.22-100-7-200/' in command for command in ftp.commands)
    assert result['files'][-1]['name'] == 'hs_err_zero.log' and 'error' in result['files'][-1]
    passed.append('historical error lookup never falls back to another run shared error file')

    invalid = ['../1.22-100-7-200', '1.22-100-7-200/../../x', '1.22-100-7-200\\x',
               '/data/ps4java', '.', '', '1.22-100-7-200\n', '1.22-100-7-200-0', 'x' * 129]
    for name in invalid:
        try:
            reader.validated_run(name)
        except argparse.ArgumentTypeError:
            pass
        else:
            raise AssertionError('Unexpected run accepted: ' + repr(name))
    passed.append('path escapes, malformed identities and oversized run names are rejected before FTP')

    oversized = dict(files)
    oversized['/data/ps4java/runs/1.22-100-7-200/diagnostic.log'] = b'x' * (4 * 1024 * 1024 + 1)
    result, _, _ = retrieve('1.22-100-7-200', oversized)
    assert result['status'] == 'failed' and '4 MiB' in result['error']
    passed.append('historical retrieval keeps the existing per-file size bound')

    malformed = dict(files)
    malformed['/data/ps4java/runs/1.22-100-7-200/capabilities.json'] = b'{partial'
    result, _, _ = retrieve('1.22-100-7-200', malformed)
    assert result['status'] == 'failed'
    passed.append('malformed snapshot rejects retrieval evidence and closes FTP')

report = {'schema': 1, 'status': 'passed', 'cases': passed,
          'nativeSource': {'path': str(NATIVE), 'sha256': hashlib.sha256(NATIVE.read_bytes()).hexdigest()},
          'nativeHelperSha256': hashlib.sha256(helpers.encode()).hexdigest(),
          'readerSource': {'path': str(READER), 'sha256': hashlib.sha256(READER.read_bytes()).hexdigest()},
          'testSource': {'path': str(Path(__file__).resolve()), 'sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
          'scope': 'Exact native history helper bodies on Windows files; injected serializer/error paths and POSIX rename adapter; fake read-only FTP. No console or native syscall execution.',
          'consoleTested': False}
(ROOT / 'artifacts/ps4-run-history-reference.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'status': 'passed', 'cases': len(passed)}))
