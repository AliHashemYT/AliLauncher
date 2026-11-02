"""Private Java/GPU validator using the bound public project structural algorithms."""

import hashlib,json,re,struct

from pathlib import Path

ELF_HEADER='<16sHHIQQQIHHHHHH'

PROGRAM_HEADER='<IIQQQQQQ'

SELF_ENTRY='<4Q'

def bounded_ascii_name(table, offset, errors='strict'):
    """Equal to table[offset:].split(b'\\0', 1)[0].decode('ascii', errors).

    Normalize exactly as a Python slice, including negative and past-end
    integers. An absent NUL consumes the suffix, preserving legacy behavior.
    Existing validator bounds checks are intentionally left at their call sites.
    Only the name bytes, rather than the entire remaining table, are copied.
    """
    start = slice(offset, None).indices(len(table))[0]
    end = table.find(b'\0', start)
    return table[start:len(table) if end == -1 else end].decode('ascii', errors=errors)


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
            text = bounded_ascii_name(table, name, errors='replace')
            if text in names:
                require(index != 0 and (value != 0 or text in ('__fini_array_start', '__fini_array_end')), 'Undefined lifecycle boundary: ' + text)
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

def validate_oelf(path, expected_modules=None):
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
    # Standalone direct-Vulkan probe: the five source-built SDK imports only.
    expected = set(expected_modules) if expected_modules is not None else {'libkernel.prx','libSceGnmDriver.prx','libSceVideoOut.prx','libSceSystemService.prx','libSceSysmodule.prx'}
    require(set(needed) == expected and len(needed) == len(expected), 'Unexpected/missing isolated native probe import module')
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
