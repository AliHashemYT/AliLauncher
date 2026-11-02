"""Keep the initial module snapshot immutable; link from a new final JMOD set."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;target=HERE/'build-v2.py';assert not target.exists()
text=(HERE/'build.py').read_text().replace('java-zipfs-image-v1','java-zipfs-image-v2')
before="    shutil.copyfile(updated,jmods/'java.base.jmod');bind(jmods/'java.base.jmod')"
after="""    final_jmods=out/'final-jmods';final_jmods.mkdir()
    for initial in sorted(jmods.glob('*.jmod')):
        source=updated if initial.name=='java.base.jmod' else initial
        shutil.copyfile(source,final_jmods/initial.name);bind(final_jmods/initial.name)
    jmods=final_jmods"""
assert text.count(before)==1;text=text.replace(before,after);target.write_text(text);print(target)
