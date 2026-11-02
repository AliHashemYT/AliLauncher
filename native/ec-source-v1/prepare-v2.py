"""Preserve the failed Windows log-path attempt; select a relative log path."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent


def binding(path):
    path = Path(path).resolve()
    with path.open('rb') as file:
        sha = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(path=str(path), bytes=path.stat().st_size, sha256=sha)


original = HERE / 'build.py'
replacement = HERE / 'build-v2.py'
failure = ROOT / 'artifacts/java-ec-source-v1-host-launch-failed.json'
assert not replacement.exists() and not failure.exists()
log = Path('D:/PS4-Java-Builds/java-ec-source-v1/run-20261019T231703435444Z/execute-source-patched-host-provider.log')
assert 'Invalid -Xlog option' in log.read_text() and 'Could not create the Java Virtual Machine' in log.read_text()
failure.write_text(json.dumps(dict(
    schema=1, status='host_launch_failed_before_source_provider_execution',
    recordedAtUtc=datetime.now(timezone.utc).isoformat(), recipe=binding(original),
    log=binding(log), hostProviderExecuted=False, consoleTested=False,
    cause='The Windows Java launcher rejected an escaped absolute drive path in -Xlog. The compiled source module is not changed by the repair.',
), indent=2)+'\n')
text = original.read_text()
old = "str(class_log).replace('\\\\', '/').replace(':', '\\\\:')"
assert text.count(old) == 1
text = text.replace(old, 'class_log.name')
assert text.count("Path('D:/PS4-Java-Builds/java-ec-source-v1')") == 1
text = text.replace("Path('D:/PS4-Java-Builds/java-ec-source-v1')", "Path('D:/PS4-Java-Builds/java-ec-source-v2')")
anchor = '    bind(__file__)\n'
assert text.count(anchor) == 1
text = text.replace(anchor, anchor + "    bind(HERE/'build.py'); bind(ROOT/'artifacts/java-ec-source-v1-host-launch-failed.json')\n")
replacement.write_text(text)
print(json.dumps(dict(failedAttempt=str(failure), selectedRecipe=str(replacement))))
