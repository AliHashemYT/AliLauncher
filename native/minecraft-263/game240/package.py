"""AliLauncher by AliHashemYT. Full payload/source/notice extraction checks."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game239/package.py'
text=runpy.run_path(str(source),run_name='derive240')['text'].replace('dev239','dev240').replace('2.39','2.40').replace('v239','v240').replace("'native/minecraft-263/game239'","'native/minecraft-263/game240'").replace("['game236','game237','game238','game239']","['game236','game237','game238','game239','game240']").replace('docs/minecraft263-dev240-resources.md','docs/minecraft263-dev240-vulkan.md')
exec(compile(text,str(source)+'-derived240','exec'))
