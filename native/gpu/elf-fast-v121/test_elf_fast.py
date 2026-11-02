"""Small real-ELF fixtures: compare legacy and fast results/errors exactly."""
import ast
import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest

import elf_fast

ROOT = Path(__file__).resolve().parents[3]
PRIVATE = Path('D:/PS4-Java-Builds/gpu-elf-fast-1.21')
VERSION = '1.21'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


legacy = load('elf_fast_test_frozen_package', ROOT/'native/gpu/window-delivery-v120/package.py')
PUBLIC_SOURCE = (ROOT/'scripts/verify-ps4-artifacts.py').read_text(encoding='utf-8')


def validator_context():
    wanted = ('require', 'region', 'unpack', 'parse_elf', 'validate_lifecycle')
    source = '\n\n'.join(ast.get_source_segment(PUBLIC_SOURCE, node)
                         for node in ast.parse(PUBLIC_SOURCE).body
                         if isinstance(node, ast.FunctionDef) and node.name in wanted)
    context = dict(struct=struct, ELF_HEADER='<16sHHIQQQIHHHHHH', PROGRAM_HEADER='<IIQQQQQQ')
    exec(compile(source, '<fixture-legacy-validator>', 'exec'), context)
    return context, source


class FastPackage(legacy.PackageBuild):
    def __init__(self):
        pass


elf_fast.install_package_class(FastPackage)


def fixture(*, string_suffix=b'\0', name_offsets=None, bad_symbol_size=False,
            bad_symbol_link=False, machine=62, section_entry_size=64,
            bad_relocation_size=False, section_name_suffix=b'\0',
            first_value=0x200, invalid_ascii=False):
    """A loaded ELF with symbols, duplicate symbols, dynamic symbols and RELA."""
    data = bytearray(128)
    shstr = b'\0.shstrtab\0.strtab\0.symtab\0.dynstr\0.dynsym\0.rela'+section_name_suffix
    names = [b'__init_array_start', b'__init_array_end', b'__fini_array_start', b'__fini_array_end',
             b'duplicate', b'duplicate', b'\xffinvalid' if invalid_ascii else b'last']
    strtab = b'\0'
    offsets = []
    for index, name in enumerate(names):
        offsets.append(len(strtab))
        strtab += name + (string_suffix if index == len(names)-1 else b'\0')
    if name_offsets:
        for index, offset in name_offsets.items():
            offsets[index] = offset(len(strtab)) if callable(offset) else offset
    symtab = b''.join(struct.pack('<IBBHQQ', offset, 0x12, 2, 1, value, index)
                      for index, (offset, value) in enumerate(zip(offsets,
                          (first_value, 0x208, 0x210, 0x218, 0x300, 0x308, 0x310))))
    dynstr = b'\0imported\0'
    dynsym = struct.pack('<IBBHQQ', 1, 0x12, 0, 0, 0, 0)
    rela = struct.pack('<QQq', 0x300, (1 << 32) | 8, -4)
    sections = [(0, 0, 0, 0, 0, 0, 0, 0, 0, 0)]
    for name, kind, payload, link, entry_size in (
        (b'.shstrtab', 3, shstr, 0, 0),
        (b'.strtab', 3, strtab, 0, 0),
        (b'.symtab', 2, symtab, 99 if bad_symbol_link else 2, 23 if bad_symbol_size else 24),
        (b'.dynstr', 3, dynstr, 0, 0),
        (b'.dynsym', 11, dynsym, 4, 24),
        (b'.rela', 4, rela, 3, 23 if bad_relocation_size else 24),
    ):
        offset = len(data)
        data.extend(payload)
        sections.append((shstr.index(name), kind, 0, 0, offset, len(payload), link, 0, 1, entry_size))
    shoff = len(data)
    data.extend(b''.join(struct.pack('<IIQQQQIIQQ', *s) for s in sections))
    ident = b'\x7fELF\x02\x01\x01' + b'\0'*9
    data[:64] = struct.pack('<16sHHIQQQIHHHHHH', ident, 3, machine, 1, 0, 64, shoff,
                            0, 64, 56, 1, section_entry_size, len(sections), 1)
    data[64:120] = struct.pack('<IIQQQQQQ', 1, 7, 0, 0, 0, len(data), 0x1000, 0x1000)
    return bytes(data)


def outcome(function, *args):
    try:
        return ('return', function(*args))
    except Exception as error:
        return ('raise', type(error).__name__, str(error))


