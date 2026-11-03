"""AliLauncher by AliHashemYT. Private2.39 package with retained source notices."""
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game238/package.py'
text=source.read_text(encoding='utf8').replace("'dev238'","'dev239'").replace("'2.38'","'2.39'").replace('build-v238','build-v239').replace('checks-v238','checks-v239').replace("'native/minecraft-263/game238'","'native/minecraft-263/game239'").replace("['game236','game237','game238']","['game236','game237','game238','game239']").replace("'docs/minecraft263-dev238-bootstrap.md'","'docs/minecraft263-dev239-resources.md'")
exec(compile(text,str(source)+'-derived239','exec'))
