"""Use installed .NET runtime roll-forward, matching existing packaging tools."""
from pathlib import Path
import os,runpy
ROOT=Path(__file__).resolve().parents[2]
os.environ['OO_PS4_TOOLCHAIN']=str(ROOT/'.deps/openorbis-0.5.4')
os.environ['DOTNET_ROLL_FORWARD']='Major'
os.environ['PATH']=str(ROOT/'.deps/llvm-mingw-20250709-ucrt-x86_64/bin')+os.pathsep+os.environ.get('PATH','')
runpy.run_path(str(Path(__file__).with_name('package_fs_final.py')),run_name='__main__')
