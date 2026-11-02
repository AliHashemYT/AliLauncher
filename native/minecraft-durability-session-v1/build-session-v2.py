"""Use the final native reference's159 checks, retaining the first failed recipe."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
t=(HERE/'build-session.py').read_text();assert t.count("nr['checks']==158")==1
t=t.replace("nr['checks']==158","nr['checks']==159")
exec(compile(t,str(HERE/'build-session.py'),'exec'),dict(__file__=str(HERE/'build-session-v2.py'),__name__='__main__'))
