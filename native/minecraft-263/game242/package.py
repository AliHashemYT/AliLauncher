"""AliLauncher by AliHashemYT. Actual-client bounded-observation candidate."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game241/package.py'
text=runpy.run_path(str(source),run_name='derive242')['text'].replace('dev241','dev242').replace('2.41','2.42').replace('v241','v242').replace("'native/minecraft-263/game241'","'native/minecraft-263/game242'").replace("['game236','game237','game238','game239','game240','game241']","['game236','game237','game238','game239','game240','game241','game242']").replace('docs/minecraft263-dev242-vma.md','docs/minecraft263-dev242-stall.md')
exec(compile(text,str(source)+'-derived242','exec'))
