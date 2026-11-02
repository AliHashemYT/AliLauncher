"""Collector compatibility exports; use build_fix_v2.py to build the candidate."""
from common import ROOT,HERE,LLVM,bind
JDK=ROOT/'.deps/jdk-17.0.16+8/bin'
def checked(row):assert bind(row['path'])==row;return __import__('pathlib').Path(row['path'])
