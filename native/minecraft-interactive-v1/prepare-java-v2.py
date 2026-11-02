"""Keep observation alive during progressing slow startup; record first title time."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
t=(HERE/'RealMinecraftStart.java').read_text().replace('int stable = 0; boolean worldBefore = false;','int stable = 0; boolean worldBefore = false, deadlineReported = false, firstTitle = false;')
t=t.replace('if (System.nanoTime() >= deadline) {','if (!deadlineReported && System.nanoTime() >= deadline) {').replace('                        return; // Native startup watchdog owns recovery; no Java forced exit.','                        deadlineReported = true; // Continue observing progressing startup; native recovery owns timeout.')
t=t.replace('                    if (++stable >= 25) {','                    if (!firstTitle) { firstTitle=true;event("actual_title_first_seen_no_loading_overlay",8); }\n                    if (++stable >= 25) {')
p=HERE/'v2/RealMinecraftStart.java';p.parent.mkdir();p.write_text(t)
t=(HERE/'build-reference.py').read_text().replace('minecraft-interactive-java-reference-v1','minecraft-interactive-java-reference-v2').replace("source=HERE/'RealMinecraftStart.java'","source=HERE/'v2/RealMinecraftStart.java'")
p=HERE/'build-reference-v2.py';assert not p.exists();p.write_text(t)
