"""Immutable, reversible Zero fast-leaf candidate; no Java image/JNI changes."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
def main():
 source=HERE/'zero-fastbits';out=HERE/'zero-fastbits-v2';assert not out.exists()
 for p in source.rglob('*'):
  if not p.is_file():continue
  t=p.read_text(encoding='utf-8')
  if p.name=='zeroInterpreter_zero.cpp':
   marker='int ZeroInterpreter::bit_conversion_entry('
   control='''// Changed only by the bootstrap, synchronously before the game starts.
// Volatile prevents folding either benchmark arm away. This is a preflight
// A/B control, not a concurrent application setting or a Java/JNI API.
static volatile int ps4java_zero_fastbits_enabled = 1;
extern "C" int ps4java_zero_fastbits_set_enabled(int enabled) {
  int previous = ps4java_zero_fastbits_enabled;
  ps4java_zero_fastbits_enabled = enabled != 0;
  return previous;
}
extern "C" int ps4java_zero_fastbits_get_enabled() {
  return ps4java_zero_fastbits_enabled;
}

'''
   assert t.count(marker)==1;t=t.replace(marker,control+marker)
   assert t.count('if (!UseFastEmptyMethods ||')==1
   t=t.replace('if (!UseFastEmptyMethods ||','if (!ps4java_zero_fastbits_enabled || !UseFastEmptyMethods ||')
  q=out/p.relative_to(source);q.parent.mkdir(parents=True,exist_ok=True);q.write_text(t,encoding='utf-8')
 bits=(HERE/'FloatBitsProbe.java').read_text(encoding='utf-8')
 bits=bits.replace('private static volatile long sink;', '''private static volatile long sink;
    private static volatile long lastRaw, lastBuffer, lastSum;
    private static volatile int lastCount;
    public static long lastRawBitRoundtripNs(){return lastRaw;}
    public static long lastDirectBufferPutFloatNs(){return lastBuffer;}
    public static long lastChecksum(){return lastSum;}
    public static int lastChecks(){return lastCount;}''')
 bits=bits.replace('int checks=0;', 'lastRaw=lastBuffer=lastSum=0;lastCount=0;int checks=0;')
 bits=bits.replace('long bufferNs=System.nanoTime()-before;sink=sum;', 'long bufferNs=System.nanoTime()-before;sink=sum;\n        if(rawNs<=0||bufferNs<=0||sum!=9516446150656L)throw new AssertionError("benchmark integrity");\n        lastRaw=rawNs;lastBuffer=bufferNs;lastSum=sum;lastCount=checks;')
 (out/'FloatBitsProbe.java').write_text(bits,encoding='utf-8')
 print(out)
if __name__=='__main__':main()
