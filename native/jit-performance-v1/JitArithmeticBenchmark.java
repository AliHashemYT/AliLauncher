/* Original arithmetic/branch/L1-read kernels. This is not a Java JIT. */
public final class JitArithmeticBenchmark {
 private static final int ITERATIONS=16384,REPETITIONS=2;
 private static final long[] DATA=new long[4096];
 private static final long[] SEEDS={0L,1L,-1L,0x89abcdef01234567L};
 private static final int[] COUNTS={0,1,2,3,7,31,256,4096};
 private static final long[][][] GOLDEN={{{0x0000000000000000L,0xd0ad284ae808f86dL,0xdfa443dd47378516L,0xed3ccc1e077a29e9L,0x24f30b79a9baba8fL,0x06b9ce6b1c115684L,0x2c09049cc16803cdL,0xf6f7489d5f4b56d1L},{0x0000000000000001L,0xd0ad2847bb47586dL,0x5a2ab81e8b378516L,0x5427dd9fa5e44406L,0x2e5adc0d26c9ff4fL,0xd17f7d0e79c0611cL,0x25a67ef443f27255L,0xbf37b19d74a67eaaL},{0xffffffffffffffffL,0x2f52d7b590bb8844L,0xcd9c6e53c5553b9bL,0x7d443ce02ccdd950L,0xcbad8f0519935c7aL,0x9e461ca1a807740cL,0x57cdfbdbc3b23331L,0x8ca4e0ee6d4622bbL},{0x89abcdef01234567L,0x3ee11e8c32302bb6L,0xe170c7a3c7a534b1L,0xeb8d1a655178b227L,0x046aa5f88e046ab3L,0xe38ade12963062c3L,0xd2f83361954ed8e3L,0x56a06efe0fa52584L}},{{0x0000000000000000L,0x0000000027d4eb2dL,0x5a0000005c21936cL,0x000000b864f2339bL,0x00017de30ad146a3L,0x49cd7b7f44182ba5L,0xd6f547fa03aa1b74L,0x5254a323016bad8bL},{0x0000000000000001L,0x020000005bd1e995L,0x2a0400005c898d69L,0xd25408005c8afcb1L,0xdb1d25424e364151L,0xc1e05e4fe5ac36a8L,0x77c7bcdc9b7a64c5L,0x2b24a85eab497aa0L},{0xffffffffffffffffL,0x000000005bd1e994L,0x000000b78407c32eL,0x00016f082852b72fL,0xd25400174feb1899L,0x7f1f55053c4d4fb9L,0xc335aa50e17bd857L,0xfab8ffd1930aeb59L},{0x89abcdef01234567L,0xcf13579c39d4301fL,0x3f9e26af944591f6L,0x3c4d5f28acf70754L,0xb28ace4ea8d8ab42L,0x0fd43761bdf813b0L,0xab8fd972991df4a7L,0xcfea8d0e5ec080e3L}},{{0x0000000000000000L,0xfb54442d18469921L,0xe2b8e7157f6f3a0bL,0x4bf77822c65797d9L,0x57de5c7b9eb4b537L,0xf3c1868d1907b240L,0x5de21ec40ebbe8c0L,0xbdfc6d2b321bfc99L},{0x0000000000000001L,0xfb54442d18469121L,0xe2b8e7157f2f3a0bL,0x4bf77820c65797d9L,0x57de5c7b9eb4d537L,0xf3c1868d1aa7b240L,0x5de21ec40995c0a7L,0x6da532624477aa18L},{0xffffffffffffffffL,0x04abbbd2e7b966deL,0x1d4718ea8090c5f6L,0xb40887dd39a8782aL,0xa9216388634b1ad4L,0xadf933167f77507bL,0xfa23fd99c728d0c1L,0x4d5401ccf43763ddL},{0x89abcdef01234567L,0xa53b3c24026da56cL,0x9978afc4268d50faL,0x49b1f2edd5001c0bL,0x2f637c5ff618040aL,0x7efb5ae4b0721af8L,0x5a67f5ff102fe0e4L,0x3efb3291fd7a1371L}}};
 private static final long[] EXPECTED={0x3867810861e002ddL,0xc0c7cff255ae920dL,0x9b2ba6b51df5cfebL};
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
   System.out.println("JIT_ARITHMETIC_METRIC {\"kernel\":\""+name+"\",\"iterations\":"+ITERATIONS+",\"repetitions\":"+REPETITIONS+",\"elapsedNs\":"+elapsed+",\"checksum\":\""+Long.toHexString(checksum)+"\",\"vmName\":\""+System.getProperty("java.vm.name")+"\",\"processorsReported\":"+Runtime.getRuntime().availableProcessors()+",\"hotspotJitClaimed\":false}");
   if(System.nanoTime()-begun>5_000_000_000L){System.out.println("JIT_ARITHMETIC_BUDGET_EXCEEDED");return -1;}
  }
  System.out.println("JIT_ARITHMETIC_CORRECTNESS "+checks);return 7;
 }
 public static void main(String[]args){if(run()!=7)throw new AssertionError("Arithmetic benchmark budget");}
}
