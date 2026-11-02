"""Generate independent golden vectors for the original deterministic kernels."""
from pathlib import Path
HERE=Path(__file__).parent;M=(1<<64)-1
def rol(x,n):return ((x<<n)|(x>>(64-n)))&M
def ror(x,n):return ((x>>n)|(x<<(64-n)))&M
data=[((i*0x9e3779b97f4a7c15)^0x243f6a8885a308d3)&M for i in range(4096)]
def kernel(kind,x,n):
 for i in range(n):
  if kind==0:x=(rol(x^0x9e3779b97f4a7c15,13)*1664525+1013904223)&M
  elif kind==1:x=((ror(x,7)+0x5bd1e995 if x&1 else rol(x,9)^0x27d4eb2d)+i)&M
  else:x=(rol(x^data[i&4095],11)+i)&M
 return x
counts=[0,1,2,3,7,31,256,4096];seeds=[0,1,M,0x89abcdef01234567]
vectors=[[[kernel(k,s,n) for n in counts] for s in seeds] for k in range(3)]
golden='{'+','.join('{'+','.join('{'+','.join('0x%016xL'%v for v in row)+'}' for row in group)+'}' for group in vectors)+'}'
expected=[kernel(k,0x89abcdef01234567,16384)^kernel(k,0x89abcdef01234566,16384) for k in range(3)]
source='''/* Original arithmetic/branch/L1-read kernels. This is not a Java JIT. */
public final class JitArithmeticBenchmark {
 private static final int ITERATIONS=16384,REPETITIONS=2;
 private static final long[] DATA=new long[4096];
 private static final long[] SEEDS={0L,1L,-1L,0x89abcdef01234567L};
 private static final int[] COUNTS={0,1,2,3,7,31,256,4096};
 private static final long[][][] GOLDEN=@GOLDEN@;
 private static final long[] EXPECTED={@EXPECTED@};
 private static volatile long sink;
 static {for(int i=0;i<DATA.length;i++)DATA[i]=((long)i*0x9e3779b97f4a7c15L)^0x243f6a8885a308d3L;}
 private static long kernel(int kind,long x,int count){
  for(int i=0;i<count;i++){
   if(kind==0){x^=0x9e3779b97f4a7c15L;x=Long.rotateLeft(x,13);x=x*1664525L+1013904223L;}
   else if(kind==1){if((x&1L)!=0)x=Long.rotateRight(x,7)+0x5bd1e995L;else x=Long.rotateLeft(x,9)^0x27d4eb2dL;x+=i;}
   else{x^=DATA[i&4095];x=Long.rotateLeft(x,11);x+=i;}
  }
  return x;
 }
 public static int run(){
  long begun=System.nanoTime();int checks=0;
  for(int k=0;k<3;k++)for(int s=0;s<SEEDS.length;s++)for(int n=0;n<COUNTS.length;n++){
   long actual=kernel(k,SEEDS[s],COUNTS[n]);if(actual!=GOLDEN[k][s][n])throw new AssertionError("Arithmetic vector "+k+"/"+s+"/"+n);checks++;
  }
  for(int k=0;k<3;k++){
   sink=kernel(k,SEEDS[3],ITERATIONS);
   long start=System.nanoTime(),checksum=0;
   for(int r=0;r<REPETITIONS;r++)checksum^=kernel(k,SEEDS[3]^r,ITERATIONS);
   long elapsed=System.nanoTime()-start;sink=checksum;
   if(checksum!=EXPECTED[k])throw new AssertionError("Arithmetic measured checksum "+k);
   String name=k==0?"integer":k==1?"branch":"memory";
   System.out.println("JIT_ARITHMETIC_METRIC {\\"kernel\\":\\""+name+"\\",\\"iterations\\":"+ITERATIONS+",\\"repetitions\\":"+REPETITIONS+",\\"elapsedNs\\":"+elapsed+",\\"checksum\\":\\""+Long.toHexString(checksum)+"\\",\\"vmName\\":\\""+System.getProperty("java.vm.name")+"\\",\\"processorsReported\\":"+Runtime.getRuntime().availableProcessors()+",\\"hotspotJitClaimed\\":false}");
   if(System.nanoTime()-begun>5_000_000_000L){System.out.println("JIT_ARITHMETIC_BUDGET_EXCEEDED");return -1;}
  }
  System.out.println("JIT_ARITHMETIC_CORRECTNESS "+checks);return 7;
 }
 public static void main(String[]args){if(run()!=7)throw new AssertionError("Arithmetic benchmark budget");}
}
'''.replace('@GOLDEN@',golden).replace('@EXPECTED@',','.join('0x%016xL'%v for v in expected))
p=HERE/'JitArithmeticBenchmark.java';assert not p.exists();p.write_text(source,encoding='utf-8');print(p)
