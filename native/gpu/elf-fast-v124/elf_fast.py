"""Bounded ELF name extraction for opt-in, new GPU 1.24 builds only.

The original algorithms stay on disk. Installers copy their function source and
change only the three string-extraction expressions named below. In particular,
they do not add/remove bounds checks or change strict/replacement decoding.
"""
import ast
import inspect
from pathlib import Path
import textwrap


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


BOUNDED_NAME_SOURCE = inspect.getsource(bounded_ascii_name)
_TABLE_ANCHORS = (
    ("names[item[0]:].split(b'\\0', 1)[0].decode('ascii')",
     "bounded_ascii_name(names, item[0])"),
    ("strings[item[0]:].split(b'\\0', 1)[0].decode('ascii', errors='strict')",
     "bounded_ascii_name(strings, item[0], errors='strict')"),
)
_LIFECYCLE_ANCHOR = (
    "table[name:].split(b'\\0', 1)[0].decode('ascii', errors='replace')",
    "bounded_ascii_name(table, name, errors='replace')",
)


def _replace_exact(source, anchors):
    for old, new in anchors:
        if source.count(old) != 1:
            raise ValueError('ELF fast extraction source anchor changed: ' + old)
        source = source.replace(old, new)
    return source


def accelerate_lifecycle_source(source):
    """Adapt one validate_lifecycle definition; preserve all its other code."""
    return _replace_exact(source, (_LIFECYCLE_ANCHOR,))


def _function_source(source, name):
    nodes = [n for n in ast.parse(source).body
             if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(nodes) != 1:
        raise ValueError('Expected exactly one ELF helper: ' + name)
    return ast.get_source_segment(source, nodes[0])


def install_validator(context, source_text=None):
    """Replace context['validate_lifecycle'] for an exec-loaded stage validator.

    This is an in-memory override; it never writes/rebinds a frozen validator.
    source_text can be the entire generated validator or the lifecycle function.
    With no explicit source, read its original code filename. Repeated calls on
    an installed context are harmless. A generated 1.24 validator already using
    bounded_ascii_name is accepted only when its helper body matches ours.
    """
    function = context['validate_lifecycle']
    if getattr(function, '_elf_fast_v124', False):
        return function
    filename = function.__code__.co_filename
    if source_text is None:
        source_text = Path(filename).read_text(encoding='utf-8')
    source = _function_source(source_text, 'validate_lifecycle')
    if _LIFECYCLE_ANCHOR[0] in source:
        source = accelerate_lifecycle_source(source)
    elif source.count(_LIFECYCLE_ANCHOR[1]) == 1:
        actual = _function_source(source_text, 'bounded_ascii_name')
        if ast.dump(ast.parse(actual)) != ast.dump(ast.parse(BOUNDED_NAME_SOURCE)):
            raise ValueError('Changed generated bounded ELF name helper')
    else:
        raise ValueError('ELF fast lifecycle extraction source anchor changed')
    context['bounded_ascii_name'] = bounded_ascii_name
    exec(compile(source, filename + '::elf-fast-v124', 'exec'), context)
    context['validate_lifecycle']._elf_fast_v124 = True
    return context['validate_lifecycle']


def install_package_class(package_class):
    """Opt a NEW 1.24 PackageBuild class into both efficient parsing paths.

    Call once after the new class is defined and before constructing a builder.
    Only that class's attributes change; inherited/frozen classes stay untouched.
    The private-validator generator embeds the small helper before binding its
    generated file, so the saved validator remains standalone and hash bound.
    The caller should bind this module as an additional packaging input.
    """
    if package_class.__dict__.get('_elf_fast_v124_installed', False):
        return package_class
    if package_class.__init__.__globals__.get('VERSION') != '1.24':
        raise ValueError('ELF fast installer is reserved for a new 1.24 package class')
    original_tables = package_class.source_elf_tables
    source = textwrap.dedent(inspect.getsource(original_tables))
    source = _replace_exact(source, _TABLE_ANCHORS)
    context = dict(original_tables.__globals__, bounded_ascii_name=bounded_ascii_name)
    exec(compile(source, str(Path(__file__)) + '::source_elf_tables', 'exec'), context)
    tables_method = context['source_elf_tables']

    original_generator = package_class.private_validator
    source = textwrap.dedent(inspect.getsource(original_generator))
    # The generator retains its existing lifecycle empty-fini/import adaptations.
    # Change extraction after those adaptations and embed a standalone helper.
    source = _replace_exact(source, (
        ('for name in functions:',
         'parts.append(BOUNDED_NAME_SOURCE)\n    for name in functions:'),
        ('parts.append(body)',
         "parts.append(accelerate_lifecycle_source(body) if name == 'validate_lifecycle' else body)"),
    ))
    context = dict(original_generator.__globals__,
                   BOUNDED_NAME_SOURCE=BOUNDED_NAME_SOURCE,
                   accelerate_lifecycle_source=accelerate_lifecycle_source)
    exec(compile(source, str(Path(__file__)) + '::private_validator', 'exec'), context)
    # Commit both adaptations only after every anchor and compilation passed.
    package_class.source_elf_tables = tables_method
    package_class.private_validator = context['private_validator']
    package_class._elf_fast_v124_installed = True
    return package_class
