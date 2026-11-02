#!/usr/bin/env python3
"""Structural checks for this project's OpenOrbis diagnostic artifacts.

These checks do not establish PS4 loader compatibility or console execution.
Only Python's standard library is required.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET

ELF_HEADER = '<16sHHIQQQIHHHHHH'
PROGRAM_HEADER = '<IIQQQQQQ'
SELF_ENTRY = '<4Q'
EXPECTED_MODULES = ('sce_module/libc.prx', 'sce_module/libSceFios2.prx')
EXPECTED_APPLICATIONS = {
    'PSJV00001': ('IV0000-PSJV00001_00-PS4JAVAPROBE0000', 'PS4 Java Runtime Diagnostics'),
    'PSJV00002': ('IV0000-PSJV00002_00-PS4JAVABOOT00000', 'PS4 Java Boot Control'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def region(data, offset, length, label):
    require(offset >= 0 and length >= 0 and offset <= len(data)
            and length <= len(data) - offset, f'{label} is outside file bounds')
    return data[offset:offset + length]


def unpack(fmt, data, offset, label):
    return struct.unpack(fmt, region(data, offset, struct.calcsize(fmt), label))


def parse_elf(data, base=0):
    h = unpack(ELF_HEADER, data, base, 'ELF header')
    require(h[0][:7] == b'\x7fELF\x02\x01\x01', 'Expected little-endian ELF64')
    require(h[2] == 62 and h[3] == 1, 'ELF must target x86-64')
    require(h[8] == 64 and h[9] == 56 and 0 < h[10] < 128,
            'Unexpected ELF header/program-header sizes')
    ph = []
    for i in range(h[10]):
        p = unpack(PROGRAM_HEADER, data, base + h[5] + i * h[9], 'Program header')
        ph.append(dict(type=p[0], flags=p[1], offset=p[2], vaddr=p[3],
                       paddr=p[4], filesz=p[5], memsz=p[6], align=p[7]))
    return h, ph


def validate_lifecycle(path):
    """Reject undefined weak lifecycle boundaries before a console exit test."""
    data = path.read_bytes()
    header, programs = parse_elf(data)
    require(header[11] == 64 and 0 < header[12] < 4096, 'Missing ELF section headers')
    sections = [unpack('<IIQQQQIIQQ', data, header[6] + i * 64, 'Section header')
                for i in range(header[12])]
    symbols = {}
    names = ('__init_array_start', '__init_array_end', '__fini_array_start', '__fini_array_end')
    for section in sections:
        if section[1] != 2:
            continue
        require(section[9] == 24 and section[6] < len(sections), 'Invalid ELF symbol table')
        strings = sections[section[6]]
        table = region(data, strings[4], strings[5], 'Symbol string table')
        for position in range(section[4], section[4] + section[5], 24):
            name, info, other, index, value, size = unpack('<IBBHQQ', data, position, 'ELF symbol')
            require(name < len(table), 'Invalid symbol name offset')
            text = table[name:].split(b'\0', 1)[0].decode('ascii', errors='replace')
            if text in names:
                require(index != 0 and value != 0, 'Undefined lifecycle boundary: ' + text)
                symbols[text] = value
    require(all(name in symbols for name in names), 'Missing defined lifecycle array boundaries')
    for kind in ('init', 'fini'):
        start, end = symbols[f'__{kind}_array_start'], symbols[f'__{kind}_array_end']
        require(start <= end and start % 8 == 0 and (end-start) % 8 == 0,
                'Invalid lifecycle array range: ' + kind)
        require(any(p['type'] == 1 and p['vaddr'] <= start <= end <= p['vaddr'] + p['memsz']
                    for p in programs), 'Lifecycle array lies outside loaded memory: ' + kind)
    return {'status': 'passed', 'defined_boundaries': {k: hex(v) for k, v in symbols.items()}}


def validate_tls_layout(elf_path, oelf_path):
    """Ensure SELF conversion cannot underallocate the compiler's static TLS block."""
    data = elf_path.read_bytes()
    header, original = parse_elf(data)
    _, converted = parse_elf(oelf_path.read_bytes())
    source = [p for p in original if p['type'] == 7]
    target = [p for p in converted if p['type'] == 7]
    require(len(source) == len(target) and len(source) <= 1,
            'TLS program header is missing or duplicated after SELF conversion')
    if not source:
        return {'status': 'absent'}
    source, target = source[0], target[0]
    for field in ('offset', 'vaddr', 'filesz', 'memsz'):
        require(source[field] == target[field], 'SELF conversion changes TLS ' + field)
    for program in (source, target):
        alignment = program['align']
        require(alignment > 0 and alignment & (alignment - 1) == 0,
                'TLS alignment must be a positive power of two')
        require(program['filesz'] <= program['memsz'], 'TLS image exceeds its memory size')
        region(data, source['offset'], source['filesz'], 'Initialized TLS image')
    compiler_bytes = (source['memsz'] + source['align'] - 1) & -source['align']
    loader_bytes = (target['memsz'] + target['align'] - 1) & -target['align']
    require(loader_bytes >= compiler_bytes,
            'Converted TLS block is smaller than the compiler TLS block; static TLS offsets would escape it')
    # Increasing zero-only TLS padding is safe for our static executable, but
    # initialized data must remain at the same offset from the thread pointer.
    require(source['filesz'] == 0 or compiler_bytes == loader_bytes,
            'Converted TLS padding moves initialized data away from compiled static TLS offsets')
    require(header[11] == 64 and 0 < header[12] < 4096, 'Missing ELF section headers')
    sections = [unpack('<IIQQQQIIQQ', data, header[6] + i * 64, 'Section header')
                for i in range(header[12])]
    checked = 0
    for section in sections:
        if section[2] & 0x402 != 0x402 or not section[5]:
            continue
        checked += 1
        start, length = section[3], section[5]
        require(source['vaddr'] <= start and start + length <= source['vaddr'] + source['memsz'],
                'Allocated TLS section lies outside PT_TLS')
        if section[1] != 8:  # SHT_NOBITS represents zero-fill TLS.
            require(start + length <= source['vaddr'] + source['filesz'],
                    'Initialized TLS section lies outside the TLS file image')
            require(section[4] - source['offset'] == start - source['vaddr'],
                    'Initialized TLS section has an inconsistent file offset')
    return {'status': 'passed', 'compiler_alignment': source['align'],
            'loader_alignment': target['align'], 'initialized_bytes': source['filesz'],
            'memory_bytes': source['memsz'], 'compiler_block_bytes': compiler_bytes,
            'loader_block_bytes': loader_bytes, 'allocated_tls_sections': checked}


