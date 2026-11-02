"""Match upstream CompileJvm.gmk's x86_64 exclusion of x86_32 sources."""
from pathlib import Path
def amd64_source(path):
    return 'x86_32' not in Path(path).name
def amd64_member(member):
    return 'x86_32' not in member
