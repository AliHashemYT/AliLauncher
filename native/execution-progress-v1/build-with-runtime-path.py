"""Run the preserved builder with its compiler runtime DLLs discoverable."""
from pathlib import Path
import os,runpy
root=Path(__file__).resolve().parents[2]
os.environ['PATH']=str(root/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+os.environ.get('PATH','')
runpy.run_path(str(Path(__file__).with_name('build.py')),run_name='__main__')
