"""AliLauncher - created and maintained by AliHashemYT. 2.83: made files go to D:, G: has no room left. Import it before common.output is used."""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'launcher-v251'))
import common


def output(name):
    path = Path('D:/PS4-Java-Builds/packages') / name / datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ')
    path.mkdir(parents=True); return path


common.output = output
