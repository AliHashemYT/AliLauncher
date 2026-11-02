from pathlib import Path
HERE=Path(__file__).resolve().parent;p=HERE/'build-image-v3.py';assert not p.exists()
t=(HERE/'build-image-v2.py').read_text().replace('java-minecraft-world-image-v2','java-minecraft-world-image-v3')
assert t.count('[^{{]')==1 and t.count(r'\{{')==1
p.write_text(t.replace('[^{{]','[^{]').replace(r'\{{',r'\{'));print(str(p))
