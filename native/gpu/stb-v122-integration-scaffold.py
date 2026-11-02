"""Create private 1.22 delivery/test copies; never change a frozen predecessor."""
from pathlib import Path

root=Path(__file__).resolve().parents[2]
for folder,names in (
    ('window-delivery',('package.py','stage.py','record.py','schema-reference.py')),
    ('audio',('test-link.py','test-scoped-link.py','test-startup-link.py','test-dispatch-link.py','test-shutdown.py','test-tls.py')),
    ('elf-fast',('elf_fast.py',)),
):
    source=root/'native/gpu'/f'{folder}-v121'
    dest=root/'native/gpu'/f'{folder}-v122';dest.mkdir(exist_ok=True)
    for name in names:
        target=dest/name
        assert not target.exists(),target
        text=(source/name).read_text().replace('1.21','1.22').replace('v121','v122').replace('elf_fast_121','elf_fast_122')
        # This patched OpenAL library is unchanged in1.22. Its exact compiled
        # source and production error tests retain their original bindings.
        for stem in ('gpu-openal-semaphore-build-','gpu-openal-semaphore-reference-'):
            text=text.replace(stem+'1.22.json',stem+'1.21.json')
        text=text.replace('native/gpu/openal-v122','native/gpu/openal-v121')
        text=text.replace('gpu-elf-fast-reference-1.22.json','gpu-elf-fast-reference-1.21.json')
        target.write_text(text)
print('Private1.22 scaffold created')
