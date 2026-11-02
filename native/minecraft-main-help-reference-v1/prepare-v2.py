"""Retain the32MiB failure; change only the host maximum heap for comparison."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;target=HERE/'run-v2.py';assert not target.exists()
text=(HERE/'run.py').read_text().replace('minecraft-main-help-host-reference-v1','minecraft-main-help-host-reference-v2')
assert text.count("'-Xmx32m'")==1;text=text.replace("'-Xmx32m'","'-Xmx128m'")
text=text.replace("classpathEntryCount=len(jars)","hostMaximumHeapMiB=128,previous32MiBAttempt='artifacts/minecraft-main-help-host-reference-v1.json',classpathEntryCount=len(jars)")
target.write_text(text);print(target)
