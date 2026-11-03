"""AliLauncher by AliHashemYT. Verify early hashes on the fully extracted PKG."""
import runpy
from pathlib import Path
source=Path(__file__).resolve().parents[1]/'game242/package.py'
text=runpy.run_path(str(source),run_name='derive243')['text'].replace('dev242','dev243').replace('2.42','2.43').replace('v242','v243').replace("'native/minecraft-263/game242'","'native/minecraft-263/game243'").replace("['game236','game237','game238','game239','game240','game241','game242']","['game236','game237','game238','game239','game240','game241','game242','game243']").replace('docs/minecraft263-dev243-stall.md','docs/minecraft263-dev243-early-contract.md')
anchor="    result=dict(schema=1,status='private_actual26_candidate_package_verified_not_PS4_executed'"
assert text.count(anchor)==1
text=text.replace(anchor,"    from contract import package_check\n    earlyContract=package_check(game,extract/'uroot')\n"+anchor)
text=text.replace('game263PayloadInputsMatch=True,','game263PayloadInputsMatch=True,earlyNativeHashChecksOnExtractedPackage=earlyContract,')
exec(compile(text,str(source)+'-derived243','exec'))
