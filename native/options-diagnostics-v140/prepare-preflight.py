"""Create an isolated early metadata-only gate check; no upload cache."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];target=Path(__file__).with_name('preflight-metadata-v1.py');assert not target.exists()
text=(ROOT/'native/tcp-diagnostics-v139/preflight-metadata-v1.py').read_text().replace('1.39','@NEW@').replace('1.38','1.39').replace('@NEW@','1.40').replace('v139','v140')
text=text.replace('tcp','options').replace('TCP','socket-option')
target.write_text(text);print(target)
