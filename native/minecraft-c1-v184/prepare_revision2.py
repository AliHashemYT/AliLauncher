from pathlib import Path
import shutil
HERE=Path(__file__).parent
dest=HERE/'r2';assert not dest.exists();dest.mkdir()
for p in HERE.glob('*.java'):shutil.copyfile(p,dest/p.name)
t=(HERE/'build_streaming.py').read_text().replace('minecraft-c1-build-1.84-v1.json','minecraft-c1-build-1.84-v2.json')
t=t.replace("java=[p for p in HERE.glob(","java=[p for p in (HERE/'r2').glob(")
needle=" run([JDK/'javac.exe'"
assert t.count(needle)==1
t=t.replace(needle," snapshot=out/'java-source';snapshot.mkdir();copied=[]\n for source in java:\n  dest=snapshot/source.name;dest.write_bytes(source.read_bytes());copied.append(dest)\n java=copied\n"+needle)
(HERE/'build_streaming_v2.py').write_text(t)
