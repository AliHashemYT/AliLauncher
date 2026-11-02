"""Stable entrypoint for the strict 1.67 collector; no automatic invocation."""
from pathlib import Path
import runpy
if __name__=='__main__':runpy.run_path(str(Path(__file__).with_name('collect.py')),run_name='__main__')
