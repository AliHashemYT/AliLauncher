"""Resume the unbuilt161 recipes after an ambiguous record-source anchor."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
t=(HERE/'prepare-delivery.py').read_text().replace('new.mkdir()','new.mkdir(exist_ok=True)').replace('fast.mkdir()','fast.mkdir(exist_ok=True)')
t=t.replace('memoryEvents=memory,associatedFatalError=', 'memoryEvents=memory,associatedFatalError=fatal_associated,fatalDetails=fatal_head,callbackScopeVerified=')
exec(compile(t,str(HERE/'prepare-delivery.py'),'exec'),dict(__file__=str(HERE/'prepare-delivery.py'),__name__='__main__'))