class ExtractionTests(unittest.TestCase):
    def test_exact_python_slice_and_decode_behavior(self):
        tables = (b'', b'\0', b'a\0b\0', b'no terminator', b'abc\xff\0tail', b'\xffsuffix')
        offsets = (-10**100, -100, -2, -1, 0, 1, 2, 4, 100, 10**100, False, True)
        for table in tables:
            for offset in offsets:
                for errors in ('strict', 'replace'):
                    with self.subTest(table=table, offset=offset, errors=errors):
                        old = lambda: table[offset:].split(b'\0', 1)[0].decode('ascii', errors=errors)
                        self.assertEqual(outcome(old), outcome(elf_fast.bounded_ascii_name, table, offset, errors))

    def test_changed_algorithm_anchors_fail_closed(self):
        with self.assertRaisesRegex(ValueError, 'anchor changed'):
            elf_fast.accelerate_lifecycle_source('def validate_lifecycle(path): return {}')
        class FrozenTarget(legacy.PackageBuild):
            pass
        with self.assertRaisesRegex(ValueError, 'reserved for a new 1.21'):
            elf_fast.install_package_class(FrozenTarget)


class ElfTests(unittest.TestCase):
    def setUp(self):
        PRIVATE.mkdir(parents=True, exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(prefix='fixtures-', dir=PRIVATE)
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)/'fixture.elf'
        self.original, source = validator_context()
        self.fast, _ = validator_context()
        elf_fast.install_validator(self.fast, source)

    def tables(self, cls, validator):
        instance = object.__new__(cls)
        instance.elf, instance.validator = self.path, validator
        return instance.source_elf_tables()

    def test_entire_table_schema_and_values_match(self):
        cases = ({}, {'string_suffix': b''}, {'section_name_suffix': b''},
                 {'name_offsets': {6: lambda n: n}}, {'name_offsets': {6: 0xffffffff}},
                 {'invalid_ascii': True}, {'machine': 0}, {'bad_symbol_size': True},
                 {'bad_symbol_link': True}, {'bad_relocation_size': True})
        for options in cases:
            with self.subTest(options=options):
                self.path.write_bytes(fixture(**options))
                self.assertEqual(outcome(self.tables, legacy.PackageBuild, self.original),
                                 outcome(self.tables, FastPackage, self.fast))

    def test_lifecycle_results_and_malformed_bounds_match(self):
        cases = ({}, {'string_suffix': b''}, {'invalid_ascii': True},
                 {'name_offsets': {6: lambda n: n}}, {'name_offsets': {6: 0xffffffff}},
                 {'first_value': 0}, {'first_value': 0x201}, {'first_value': 0x220},
                 {'first_value': 0x1000}, {'machine': 0}, {'section_entry_size': 63},
                 {'bad_symbol_size': True}, {'bad_symbol_link': True})
        for options in cases:
            with self.subTest(options=options):
                self.path.write_bytes(fixture(**options))
                self.assertEqual(outcome(self.original['validate_lifecycle'], self.path),
                                 outcome(self.fast['validate_lifecycle'], self.path))
        for length in (0, 63, 64, 119, 128, len(fixture())-1):
            with self.subTest(truncate=length):
                self.path.write_bytes(fixture()[:length])
                self.assertEqual(outcome(self.original['validate_lifecycle'], self.path),
                                 outcome(self.fast['validate_lifecycle'], self.path))

    def test_installer_idempotent_and_frozen_classes_untouched(self):
        self.assertIs(elf_fast.install_package_class(FastPackage), FastPackage)
        installed = self.fast['validate_lifecycle']
        self.assertIs(elf_fast.install_validator(self.fast), installed)
        self.assertNotIn('bounded_ascii_name', legacy.base.PackageBuild.source_elf_tables.__code__.co_names)
        self.assertNotIn('accelerate_lifecycle_source', legacy.PackageBuild.private_validator.__code__.co_names)

    def test_generated_private_validator_stays_standalone_and_bound(self):
        instance = object.__new__(FastPackage)
        instance.out = Path(self.directory.name)
        instance.report, instance.inputs = {}, {}
        context = instance.private_validator()
        generated = Path(instance.report['privateValidator']['path'])
        self.assertEqual(legacy.binding(generated), instance.report['privateValidator'])
        self.assertEqual(instance.inputs[str(generated.resolve())], instance.report['privateValidator'])
        self.assertIn('bounded_ascii_name', context['validate_lifecycle'].__code__.co_names)
        self.assertIn("value != 0 or text in ('__fini_array_start', '__fini_array_end')", generated.read_text())
        self.path.write_bytes(fixture())
        self.assertEqual(context['validate_lifecycle'](self.path), self.original['validate_lifecycle'](self.path))
        # A fresh stage exec supports the already-fast, hash-bound source too.
        second = {}
        exec(compile(generated.read_text(), str(generated), 'exec'), second)
        elf_fast.install_validator(second)
        self.assertEqual(second['validate_lifecycle'](self.path), context['validate_lifecycle'](self.path))


if __name__ == '__main__':
    unittest.main(verbosity=2)
