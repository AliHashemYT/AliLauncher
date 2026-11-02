from pathlib import Path
HERE=Path(__file__).resolve().parent;p=HERE/'test-world-final-host.py';assert not p.exists()
t=(HERE/'test-world-reload-v2.py').read_text().replace('minecraft-world-reload-v2','minecraft-world-final-host-v1').replace('minecraft-interactive-java-reference-v2','minecraft-world-java-reference-v1')
p.write_text(t)