def validate_self(path, oelf=None, executable=False, auth_info=None):
    data = path.read_bytes()
    common = unpack('<4s4B', data, 0, 'SELF common header')
    require(common == (b'O\x15=\x1d', 0, 1, 1, 0x12), 'Unexpected fake SELF header')
    key, header_size, meta_size, file_size, count, flags = unpack(
        '<I2HQ2H4x', data, 8, 'SELF extended header')
    require(key == 0x101 and flags == 0x22, 'Unexpected fake SELF key/flags')
    require(file_size == len(data), 'SELF declared file size does not match')
    require(0 < count < 256 and count % 2 == 0, 'Invalid SELF segment entry count')
    entries = [unpack(SELF_ENTRY, data, 32 + i * 32, 'SELF entry')
               for i in range(count)]
    elf_base = 32 + count * 32
    h, programs = parse_elf(data, elf_base)
    require(h[0][7] == 9 and h[1] == (0xFE10 if executable else 0xFE18),
            'Unexpected Orbis ELF ABI/type')
    info_offset = elf_base + ((max(h[8], h[5] + h[9] * h[10]) + 15) & ~15)
    paid, ptype, app_version, fw_version, digest = unpack(
        '<4Q32s', data, info_offset, 'SELF authentication info')
    require(paid == 0x3800000000000011 and ptype == 1,
            'Expected OpenOrbis application authentication ID/fake SELF type')
    require(header_size >= info_offset + 64 and header_size + meta_size <= len(data),
            'SELF header/metadata size is inconsistent')
    signature = region(data, header_size + meta_size - 256, 256, 'SELF signature block')
    auth_result = {'status': 'not_required_for_this_file'}
    if auth_info is not None:
        require(len(auth_info) == 136, 'Expected 136-byte homebrew AUTHINFO')
        expected_signature = (struct.pack('<QQ', len(auth_info), paid) + auth_info[8:]).ljust(256, b'\0')
        require(signature == expected_signature,
                'Missing or incorrect homebrew SELF AUTHINFO; USB permissions are not configured')
        auth_result = {'status': 'passed', 'bytes': len(auth_info),
                       'sha256': hashlib.sha256(auth_info).hexdigest(),
                       'scope': 'Header matches pinned homebrew template; hardware permissions unverified'}
    original = oelf.read_bytes() if oelf else None
    if original is not None:
        original_header, original_programs = parse_elf(original)
        require(h == original_header and programs == original_programs,
                'Embedded ELF headers differ from the OELF')
        require(digest == hashlib.sha256(original).digest(),
                'SELF whole-OELF authentication digest does not match')
    stored = []
    seen = set()
    ranges = []
    for index in range(0, count, 2):
        meta, segment = entries[index], entries[index + 1]
        properties, offset, length, memory = segment
        program_index = properties >> 20
        require(program_index < len(programs) and program_index not in seen,
                'SELF segment references an invalid/duplicate program header')
        seen.add(program_index)
        p = programs[program_index]
        require(p['type'] in (1, 0x61000010, 0x61000000, 0x6FFFFF00),
                'Unexpected stored SELF segment type')
        require(properties & 0x800 and not properties & 0xA,
                'Expected uncompressed, unencrypted fake SELF segment')
        require(length == memory == p['filesz'], 'SELF/OELF segment sizes differ')
        payload = region(data, offset, length, 'Stored SELF segment')
        require(offset >= header_size + meta_size and offset % 16 == 0,
                'SELF segment overlaps metadata or is not aligned')
        metadata = region(data, meta[1], meta[2], 'SELF digest table')
        require(meta[2] == meta[3] == ((length + 0x3FFF) // 0x4000) * 32,
                'SELF fake digest table size is inconsistent')
        # Pinned OpenOrbis make_fself intentionally writes EMPTY_DIGEST tables.
        require(not any(metadata), 'Unexpected nonzero fake SELF digest table')
        ranges.extend(((meta[1], meta[1] + meta[2]), (offset, offset + length)))
        if original is not None:
            require(payload == region(original, p['offset'], p['filesz'], 'OELF segment'),
                    'SELF stored bytes differ from the OELF')
        stored.append({'program_index': program_index, 'type': hex(p['type']),
                       'bytes': length, 'matches_oelf': original is not None})
    expected = {i for i, p in enumerate(programs)
                if p['type'] in (1, 0x61000010, 0x61000000, 0x6FFFFF00)}
    require(seen == expected, 'SELF omits a required stored ELF segment')
    ordered_ranges = sorted(ranges)
    require(all(a[1] <= b[0] for a, b in zip(ordered_ranges, ordered_ranges[1:])),
            'SELF stored segments overlap')
    return {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest(),
            'authentication_id': hex(paid), 'fake_program_type': ptype,
            'firmware_version': hex(fw_version), 'application_version': hex(app_version),
            'whole_oelf_digest_checked': original is not None,
            'homebrew_authinfo': auth_result,
            'fake_block_digest_tables': 'zero placeholders, per OpenOrbis',
            'stored_segments': stored}


def validate_oelf(path):
    data = path.read_bytes()
    h, programs = parse_elf(data)
    require(h[0][7] == 9 and h[1] == 0xFE10, 'Expected Orbis executable ELF')
    for p in programs:
        region(data, p['offset'], p['filesz'], 'OELF segment')
    mapped = [p for p in programs if p['type'] in (1, 0x61000010)]
    for p in mapped:
        require(p['align'] == 0x4000 and p['offset'] % 0x4000 == 0
                and p['vaddr'] % 0x4000 == 0, 'Mapped ELF segment is not PS4 page aligned')
        require(p['filesz'] <= p['memsz'], 'ELF file segment exceeds its memory size')
    require(any(p['flags'] & 1 and p['vaddr'] <= h[4] < p['vaddr'] + p['memsz']
                for p in mapped), 'Entry point is outside executable memory')
    mapped = sorted(mapped, key=lambda p: p['vaddr'])
    require(all(a['vaddr'] + ((a['memsz'] + 0x3FFF) & ~0x3FFF) <= b['vaddr']
                for a, b in zip(mapped, mapped[1:])), 'Mapped ELF regions overlap')
    process = [p for p in programs if p['type'] == 0x61000001]
    require(len(process) == 1, 'Executable must have one process-parameter segment')
    proc = process[0]
    process_size, magic = unpack('<QI', data, proc['offset'], 'Process parameters')
    require(process_size == proc['filesz'] and magic == 0x4942524F,
            'Orbis process parameters have invalid size/magic')
    interpreter = [p for p in programs if p['type'] == 3]
    require(len(interpreter) == 1 and region(data, interpreter[0]['offset'],
            interpreter[0]['filesz'], 'Interpreter') == b'/libexec/ld-elf.so.1\0',
            'Unexpected Orbis interpreter')
    dynamic = [p for p in programs if p['type'] == 2]
    dynlib = [p for p in programs if p['type'] == 0x61000000]
    require(len(dynamic) == len(dynlib) == 1, 'Missing/duplicate Orbis dynamic metadata')
    dynamic, dynlib = dynamic[0], dynlib[0]
    require(dynamic['filesz'] % 16 == 0, 'Malformed dynamic table size')
    tags = [unpack('<QQ', data, dynamic['offset'] + i * 16, 'Dynamic tag')
            for i in range(dynamic['filesz'] // 16)]
    require(tags and tags[-1][0] == 0, 'Dynamic table is not NULL terminated')
    values = dict(tags)
    for tag in (0x61000035, 0x61000037, 0x61000039, 0x6100003F, 0x6100003B):
        require(tag in values, 'Missing SCE dynamic table tag ' + hex(tag))
    string_start, string_size = values[0x61000035], values[0x61000037]
    string_table = region(region(data, dynlib['offset'], dynlib['filesz'], 'DYNLIBDATA'),
                          string_start, string_size, 'SCE string table')
    def name(offset):
        require(0 <= offset < len(string_table), 'SCE string reference is out of bounds')
        end = string_table.find(b'\0', offset)
        require(end >= 0, 'SCE string is not NULL terminated')
        return string_table[offset:end].decode('ascii')
    needed = [name(value) for tag, value in tags if tag == 1]
    expected = {'libkernel.prx', 'libSceVideoOut.prx', 'libScePad.prx', 'libSceUserService.prx'}
    shell_exit_modules = expected | {'libSceSysmodule.prx', 'libSceSystemService.prx'}
    require(set(needed) in (expected, shell_exit_modules), 'Unexpected/missing diagnostic native import module')
    modules = {value >> 48: name(value & 0xFFFFFFFF)
               for tag, value in tags if tag == 0x6100000F}
    libraries = {value >> 48: name(value & 0xFFFFFFFF)
                 for tag, value in tags if tag == 0x61000015}
    require(set(modules.values()) == {n[:-4] for n in needed}
            and set(libraries.values()) == set(modules.values()), 'SCE import names are inconsistent')
    require(values[0x6100003B] == 24 and values[0x6100003F] % 24 == 0,
            'Malformed SCE symbol table size')
    count = values[0x6100003F] // 24
    symbols = region(region(data, dynlib['offset'], dynlib['filesz'], 'DYNLIBDATA'),
                     values[0x61000039], values[0x6100003F], 'SCE symbol table')
    alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-'
    def decode_id(value):
        result = 0
        for char in value:
            require(char in alphabet, 'Invalid SCE identifier encoding')
            result = result * 64 + alphabet.index(char)
        return result
    imports = 0
    for i in range(count):
        offset, info, other, section, value, size = unpack('<IBBHQQ', symbols, i * 24, 'SCE symbol')
        if offset == 0:
            continue
        nid = name(offset)
        require(re.fullmatch(r'[A-Za-z0-9+\-]{11}#[A-Za-z0-9+\-]+#[A-Za-z0-9+\-]+', nid),
                'Invalid SCE NID symbol format')
        _, library, module = nid.split('#')
        require(decode_id(library) in libraries and decode_id(module) in modules,
                'SCE symbol references an undefined library/module')
        imports += 1
    for offset_tag, size_tag in ((0x6100002F, 0x61000031), (0x61000029, 0x6100002D)):
        require(offset_tag in values and size_tag in values, 'Missing SCE relocation table')
        table = region(region(data, dynlib['offset'], dynlib['filesz'], 'DYNLIBDATA'),
                       values[offset_tag], values[size_tag], 'SCE relocations')
        require(len(table) % 24 == 0, 'Invalid SCE relocation size')
        for offset in range(0, len(table), 24):
            target, info, addend = unpack('<QQq', table, offset, 'SCE relocation')
            require(info >> 32 < count, 'Relocation symbol index is out of bounds')
            require(any(p['vaddr'] <= target and target + 8 <= p['vaddr'] + p['memsz']
                        for p in mapped), 'Relocation target is outside mapped memory')
    return {'entry_point': hex(h[4]), 'mapped_segments': mapped,
            'needed_modules': needed, 'validated_nid_symbols': imports,
            'process_parameters_bytes': process_size}


def parse_sfo(path):
    data = path if isinstance(path, bytes) else path.read_bytes()
    magic, version, key_base, value_base, count = unpack('<5I', data, 0, 'SFO header')
    require(magic == 0x46535000 and version == 0x101 and count < 1024, 'Invalid SFO header')
    values = {}
    for i in range(count):
        key, kind, length, capacity, offset = unpack('<HHIII', data, 20 + 16 * i, 'SFO entry')
        require(length <= capacity, 'SFO entry length exceeds capacity')
        start = key_base + key
        require(start < value_base, 'SFO key offset is invalid')
        end = data.find(b'\0', start, value_base)
        require(end >= 0, 'SFO key is not terminated')
        label = data[start:end].decode('ascii')
        require(label not in values, 'Duplicate SFO key')
        region(data, value_base + offset, capacity, 'SFO entry capacity')
        raw = region(data, value_base + offset, length, 'SFO entry data')
        if kind == 0x404:
            require(length == 4, 'Invalid integer SFO length')
            value = struct.unpack('<I', raw)[0]
        elif kind == 0x204:
            require(raw.endswith(b'\0'), 'SFO UTF-8 value is not terminated')
            value = raw.rstrip(b'\0').decode('utf-8')
        else:
            value = raw.hex()
        values[label] = value
    return values


def package_metadata(path, content_id, staged_sfo, staged_icon):
    """Read unencrypted SFO/icon entries, omitted by PkgTool's PFS extractor.

    Header/MetaEntry layouts match LibOrbisPkg/PKG/Pkg.cs and Entry.cs.
    Package cryptographic validation remains the responsibility of pkg_validate.
    """
    data = path.read_bytes()
    require(region(data, 0, 4, 'PKG magic') == b'\x7fCNT', 'Invalid PS4 PKG magic')
    packaged_id = region(data, 0x40, 48, 'PKG content ID').rstrip(b'\0').decode('ascii')
    require(packaged_id == content_id, 'PKG header content ID differs from GP4')
    count = unpack('>I', data, 0x10, 'PKG entry count')[0]
    table = unpack('>I', data, 0x18, 'PKG entry table offset')[0]
    require(0 < count < 4096, 'PKG entry count is invalid')
    region(data, table, count * 32, 'PKG entry table')
    entries = {}
    for i in range(count):
        entry_id, name, flags1, flags2, offset, size, pad1, pad2 = unpack(
            '>8I', data, table + i * 32, 'PKG entry')
        require(entry_id not in entries, 'Duplicate PKG metadata entry')
        payload = region(data, offset, size, 'PKG entry payload')
        if entry_id in (0x1000, 0x1200):
            require(not flags1 & 0x80000000, 'Expected unencrypted package SFO/icon')
            entries[entry_id] = payload
        else:
            entries[entry_id] = None
    require(0x1000 in entries and 0x1200 in entries, 'PKG omits SFO/icon entries')
    packaged_sfo = parse_sfo(entries[0x1000])
    require(all(packaged_sfo.get(key) == value for key, value in staged_sfo.items()),
            'PKG SFO changes a staged application field')
    require(entries[0x1200] == staged_icon, 'PKG icon differs from staging')
    return {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest(),
            'entry_count': count, 'sfo_application_fields_match': True,
            'generated_sfo_keys': sorted(set(packaged_sfo) - set(staged_sfo)),
            'icon_byte_match': True,
            'cryptographic_package_validation': 'performed separately by PkgTool'}, entries


def validate_package_stage(output, extract_directory):
    stage = output / 'package'
    gp4 = ET.parse(stage / 'diagnostic.gp4').getroot()
    package = gp4.find('./volume/package')
    require(package is not None, 'GP4 is missing package metadata')
    content_id = package.get('content_id', '')
    require(re.fullmatch(r'[A-Z]{2}\d{4}-[A-Z]{4}\d{5}_00-[A-Z0-9]{16}', content_id),
            'GP4 content ID format is invalid')
    sfo = parse_sfo(stage / 'sce_sys/param.sfo')
    require(sfo.get('CONTENT_ID') == content_id and sfo.get('TITLE_ID') == content_id[7:16],
            'SFO content/title IDs do not match GP4')
    expected_application = EXPECTED_APPLICATIONS.get(sfo.get('TITLE_ID'))
    require(expected_application is not None and content_id == expected_application[0]
            and sfo.get('TITLE') == expected_application[1] and sfo.get('CATEGORY') == 'gd'
            and sfo.get('APP_TYPE') == 1, 'Unexpected diagnostic/control application SFO fields')
    require(re.fullmatch(r'\d{1,2}\.\d{2}', str(sfo.get('APP_VER', ''))), 'Invalid SFO application version')
    require(isinstance(sfo.get('SYSTEM_VER'), int) and sfo['SYSTEM_VER'] <= 0x11000000,
            'SFO requires firmware newer than target 11.00')
    files = {}
    for item in gp4.findall('./files/file'):
        target, origin = item.get('targ_path', ''), item.get('orig_path', '')
        require(target and not target.startswith('/') and '\\' not in target
                and all(part not in ('', '.', '..') for part in target.split('/')),
                'Unsafe GP4 target path')
        require(target not in files, 'Duplicate GP4 target')
        source = Path(origin)
        if not source.is_absolute():
            source = stage / source
        require(source.is_file(), 'GP4 source is missing: ' + origin)
        destination = stage / target
        require(destination.is_file() and source.read_bytes() == destination.read_bytes(),
                'GP4 source does not match staged target: ' + target)
        files[target] = destination
    required = {'eboot.bin', 'sce_sys/param.sfo', 'sce_sys/icon0.png',
                'sce_sys/about/right.sprx', *EXPECTED_MODULES}
    if sfo['APP_VER'] in ('1.10', '1.11', '1.12', '1.13', '1.14', '1.15', '1.16', '1.17', '1.18', '1.19', '1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        required |= {'fixtures/java-base.modules', 'fixtures/LICENSE.txt', 'sce_sys/about/runtime-dependencies.txt'}
    if sfo['APP_VER'] in ('1.14', '1.15', '1.16', '1.17', '1.18', '1.19', '1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        required.add('libjava-NOTICES.txt')
    if sfo['APP_VER'] in ('1.18', '1.19', '1.20', '1.21', '1.22', '1.23', '1.24', '1.25', '1.26', '1.27', '1.28', '1.29'):
        required |= {'OpenJDK-LICENSE.txt', 'OpenJDK-ASSEMBLY_EXCEPTION.txt', 'OpenJDK-ADDITIONAL_LICENSE_INFO.txt'}
    if sfo['APP_VER'] in ('1.20','1.21','1.22','1.23','1.24','1.25','1.26','1.27','1.28','1.29'):
        required |= {'runtime/lib/modules', 'runtime/ps4-java-bootstrap-probe.jar', 'runtime/Ps4JavaBootstrapProbe.class'}
    require(required <= set(files), 'GP4 omits required files: ' + ', '.join(sorted(required - set(files))))
    modules = [validate_self(files[name]) for name in EXPECTED_MODULES]
    right = validate_self(files['sce_sys/about/right.sprx'])
    metadata, metadata_entries = package_metadata(output / (content_id + '.pkg'), content_id,
                                                  sfo, files['sce_sys/icon0.png'].read_bytes())
    extracted = []
    if extract_directory:
        base = extract_directory
        if (base / 'uroot').is_dir():
            base = base / 'uroot'
        for target, staged in files.items():
            actual = base / target
            metadata_id = {'sce_sys/param.sfo': 0x1000, 'sce_sys/icon0.png': 0x1200}.get(target)
            if actual.is_file():
                actual_data = actual.read_bytes()
                source = 'extracted PFS'
            else:
                require(metadata_id is not None, 'Extracted PKG file is missing: ' + target)
                actual_data = metadata_entries[metadata_id]
                source = 'PKG metadata entry (PFS extraction omits this file)'
            if target == 'sce_sys/param.sfo':
                # LibOrbisPkg injects package metadata such as PUBTOOLINFO.
                extracted_sfo = parse_sfo(actual_data)
                require(all(extracted_sfo.get(k) == v for k, v in sfo.items()),
                        'Extracted SFO changes a staged application field')
                comparison = 'application fields match; generated keys permitted'
            else:
                require(staged.read_bytes() == actual_data,
                        'Extracted PKG payload differs from staging: ' + target)
                comparison = 'byte-for-byte match'
            extracted.append({'path': target, 'comparison': comparison, 'source': source})
    return {'content_id': content_id, 'title_id': sfo['TITLE_ID'], 'application_version': sfo['APP_VER'],
            'system_version': hex(sfo['SYSTEM_VER']), 'gp4_file_count': len(files),
            'required_modules': modules, 'right_module': right, 'package_metadata': metadata,
            'extracted_files': extracted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/ps4'))
    parser.add_argument('--extract-dir', type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    report = {'schema': 1, 'status': 'failed', 'console_readiness': 'unverified',
              'scope': 'Static SELF/OELF and package payload structure; not executable loader compatibility.',
              'output_directory': str(output)}
    try:
        require(output.is_dir(), 'Output directory does not exist')
        report['lifecycle'] = validate_lifecycle(output / 'diagnostic.elf')
        report['oelf'] = validate_oelf(output / 'diagnostic.oelf')
        report['tls'] = validate_tls_layout(output / 'diagnostic.elf', output / 'diagnostic.oelf')
        auth_text = (Path(__file__).resolve().parents[1] / 'native/ps4/self-authinfo.hex').read_text(encoding='utf-8').strip()
        require(re.fullmatch(r'[0-9A-Fa-f]{272}', auth_text), 'Invalid pinned SELF AUTHINFO file')
        auth_lock = json.loads((Path(__file__).resolve().parents[1] / 'native/ps4/dependencies.lock.json').read_text(encoding='utf-8'))['selfAuthentication']
        require(hashlib.sha256(bytes.fromhex(auth_text)).hexdigest() == auth_lock['sha256'],
                'SELF AUTHINFO differs from the pinned upstream template')
        report['eboot'] = validate_self(output / 'package/eboot.bin', output / 'diagnostic.oelf', True, bytes.fromhex(auth_text))
        report['package_stage'] = validate_package_stage(output, args.extract_dir.resolve() if args.extract_dir else None)
        report['status'] = 'passed'
    except (OSError, ValueError, KeyError, IndexError, struct.error, ET.ParseError) as error:
        report['error'] = str(error)
    if output.is_dir():
        (output / 'artifact-structure.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'console_readiness': 'unverified',
                      'report': str(output / 'artifact-structure.json'), **({'error': report['error']} if 'error' in report else {})}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
