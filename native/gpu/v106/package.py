"""Package the bound 1.06 traced GPU ELF with public OpenOrbis tools.

This never rebuilds or changes the source ELF, GPU archives, or other packages.
All generated content lives in a fresh timestamped directory on D:.
"""
from datetime import datetime, timezone
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
SDK = ROOT/'.deps/openorbis-0.5.4'
LLVM = ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin'
TITLE_ID = 'PSJV00003'
CONTENT_ID = 'IV0000-PSJV00003_00-PS4JAVAGPU000000'
TITLE = 'PS4 Java GPU Probe'
VERSION = '1.06'
LIBRARIES = ['libkernel.so', 'libSceGnmDriver.so', 'libSceVideoOut.so', 'libSceSystemService.so', 'libSceSysmodule.so']
MODULES = [name[:-3]+'.prx' for name in LIBRARIES]


def binding(path):
    path = Path(path).resolve()
    return {'path': str(path), 'bytes': path.stat().st_size,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class PackageBuild:
    def __init__(self):
        self.out = Path('D:/PS4-Java-Builds/gpu-trace-package-1.06')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
        self.out.mkdir(parents=True)
        self.stage = self.out/'package'
        self.stage.mkdir()
        self.inputs, self.commands = {}, []
        self.report = {
            'schema': 1, 'status': 'native_gpu_package_blocked', 'outputDirectory': str(self.out),
            'titleId': TITLE_ID, 'contentId': CONTENT_ID, 'title': TITLE, 'appVersion': VERSION,
            'openorbis': '0.5.4', 'targetFirmware': '11.00', 'experimentalSeparateApplication': True,
            'sourceElfRebuiltOrPatched': False, 'softwareFallbackAllowed': False,
            'consoleTested': False, 'gpuAccelerated': False, 'videoOutPresented': False,
            'openGL32Verified': False, 'nativePlay': False,
            'originalDriverArchivesPreserved': True, 'driverArchivesRebuiltOrPatched': False,
            'scope': 'Separate1.06 native GPU diagnostic with durable per-call trace, checked heap scratch and measured worker stack. Packaging/static validation only; no new console execution, OpenGL compatibility, Java integration, or gameplay result.',
        }
        self.phase = 'bind-source-built-inputs'
        self.bind(__file__)

    def bind(self, path, expected=None):
        row = binding(path)
        require(expected is None or row['sha256'] == expected, 'Bound GPU package input changed: '+row['path'])
        prior = self.inputs.get(row['path'])
        require(prior is None or prior == row, 'GPU package input changed during execution: '+row['path'])
        self.inputs[row['path']] = row
        return row

    def read_report(self, name):
        path = ROOT/'artifacts'/name
        row = self.bind(path)
        data = path.read_bytes()
        saved = self.out/name
        saved.write_bytes(data)
        self.bind(saved, row['sha256'])
        report = json.loads(data)
        for item in report.get('inputs', []):
            path = Path(item['path']).resolve()
            if name == 'gpu-prototype-build.json' and path == (ROOT/'native/gpu/build.py').resolve():
                actual = self.bind(path)
                if actual['sha256'] != item['sha256']:
                    self.report.setdefault('historicalInputDivergences', []).append({
                        'report': row, 'historicalBinding': item, 'currentBinding': actual,
                        'scope': 'Historical builder changed after recorded compilation. Packaging does not rerun it; executable, archives, compiled probe sources and every strict-link input are independently hash verified.',
                    })
            else:
                self.bind(path, item['sha256'])
        return report, row

    def run(self, command, name, cwd=None, timeout=180):
        command = list(map(str, command))
        self.bind(command[0])
        env = dict(os.environ)
        env['OO_PS4_TOOLCHAIN'] = str(SDK)
        env['DOTNET_ROLL_FORWARD'] = 'Major'
        env['PATH'] = str(LLVM)+os.pathsep+env.get('PATH', '')
        result = subprocess.run(command, cwd=cwd, env=env, capture_output=True,
                                text=True, errors='replace', timeout=timeout)
        log = self.out/(name+'.log')
        log.write_text(result.stdout+result.stderr, encoding='utf-8')
        self.commands.append({'name': name, 'command': command, 'exitCode': result.returncode,
                              'log': binding(log)})
        require(result.returncode == 0, name+' failed: '+str(log))
        return result.stdout+result.stderr

    def private_validator(self):
        source = ROOT/'scripts/verify-ps4-artifacts.py'
        self.report['validatorAlgorithmSource'] = self.bind(source)
        text = source.read_text(encoding='utf-8')
        tree = ast.parse(text)
        functions = ('require', 'region', 'unpack', 'parse_elf', 'validate_lifecycle',
                     'validate_tls_layout', 'validate_self', 'validate_oelf', 'parse_sfo', 'package_metadata')
        parts = ['"""Private GPU package validator adapted from public project structural algorithms."""',
                 'import hashlib, json, re, struct', 'from pathlib import Path',
                 "ELF_HEADER = '<16sHHIQQQIHHHHHH'", "PROGRAM_HEADER = '<IIQQQQQQ'", "SELF_ENTRY = '<4Q'"]
        for name in functions:
            nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
            require(len(nodes) == 1, 'Missing structural helper '+name)
            body = ast.get_source_segment(text, nodes[0])
            if name == 'validate_lifecycle':
                old = "require(index != 0 and value != 0, 'Undefined lifecycle boundary: ' + text)"
                new = "require(index != 0 and (value != 0 or text in ('__fini_array_start', '__fini_array_end')), 'Undefined lifecycle boundary: ' + text)"
                require(body.count(old) == 1, 'Lifecycle adaptation anchor changed')
                body = body.replace(old, new)
            if name == 'validate_oelf':
                old = "    expected = {'libkernel.prx', 'libSceVideoOut.prx', 'libScePad.prx', 'libSceUserService.prx'}\n    shell_exit_modules = expected | {'libSceSysmodule.prx', 'libSceSystemService.prx'}\n    require(set(needed) in (expected, shell_exit_modules), 'Unexpected/missing diagnostic native import module')"
                new = '    expected = '+repr(set(MODULES))+"\n    require(set(needed) == expected and len(needed) == 5, 'Unexpected/missing GPU native import module')"
                require(body.count(old) == 1, 'Structural GPU import adaptation anchor changed')
                body = body.replace(old, new)
            parts.append(body)
        generated = self.out/'verify_gpu_artifacts.py'
        generated.write_text('\n\n'.join(parts)+'\n', encoding='utf-8')
        self.report['privateValidator'] = self.bind(generated)
        context = {}
        exec(compile(generated.read_text(encoding='utf-8'), str(generated), 'exec'), context)
        return context

    def source_elf_tables(self):
        data = self.elf.read_bytes()
        header, programs = self.validator['parse_elf'](data)
        sections = [self.validator['unpack']('<IIQQQQIIQQ', data, header[6]+index*64, 'ELF section') for index in range(header[12])]
        names_section = sections[header[13]]
        names = self.validator['region'](data, names_section[4], names_section[5], 'Section names')
        section_names = [names[item[0]:].split(b'\0', 1)[0].decode('ascii') for item in sections]
        symbols, dynamic, relocations = {}, {}, []
        for section in sections:
            if section[1] in (2, 11):
                require(section[9] == 24 and section[6] < len(sections), 'Malformed source ELF symbol table')
                strings = sections[section[6]]
                strings = self.validator['region'](data, strings[4], strings[5], 'Symbol names')
                for index, position in enumerate(range(section[4], section[4]+section[5], 24)):
                    item = self.validator['unpack']('<IBBHQQ', data, position, 'ELF symbol')
                    name = strings[item[0]:].split(b'\0', 1)[0].decode('ascii', errors='strict')
                    row = {'name': name, 'index': index, 'info': item[1], 'other': item[2],
                           'section': item[3], 'value': item[4], 'size': item[5]}
                    (dynamic if section[1] == 11 else symbols)[name] = row
            if section[1] == 4:
                require(section[9] == 24, 'Malformed source ELF relocation table')
                for position in range(section[4], section[4]+section[5], 24):
                    relocations.append(self.validator['unpack']('<QQq', data, position, 'Source ELF relocation'))
        self.elf_tables = {'data': data, 'header': header, 'programs': programs, 'sections': sections,
                           'sectionNames': section_names, 'symbols': symbols, 'dynamic': dynamic, 'relocations': relocations}
        return self.elf_tables

    def audit_lifecycle(self):
        result = self.validator['validate_lifecycle'](self.elf)
        tables = self.source_elf_tables()
        symbols = tables['symbols']
        fini = [symbols[name] for name in ('__fini_array_start', '__fini_array_end')]
        if any(item['value'] == 0 for item in fini):
            require(all(item['info'] == 0 and item['other'] == 2 and item['section'] == 1 and
                        item['value'] == item['size'] == 0 for item in fini), 'Zero fini boundaries must be equal, defined, local, hidden, and empty')
            require(tables['sectionNames'][1] == '.text' and tables['sections'][1][1] == 1 and
                    tables['sections'][1][2] & 6 == 6 and tables['sections'][1][3] == 0, 'Zero fini boundary section must be loaded text at0')
            require(not any(name.startswith('.fini_array') and section[5] for name, section in zip(tables['sectionNames'], tables['sections'])), 'Zero fini pair cannot have destructor payload')
            for program in tables['programs']:
                if program['type'] == 2:
                    tags = [self.validator['unpack']('<QQ', tables['data'], program['offset']+offset, 'Source dynamic tag')[0]
                            for offset in range(0, program['filesz'], 16)]
                    require(26 not in tags and 28 not in tags, 'Zero fini pair cannot carry DT_FINI_ARRAY/SZ')
            function = symbols['__libc_exit_fini']['value']
            def virtual(address, size):
                matches = [p for p in tables['programs'] if p['type'] == 1 and p['vaddr'] <= address and address+size <= p['vaddr']+p['filesz']]
                require(len(matches) == 1, 'CRT byte range is not loaded uniquely')
                p = matches[0]
                return self.validator['region'](tables['data'], p['offset']+address-p['vaddr'], size, 'CRT code')
            code = virtual(function, 58)
            require(code[4:7] == b'\x48\x8d\x0d' and code[11:14] == b'\x48\x3b\x0d' and
                    code[18:20] == b'\x76\x18' and code[33:36] == b'\xff\x51\xf8' and
                    code[53] == 0xe9, 'Pinned CRT exit traversal changed')
            end = function+11+struct.unpack('<i', code[7:11])[0]
            start_got = function+18+struct.unpack('<i', code[14:18])[0]
            require(end == 0, 'CRT end LEA must resolve to defined empty fini endpoint')
            got_relocations = [item for item in tables['relocations'] if item[0] == start_got]
            require(got_relocations == [(start_got, 8, 0)], 'CRT fini start GOT must be relative base+0, matching end LEA')
            tail = function+58+struct.unpack('<i', code[54:58])[0]
            require(tail == symbols['_fini']['value'] and symbols['_fini']['section'] != 0 and
                    virtual(tail, 3) == b'\x31\xc0\xc3', 'CRT exit tail must target defined no-op fini')
            require(function+20+code[19] == function+44, 'CRT JBE does not skip all destructor dereferences')
            result['emptyFiniProof'] = {'status': 'passed', 'definedLocalHiddenBoundaries': fini,
                'finiPayloadBytes': 0, 'crtExitAddress': hex(function), 'crtExitBytesSha256': hashlib.sha256(code).hexdigest(),
                'startGotAddress': hex(start_got), 'startGotRelocation': 'R_X86_64_RELATIVE addend0',
                'endLeaAddress': 'base+0', 'equalRangeSkipsBeforeDereference': True, 'tailCallsDefinedNoOpFini': True}
            result['privateExceptionScope'] = 'Only the proven defined/local/hidden empty fini range; init and nonempty fini retain ordinary strict mapped-range checks.'
        return result

    def audit_converted_imports(self):
        self.phase = 'audit-sdk-providers-and-converted-imports'
        providers = {}
        for library in LIBRARIES:
            path = SDK/'lib'/library
            row = self.bind(path)
            output = self.run([LLVM/'llvm-nm.exe', '-D', '--defined-only', path], 'provider-'+Path(library).stem)
            names = {}
            for line in output.splitlines():
                fields = line.split()
                if len(fields) == 3:
                    names[fields[-1]] = {'address': fields[0], 'type': fields[1]}
            providers[library[:-3]] = {'input': row, 'symbols': names}
        original = [row for row in self.elf_tables['dynamic'].values() if row['name'] and row['section'] == 0]
        strong = [row for row in original if row['info'] >> 4 == 1]
        weak = [row for row in original if row['info'] >> 4 == 2]
        expected_count = self.link['importAudit']['dynamicUndefinedCount']
        expected_weak = self.link['importAudit']['optionalWeakUndefined']
        require(type(expected_count) is int and expected_count > 0 and len(original) == expected_count and
                len(strong) == expected_count-len(expected_weak) and
                sorted(item['name'] for item in weak) == sorted(expected_weak), 'Source ELF import binding/count changed')
        data = self.oelf.read_bytes()
        _, programs = self.validator['parse_elf'](data)
        dynlib = [p for p in programs if p['type'] == 0x61000000][0]
        dynamic = [p for p in programs if p['type'] == 2][0]
        tags = [self.validator['unpack']('<QQ', data, dynamic['offset']+offset, 'OELF tag') for offset in range(0, dynamic['filesz'], 16)]
        values = dict(tags)
        table = self.validator['region'](data, dynlib['offset'], dynlib['filesz'], 'OELF dynlibdata')
        strings = self.validator['region'](table, values[0x61000035], values[0x61000037], 'OELF strings')
        def name(offset):
            require(0 <= offset < len(strings), 'OELF string bounds')
            end = strings.find(b'\0', offset)
            require(end >= 0, 'Unterminated OELF string')
            return strings[offset:end].decode('ascii')
        modules = {value >> 48: name(value & 0xffffffff) for tag, value in tags if tag == 0x6100000f}
        libraries = {value >> 48: name(value & 0xffffffff) for tag, value in tags if tag == 0x61000015}
        alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-'
        def decode_id(text):
            result = 0
            for char in text:
                require(char in alphabet, 'Invalid converted module/library ID')
                result = result*64+alphabet.index(char)
            return result
        symbols = {}
        for index, offset in enumerate(range(values[0x61000039], values[0x61000039]+values[0x6100003f], 24)):
            item = self.validator['unpack']('<IBBHQQ', table, offset, 'OELF import symbol')
            if item[0]:
                symbols[index] = {'name': name(item[0]), 'info': item[1], 'other': item[2],
                                  'section': item[3], 'value': item[4], 'size': item[5]}
        converted_relocations = []
        for offset_tag, size_tag in ((0x6100002f, 0x61000031), (0x61000029, 0x6100002d)):
            for offset in range(values[offset_tag], values[offset_tag]+values[size_tag], 24):
                converted_relocations.append(self.validator['unpack']('<QQq', table, offset, 'OELF relocation'))
        audit = []
        suffix = bytes.fromhex('518D64A635DED8C1E6B039B1C3E55230')
        for item in original:
            converted = symbols[item['index']+1]
            nid, library_id, module_id = converted['name'].split('#')
            expected_nid = base64.b64encode(hashlib.sha1(item['name'].encode()+suffix).digest()[:8][::-1]).decode().rstrip('=').replace('/', '-')
            library, module = libraries[decode_id(library_id)], modules[decode_id(module_id)]
            require(nid == expected_nid and library == module and library in providers and
                    item['name'] in providers[library]['symbols'], 'Converted import lacks exact public SDK NID/provider: '+item['name'])
            require(converted['info'] == item['info'] and converted['other'] == item['other'] and
                    converted['section'] == item['section'] == 0 and converted['value'] == item['value'] == 0,
                    'FSELF changes imported symbol binding/type/undefined state: '+item['name'])
            source_relocations = [r for r in self.elf_tables['relocations'] if r[1] >> 32 == item['index']]
            expected_relocations = sorted((r[0], ((item['index']+1) << 32)|(r[1] & 0xffffffff), r[2]) for r in source_relocations)
            actual_relocations = sorted(r for r in converted_relocations if r[1] >> 32 == item['index']+1)
            require(actual_relocations == expected_relocations, 'FSELF changes import relocation targets/types/addends: '+item['name'])
            audit.append({'name': item['name'], 'binding': 'WEAK' if item['info'] >> 4 == 2 else 'GLOBAL',
                          'sourceSymbolIndex': item['index'], 'convertedSymbolIndex': item['index']+1,
                          'convertedName': converted['name'], 'providerLibrary': library,
                          'publicSdkProvider': providers[library]['input'],
                          'providerDefinition': providers[library]['symbols'][item['name']],
                          'relocationsPreserved': [{'target': hex(r[0]), 'type': r[1] & 0xffffffff, 'addend': r[2]} for r in actual_relocations]})
        require(len(symbols) == len(original) == expected_count, 'Converted symbol count mismatch')
        self.report['convertedImportAudit'] = {'status': 'passed', 'strongImportCount': len(strong), 'optionalWeakImportCount': len(weak),
            'allStrongAndOptionalWeakHavePublicSdkProvider': True, 'independentNidHashesMatched': expected_count,
            'symbolBindingAndAllImportRelocationsPreserved': True, 'libraries': MODULES, 'imports': audit,
            'hardwareLoaderResolutionOrWeakNullBehaviorVerified': False,
            'scope': 'Genuine public SDK import stubs provide every observed import name; firmware resolution and weak resolve-or-null behavior remain unverified.'}

    def stage_copy(self, source, target, expected=None):
        source_row = self.bind(source, expected)
        destination = self.stage/target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        self.bind(destination, source_row['sha256'])
        return source_row

    def stage_text(self, target, value):
        destination = self.stage/target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(value, encoding='utf-8')
        return self.bind(destination)

    def supplement(self, url, digest, target):
        matches = [row for row in self.original_package['supplementalPublicSources'] if row['url'] == url]
        require(len(matches) == 1 and matches[0]['download']['sha256'] == digest, 'Pinned original public source reference mismatch: '+url)
        original = matches[0]['download']
        self.bind(original['path'], digest)
        data = Path(original['path']).read_bytes()
        destination = self.stage/target
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        row = self.bind(destination, digest)
        self.report.setdefault('supplementalPublicSources', []).append({'url': url, 'download': row, 'preservedOriginalDownload': original})
        return row

    def stage_notices_and_sources(self):
        self.phase = 'stage-public-source-notices-and-provenance'
        self.sources = {row['name']: Path(row['directory']) for row in self.fetch['sources']}
        self.stage_copy(ROOT/'LICENSE', 'notices/project-LICENSE.txt')
        for header in ['orbis/Sysmodule.h','orbis/_types/sysmodule.h','orbis/SystemService.h','orbis/libkernel.h','orbis/_types/kernel.h']:
            self.stage_copy(SDK/'include'/header,'sources/public-sdk/include/'+header)
        self.stage_copy(SDK/'LICENSE', 'notices/OpenOrbis-toolchain-GPL-3.0.txt')
        self.stage_copy(SDK/'bin/windows/LICENSE.txt', 'notices/LibOrbisPkg-LGPL-3.0.txt')
        self.stage_copy(SDK/'src/README.md', 'sources/public-sdk/README.md')
        for folder in ('src/crt', 'src/modules'):
            for path in sorted((SDK/folder).rglob('*')):
                if path.is_file() and ('x64' not in path.parts) and (path.suffix.lower() in ('.c', '.h', '.s', '.sh', '.bat', '.sln', '.vcxproj', '.filters', '.md', '.version') or path.name == 'Makefile'):
                    self.stage_copy(path, 'sources/public-sdk/'+path.relative_to(SDK/'src').as_posix())
        self.stage_text('sources/public-sdk/source-reference.json', json.dumps({
            'repository': 'https://github.com/OpenOrbis/OpenOrbis-PS4-Toolchain', 'tag': 'v0.5.4',
            'releaseCommit': 'b458dfd9d2f5c40aa249b127c9b9b4488afdc686',
            'includedSources': 'Unmodified public SDK module stub, about module and module CRT sources and build definitions',
            'binarySourceRebuildEstablished': False,
        }, indent=2)+'\n')
        for source in self.fetch['sources']:
            archive = source['archive']
            self.stage_copy(archive['path'], 'sources/'+source['name']+'-'+source['revision']+'.tar.gz', archive['sha256'])
            for row in source['licenseBindings']:
                relative = Path(row['path']).relative_to(source['directory']).as_posix()
                self.stage_copy(row['path'], 'notices/'+source['name']+'/'+relative, row['sha256'])
        compat, kit, mesa = [self.sources[name] for name in ('orbis-compat', 'orbis-porting-kit', 'mesa-ps4')]
        for file in sorted((compat/'licenses').iterdir()):
            if file.is_file():
                self.stage_copy(file, 'notices/compat-runtime/'+file.name)
        self.stage_copy(kit/'cmake/orbis-tls.ld', 'sources/orbis-tls.ld')
        self.stage_copy(compat/'licenses/GPL-3.0.txt', 'notices/orbis-porting-kit/GPL-3.0.txt')
        for file in sorted((mesa/'licenses').rglob('*')):
            if file.is_file():
                self.stage_copy(file, 'notices/mesa-ps4/licenses/'+file.relative_to(mesa/'licenses').as_posix())
        for relative in ('src/vulkan/runtime/radix_sort/LICENSE', 'src/util/blake3/README'):
            self.stage_copy(mesa/relative, 'notices/mesa-ps4/'+relative)
        self.supplement('https://raw.githubusercontent.com/BLAKE3-team/BLAKE3/df610ddc3b93841ffc59a87e3da659a15910eb46/LICENSE_CC0',
                        'a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499', 'notices/BLAKE3-1.8.2-CC0.txt')
        self.supplement('https://raw.githubusercontent.com/freebsd/freebsd-src/release/9.0.0/sys/sys/ioccom.h',
                        '5249f43c6d9067361d513c6f285ff4610330d918f9e73543746e0af782a15a85', 'notices/FreeBSD-9.0.0-ioccom.h')
        self.supplement('https://raw.githubusercontent.com/OpenOrbis/musl/2b0bb8ce2fa64ac255cb656785729d159a5f074c/src/regex/regcomp.c',
                        '56b0a765e084a5cd3ed7113a893b50d259265ba76b6bea98889c45d7aec302a0', 'notices/musl-TRE-regcomp.c')
        algorithm_pin = 'f2da6229684ce320f673c06fceac9c218f621788'
        for name, digest in (
            ('OELFGenDynlibData.go', '5d98ce33996aa0f527ed7060e12df87c3c0edbfab94f52a2a3f38fb213068224'),
            ('OELFGenProgramHeaders.go', '43edfa45f715848b390e1c004c26a63f7e906b6d77bed6da840504457bc4292d'),
            ('Helpers.go', 'a64630adb1ec46fbaf83d82f08f73ce44c75a1ac51793c8c7011cb9bbc8491cc')):
            self.supplement('https://raw.githubusercontent.com/OpenOrbis/create-fself/'+algorithm_pin+'/pkg/oelf/'+name,
                            digest, 'sources/converter-algorithm-reference/'+name)
        self.report['converterProvenance'] = {
            'bundledExecutable': self.bind(SDK/'bin/windows/create-fself.exe'),
            'publicAlgorithmReferenceCommit': algorithm_pin, 'exactBundledExecutableSourceCommitEstablished': False,
            'scope': 'Public source files are independent algorithm references; actual converter output is validated bytewise. No claim that this executable was built from that reference commit.'}
        # Retain all deduplicated upstream source/header notice blocks, plus the
        # exact source archive, so linked-header attributions are not omitted.
        notices_source = ROOT/'scripts/write-mesa-notices.py'
        self.bind(notices_source)
        tree = ast.parse(notices_source.read_text(encoding='utf-8'))
        context = {'re': re}
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ('LEGAL', 'BLOCKS') for t in node.targets):
                exec(compile(ast.Module(body=[node], type_ignores=[]), str(notices_source), 'exec'), context)
            elif isinstance(node, ast.FunctionDef) and node.name in ('text', 'notice_blocks'):
                exec(compile(ast.Module(body=[node], type_ignores=[]), str(notices_source), 'exec'), context)
        archive = Path(next(row['archive']['path'] for row in self.fetch['sources'] if row['name'] == 'mesa-ps4'))
        found = {}
        legal_suffixes = {'.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx', '.inc', '.s', '.asm', '.py', '.mako', '.xml', '.l', '.ll', '.y', '.yy', '.glsl'}
        scanned = 0
        with tarfile.open(archive, 'r|gz') as stream:
            for member in stream:
                if not member.isfile():
                    continue
                relative = member.name.split('/', 1)[1] if '/' in member.name else ''
                if not relative.startswith(('src/', 'include/')) or Path(relative).suffix.lower() not in legal_suffixes:
                    continue
                scanned += 1
                value = context['text'](stream.extractfile(member).read(65536))
                for block in context['notice_blocks'](value):
                    digest = hashlib.sha256(block.encode('utf-8')).hexdigest()
                    item = found.setdefault(digest, {'text': block, 'sources': []})
                    item['sources'].append(relative)
        notice_text = 'Pinned Mesa opening source/header copyright and license notices\nOpening blocks from the first64KiB of all source/header files are retained; full unmodified source archive is also included.\n\n'
        for digest, item in sorted(found.items()):
            notice_text += 'Sources: '+', '.join(sorted(item['sources']))+'\nSHA-256: '+digest+'\n'+item['text']+'\n\n'
        self.stage_text('notices/Mesa-source-header-notices.txt', notice_text)
        self.report['mesaNoticeCoverage'] = {'archiveBound': self.bind(archive), 'scannedSourceAndHeaderFiles': scanned,
                                            'bytesReadPerFileLimit': 65536, 'deduplicatedNoticeBlocks': len(found),
                                            'scope': 'Opening pinned source/header notice superset plus full archive; linked archive has679 objects.'}
        for name in ('main.c', 'probe.c', 'probe.h', 'shaders.py', 'sources.lock.json', 'host-tools.lock.json', 'fetch.py', 'fetch-host-tools.py', 'build.py', 'resume.py', 'link.py', 'package.py', 'test-guard.c', 'README.md'):
            self.stage_copy(ROOT/'native/gpu'/name, 'sources/original-probe/'+name)
        for name in ('gpu-prototype-build.json', 'gpu-prototype-link.json', 'gpu-source-fetch.json', 'gpu-trace-link-1.06.json'):
            self.stage_copy(self.out/name, 'sources/provenance/'+name)
        for name in ('main.c', 'probe.c', 'trace.h', 'fault.c', 'fault.h', 'submission.c', 'module_shape.h', 'test-submission.py', 'submission_reference.c', 'build.py', 'package.py'):
            self.stage_copy(ROOT/'native/gpu/v106'/name, 'sources/trace-probe-1.06/'+name)
        identity = self.link['identityHeader']
        self.stage_copy(identity['path'], 'sources/trace-probe-1.06/identity.h', identity['sha256'])
        for name in ('orbis_signal_context.cpp','orbis_signal_context.h'):
            self.stage_copy(ROOT/'native/openjdk'/name, 'sources/context-reader/'+name)
        for index, usage in enumerate(self.link['stackUsage']):
            row = usage['file']
            self.stage_copy(row['path'], 'sources/trace-probe-1.06/stack-usage-'+str(index)+'.su', row['sha256'])
        for index, patch in enumerate(self.build.get('sourcePatches', [])):
            for key in ('before', 'after'):
                row = patch[key]
                self.stage_copy(row['path'], 'sources/build-changes/'+str(index)+'-'+key+'.meson.build', row['sha256'])
        initial = Path(self.build['probeObjects'][0]['path']).parent
        for path in (initial/'orbis-windows.ini', initial/'generated/probe_shaders.h'):
            self.stage_copy(path, 'sources/build-changes/'+path.name)
        self.report['sourceProvenanceStatus'] = 'partial_historical_builder_divergence' if self.report.get('historicalInputDivergences') else 'all_recorded_inputs_hash_match'
        self.report['reproducibleSourceBuildEstablished'] = False
        notes = (
            'Experimental PS4 Java GPU Probe1.06\n\n'
            'Source archives and exact pinned references are included under sources/. This package contains a native offscreen RADV draw/readback diagnostic; no Java, Minecraft or OpenGL compatibility result is claimed.\n\n'
            'orbis-compat: MIT, with retained third-party notices and BSD-3-Clause FreeBSD ioccom.h. The upstream header has a conflicting MIT SPDX line; the original FreeBSD notice is also preserved.\n'
            'orbis-porting-kit: MIT except cmake/orbis-tls.ld, GPL-3.0-only. The exact linker script and GPL text are included. Its QUAD directives emit interpreter bytes into the executable; this package does not certify the binary as MIT-only or settle all derivative-work questions.\n'
            'Mesa: predominantly MIT; per-file terms apply. Included notices cover MIT, Boost-1.0, BSD variants, Apache-2.0/Khronos/AOSP, and the selected BLAKE3 CC0 alternative. Mesa BLAKE3 modifications and exact upstream license are preserved.\n'
            'SDK runtime: musl MIT with TRE BSD-2 regex notice, and distinct LLVM libc++/libc++abi/libunwind/compiler-rt license texts are included. Public SDK import stubs contribute import metadata, not their code bytes. Public SDK packaging tools are build-time only.\n\n'
            'Provenance is partial: native/gpu/build.py changed after its historical build receipt. Exact expected/current hashes are preserved; it is not silently treated as the original recipe, and no reproducible rebuild is claimed. The executable, archives, probe source and strict-link inputs remain hash matched.\n'
        )
        self.stage_text('notices/README.txt', notes)

    def make_package(self):
        self.stage_notices_and_sources()
        self.phase = 'create-sfo-and-package-metadata'
        for target, source in (
            ('sce_sys/about/right.sprx', SDK/'samples/graphics/sce_sys/about/right.sprx'),
            ('sce_module/libc.prx', SDK/'samples/graphics/sce_module/libc.prx'),
            ('sce_module/libSceFios2.prx', SDK/'samples/graphics/sce_module/libSceFios2.prx')):
            self.stage_copy(source, target)
            self.validator['validate_self'](self.stage/target)
        self.run([Path(sys.executable), ROOT/'native/ps4/package_icon.py', self.stage/'sce_sys/icon0.png'], 'create-original-package-icon')
        self.bind(ROOT/'native/ps4/package_icon.py')
        tool = SDK/'bin/windows/PkgTool.Core.exe'
        for name in ('PkgTool.Core.dll', 'PkgTool.Core.runtimeconfig.json', 'LibOrbisPkg.Core.dll', 'LICENSE.txt'):
            self.bind(SDK/'bin/windows'/name)
        sfo = self.stage/'sce_sys/param.sfo'
        self.run([tool, 'sfo_new', sfo], 'create-public-sfo')
        entries = [('APP_TYPE','Integer',4,1), ('APP_VER','Utf8',8,VERSION), ('ATTRIBUTE','Integer',4,0),
                   ('CATEGORY','Utf8',4,'gd'), ('CONTENT_ID','Utf8',48,CONTENT_ID), ('DOWNLOAD_DATA_SIZE','Integer',4,0),
                   ('SYSTEM_VER','Integer',4,0), ('TITLE','Utf8',128,TITLE), ('TITLE_ID','Utf8',12,TITLE_ID), ('VERSION','Utf8',8,VERSION)]
        for key, kind, capacity, value in entries:
            self.run([tool, 'sfo_setentry', sfo, key, '--type', kind, '--maxsize', capacity, '--value', value], 'sfo-'+key.lower())
        metadata = {'schema': 1, 'titleId': TITLE_ID, 'contentId': CONTENT_ID, 'title': TITLE, 'appVersion': VERSION,
                    'probe': 'experimental native offscreen GPU draw/readback with durable call trace and measured worker stack', 'targetFirmware': '11.00 (user target; not attested)',
                    'traceHeaderSchema': 2, 'returnedRecordStatus': 'gpu_worker_returned',
                    'recordDirectory': '/data/ps4java/gpu-probe', 'traceFilename': 'v106-N-trace.jsonl',
                    'resultFilename': 'v106-N-summary.json', 'faultFilename': 'v106-N-fault.json', 'driverLogFilename': 'v106-N-driver.log', 'exitRequest': 'sceSystemServiceLoadExec("exit",NULL)',
                    'sourceExecutable': self.report['sourceExecutable'], 'sourceProvenanceStatus': self.report['sourceProvenanceStatus'],
                    'traceIdentityHeader': self.report['traceIdentityHeader'], 'buildId': self.link['buildId'],
                    'driverArchiveSha256': self.link['driverArchive']['sha256'], 'requestedWorkerStackBytes': self.link['requestedWorkerStackBytes'],
                    'consoleTested': False, 'gpuAccelerated': False, 'videoOutPresented': False, 'openGL32Verified': False, 'nativePlay': False}
        metadata_row = self.stage_text('gpu-probe-metadata.json', json.dumps(metadata, indent=2)+'\n')
        payload = {path.relative_to(self.stage).as_posix(): binding(path) for path in sorted(self.stage.rglob('*')) if path.is_file()}
        manifest = {'schema': 1, 'metadata': metadata_row, 'sourceExecutable': self.report['sourceExecutable'],
                    'builder': self.inputs[str(Path(__file__).resolve())], 'sourceProvenanceStatus': self.report['sourceProvenanceStatus'],
                    'historicalInputDivergences': self.report.get('historicalInputDivergences', []),
                    'gpuLinkReport': self.report['gpuLinkReport'], 'gpuBuildReport': self.report['gpuBuildReport'],
                    'gpuSourceFetchReport': self.report['gpuSourceFetchReport'], 'converterProvenance': self.report['converterProvenance'],
                    'lifecycle': self.report['lifecycle'], 'tls': self.report['tls'],
                    'convertedImportAudit': self.report['convertedImportAudit'], 'payloadFilesBeforeManifest': payload,
                    'manifestSelfHashLocation': 'Outside package in gpu-prototype-package.json',
                    'packageHashLocation': 'Outside package in gpu-prototype-package.json to avoid a cyclic receipt',
                    'consoleTested': False, 'gpuAccelerated': False, 'nativePlay': False}
        self.report['embeddedMetadata'] = metadata_row
        self.report['embeddedBuildManifest'] = self.stage_text('gpu-probe-build-manifest.json', json.dumps(manifest, indent=2)+'\n')
        targets = sorted(path.relative_to(self.stage).as_posix() for path in self.stage.rglob('*') if path.is_file())
        require(all(' ' not in name and '\\' not in name and '..' not in name.split('/') for name in targets), 'Unsafe package payload target')
        self.phase = 'create-gp4-and-build-package'
        gp4 = self.stage/'gpu-probe.gp4'
        self.run([SDK/'bin/windows/create-gp4.exe', '-out', gp4.name, '--content-id='+CONTENT_ID,
                  '--files', ' '.join(targets)], 'create-public-gp4', cwd=self.stage)
        tree = ET.parse(gp4)
        root = tree.getroot()
        rootdir = root.find('rootdir')
        require(rootdir is not None, 'GP4 root directory missing')
        # The public GP4 generator has a fixed directory list; describe the
        # package's additional source/notice directories only in this private GP4.
        rootdir.clear()
        directories = {'': rootdir}
        for target in targets:
            parts = target.split('/')[:-1]
            for index in range(1, len(parts)+1):
                relative = '/'.join(parts[:index])
                if relative not in directories:
                    parent = directories['/'.join(parts[:index-1])]
                    directories[relative] = ET.SubElement(parent, 'dir', {'targ_name': parts[index-1]})
        tree.write(gp4, encoding='utf-8', xml_declaration=True)
        self.report['gp4'] = self.bind(gp4)
        self.validate_stage(targets)
        self.run([tool, 'pkg_build', gp4.name, self.out], 'build-public-sdk-package', cwd=self.stage, timeout=240)
        self.pkg = self.out/(CONTENT_ID+'.pkg')
        self.report['package'] = self.bind(self.pkg)
        self.phase = 'validate-package-cryptography-and-payload'
        output = self.run([tool, 'pkg_validate', self.pkg], 'validate-public-sdk-package', timeout=240)
        require(not re.search(r'\[(FAIL|ERROR|BAD)\]', output), 'Public package hash/signature validation reported failure')
        self.extract = self.out/'extracted'
        self.run([tool, 'pkg_extract', self.pkg, self.extract], 'extract-public-sdk-package', timeout=240)
        self.report['packageValidation'] = self.validate_extracted(targets)
        self.report['status'] = 'native_gpu_experimental_package_structurally_validated'

    def validate_stage(self, targets):
        root = ET.parse(self.stage/'gpu-probe.gp4').getroot()
        package = root.find('./volume/package')
        require(package is not None and package.get('content_id') == CONTENT_ID, 'GP4 content ID mismatch')
        files = root.findall('./files/file')
        require(sorted(file.get('targ_path') for file in files) == targets, 'GP4 payload inventory mismatch')
        for file in files:
            target = file.get('targ_path')
            origin = Path(file.get('orig_path'))
            if not origin.is_absolute():
                origin = self.stage/origin
            require(origin.resolve() == (self.stage/target).resolve(), 'GP4 source/target divergence')
        sfo = self.validator['parse_sfo'](self.stage/'sce_sys/param.sfo')
        expected = {'TITLE_ID': TITLE_ID, 'CONTENT_ID': CONTENT_ID, 'TITLE': TITLE, 'APP_VER': VERSION,
                    'VERSION': VERSION, 'CATEGORY': 'gd', 'APP_TYPE': 1, 'SYSTEM_VER': 0}
        require(all(sfo.get(key) == value for key, value in expected.items()), 'GPU SFO application identity mismatch')
        self.report['stagedSfo'] = sfo

    def validate_extracted(self, targets):
        metadata, entries = self.validator['package_metadata'](self.pkg, CONTENT_ID, self.report['stagedSfo'], (self.stage/'sce_sys/icon0.png').read_bytes())
        base = self.extract/'uroot' if (self.extract/'uroot').is_dir() else self.extract
        checked = []
        for target in targets:
            staged = self.stage/target
            actual = base/target
            entry_id = {'sce_sys/param.sfo': 0x1000, 'sce_sys/icon0.png': 0x1200}.get(target)
            if actual.is_file():
                data, source = actual.read_bytes(), 'extracted PFS'
            else:
                require(entry_id is not None, 'Extracted GPU payload missing: '+target)
                data, source = entries[entry_id], 'unencrypted PKG metadata'
            if target == 'sce_sys/param.sfo':
                sfo = self.validator['parse_sfo'](data)
                require(all(sfo.get(key) == value for key, value in self.report['stagedSfo'].items()), 'Packaged SFO application field mismatch')
                comparison = 'all staged application fields match; package-generated metadata permitted'
            else:
                require(data == staged.read_bytes(), 'Extracted package payload differs: '+target)
                comparison = 'byte-for-byte match'
            checked.append({'target': target, 'staged': binding(staged), 'comparison': comparison, 'source': source})
        return {'status': 'passed', 'cryptographicPackageValidation': 'PkgTool pkg_validate passed',
                'packageMetadata': metadata, 'extractedDirectory': str(self.extract), 'files': checked,
                'fileCount': len(checked), 'consoleLoaderCompatibility': 'unverified'}

    def prepare(self):
        original_path = ROOT/'artifacts/gpu-prototype-package.json'
        self.report['originalGpuPackageReport'] = self.bind(original_path, '8fbe67452f9e3827a057d52b339dfa9c5e31951362c731b47256b14174096996')
        self.original_package = json.loads(original_path.read_text(encoding='utf-8'))
        link, link_binding = self.read_report('gpu-trace-link-1.06.json')
        baseline_link, baseline_link_binding = self.read_report('gpu-prototype-link.json')
        build, build_binding = self.read_report('gpu-prototype-build.json')
        fetch, fetch_binding = self.read_report('gpu-source-fetch.json')
        require(link['status'] == 'strict_linked_native_gpu_trace_probe' and link['linkExitCode'] == 0, 'Require strict-linked1.06 native GPU trace probe')
        require(link['appVersion'] == VERSION and link['nativeDriverUnchanged'] is True and link['extensionScratchOnHeap'] is True and
                link['requestedWorkerStackBytes'] == 8*1024*1024 and
                all(link[key] is False for key in ('consoleTested', 'gpuAccelerated', 'nativePlay')), 'Traced probe identity/scope mismatch')
        require(build['gpuDriverBuilt'] is True and build['compileExitCode'] == 0, 'Require completed source-built native GPU archive')
        require(fetch['status'] == 'fetched_pinned_public_sources' and fetch['sdkBinariesDownloaded'] is False, 'Require public-source GPU inputs')
        require(build['sourceFetchReport']['sha256'] == fetch_binding['sha256'], 'Source-fetch report binding mismatch')
        require(link['driverBuildReport']['sha256'] == build_binding['sha256'], 'Trace link report does not bind unchanged original GPU driver build report')
        require(baseline_link['buildReport']['sha256'] == build_binding['sha256'], 'Original driver link provenance changed')
        require(link['driverArchive'] == build['driverArchive'] and link['baselineLinkReport'] == baseline_link_binding,
                'Original driver archive/link provenance changed')
        for name in ('main.c', 'probe.c', 'trace.h', 'build.py'):
            path = (ROOT/'native/gpu/v106'/name).resolve()
            require(str(path) in self.inputs, 'Trace link report does not bind new source: '+name)
        identity = link['identityHeader']
        self.report['traceIdentityHeader'] = self.bind(identity['path'], identity['sha256'])
        header = Path(identity['path']).read_text()
        require('#define PS4JAVA_GPU_BUILD_ID "'+link['buildId']+'"' in header and
                '#define PS4JAVA_GPU_DRIVER_SHA "'+build['driverArchive']['sha256']+'"' in header, 'Compiled identity header mismatch')
        command = next(row['command'] for row in link['commands'] if '-pie' in row['command'] and '--no-undefined' in row['command'])
        require(all(command.count(row['path']) == 1 for row in link['probeObjects']) and
                all(row['path'] not in command for row in build['probeObjects']), 'Old GPU probe still linked or new probe omitted')
        self.report['buildId'] = link['buildId']
        self.report['driverArchive'] = self.bind(build['driverArchive']['path'], build['driverArchive']['sha256'])
        self.report['requestedWorkerStackBytes'] = link['requestedWorkerStackBytes']
        self.report['stackUsage'] = link['stackUsage']
        require(set(link['importAudit']['neededLibraries']) == set(LIBRARIES) and
                type(link['importAudit']['dynamicUndefinedCount']) is int and link['importAudit']['dynamicUndefinedCount'] > 0 and
                type(link['importAudit']['optionalWeakUndefined']) is list and
                link['importAudit']['missingStrongProviders'] == [], 'Unexpected native GPU import audit')
        self.link, self.build, self.fetch = link, build, fetch
        self.report.update({'gpuLinkReport': link_binding, 'gpuBuildReport': build_binding,
                            'gpuSourceFetchReport': fetch_binding, 'originalGpuLinkReport': baseline_link_binding})
        self.elf = Path(link['probeExecutable']['path'])
        self.report['sourceExecutable'] = self.bind(self.elf, link['probeExecutable']['sha256'])
        self.validator = self.private_validator()
        self.report['lifecycle'] = self.audit_lifecycle()
        self.report['originalImportAudit'] = link['importAudit']
        self.phase = 'public-openorbis-fself-conversion'
        self.oelf = self.out/'gpu-probe.oelf'
        self.eboot = self.stage/'eboot.bin'
        auth_path = ROOT/'native/ps4/self-authinfo.hex'
        self.bind(auth_path)
        auth_text = auth_path.read_text(encoding='utf-8').strip()
        require(re.fullmatch(r'[0-9A-Fa-f]{272}', auth_text), 'Invalid public homebrew AUTHINFO')
        lock_path = ROOT/'native/ps4/dependencies.lock.json'
        self.bind(lock_path)
        auth_lock = json.loads(lock_path.read_text(encoding='utf-8'))['selfAuthentication']
        self.auth = bytes.fromhex(auth_text)
        require(hashlib.sha256(self.auth).hexdigest() == auth_lock['sha256'], 'AUTHINFO differs from pinned public template')
        self.report['selfAuthentication'] = auth_lock
        self.run([SDK/'bin/windows/create-fself.exe', '-in', self.elf, '-out', self.oelf,
                  '--eboot', self.eboot, '--paid', '0x3800000000000011', '--authinfo', auth_text], 'create-public-gpu-fself')
        self.report['convertedOelf'] = self.bind(self.oelf)
        self.report['eboot'] = self.bind(self.eboot)
        self.phase = 'validate-lifecycle-tls-oelf-self'
        self.report['oelfStructure'] = self.validator['validate_oelf'](self.oelf)
        self.report['tls'] = self.validator['validate_tls_layout'](self.elf, self.oelf)
        self.report['selfStructure'] = self.validator['validate_self'](self.eboot, self.oelf, True, self.auth)
        self.audit_converted_imports()
        self.report['status'] = 'native_gpu_self_validated_package_pending'

    def finish_report(self):
        for row in self.inputs.values():
            require(binding(row['path']) == row, 'GPU input changed during packaging: '+row['path'])
        self.report['inputs'] = list(self.inputs.values())
        self.report['commands'] = self.commands
        data = json.dumps(self.report, indent=2)+'\n'
        (self.out/'package-report.json').write_text(data, encoding='utf-8')
        target = ROOT/'artifacts/gpu-trace-package-1.06.json'
        target.write_text(data, encoding='utf-8')
        print(json.dumps({'status': self.report['status'], 'report': str(target),
                          **({'error': self.report['blocker']['detail']} if 'blocker' in self.report else {})}))


def main():
    build = PackageBuild()
    try:
        build.prepare()
        build.make_package()
        build.finish_report()
        return 0
    except (OSError, ValueError, KeyError, struct.error, subprocess.TimeoutExpired) as error:
        build.report['status'] = 'native_gpu_package_blocked'
        build.report['blocker'] = {'phase': build.phase, 'detail': str(error)}
        build.finish_report()
        return 1


if __name__ == '__main__':
    sys.exit(main())
