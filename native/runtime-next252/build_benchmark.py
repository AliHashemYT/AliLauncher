"""AliLauncher by AliHashemYT: expanded native regression of physical251 fault."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'native/runtime-next251'))

def main():
    source=ROOT/'native/runtime-next251/build_benchmark.py';text=source.read_text(encoding='utf8')
    for old,new in [('alilauncher-c2-prx251.json','alilauncher-c2-prx252.json'),('c2-benchmark251','c2-benchmark252'),('alilauncher-c2-benchmark251.json','alilauncher-c2-benchmark252.json'),('C2Benchmark251.java','C2Benchmark252.java'),('C2Benchmark251','C2Benchmark252')]:text=text.replace(old,new)
    text=text.replace('C2_251_','C2_252_')
    # __file__ is the new source directory: workload and native driver are
    # owned by this revision. The original build recipe is kept read-only.
    exec(compile(text,str(source),'exec'),{'__name__':'__main__','__file__':str(Path(__file__).resolve())})
if __name__=='__main__':main()
