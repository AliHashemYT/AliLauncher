"""Retain failures; compare the same host attempt with the missing ZIP provider."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;target=HERE/'run-v3.py';assert not target.exists()
text=(HERE/'run-v2.py').read_text().replace('minecraft-main-help-host-reference-v2','minecraft-main-help-host-reference-v3')
assert text.count("java.desktop,jdk.unsupported'")==2
text=text.replace("java.desktop,jdk.unsupported'","java.desktop,jdk.unsupported,jdk.zipfs'")
text=text.replace('hostMaximumHeapMiB=128,',"hostMaximumHeapMiB=128,hostZipFileSystemModuleAdded=True,previous128MiBWithoutZipfsAttempt='artifacts/minecraft-main-help-host-reference-v2.json',")
target.write_text(text);print(target)
