"""AliLauncher by AliHashemYT. Package the exact verified VMA derivative."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game240/package.py'
text=runpy.run_path(str(source),run_name='derive241')['text'].replace('dev240','dev241').replace('2.40','2.41').replace('v240','v241').replace("'native/minecraft-263/game240'","'native/minecraft-263/game241'").replace("['game236','game237','game238','game239','game240']","['game236','game237','game238','game239','game240','game241']").replace('docs/minecraft263-dev241-vulkan.md','docs/minecraft263-dev241-vma.md')
exec(compile(text,str(source)+'-derived241','exec'))
