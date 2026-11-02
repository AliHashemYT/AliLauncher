/* AliLauncher — created and maintained by AliHashemYT.
 * CPU-only regression for the production Vulkan extent selector. No GPU/PS4
 * success claim. In particular reproduces the 0.13 fixed-extent assumption.
 */
import java.util.Arrays;
public final class ExtentReference {
    private static int accepted,rejected;
    private static boolean oldFixedExtentAssertion(int width,int height){return width==1280&&height==720;}
    private static void equal(int cw,int ch,int minW,int minH,int maxW,int maxH,int requestW,int requestH,int expectedW,int expectedH){
        int[] actual=Native25Lwjgl.chooseExtent(cw,ch,minW,minH,maxW,maxH,requestW,requestH);
        if(!Arrays.equals(actual,new int[]{expectedW,expectedH}))throw new AssertionError(Arrays.toString(actual));
        accepted++;
    }
    private static void reject(int cw,int ch,int minW,int minH,int maxW,int maxH,int requestW,int requestH,String message){
        try {Native25Lwjgl.chooseExtent(cw,ch,minW,minH,maxW,maxH,requestW,requestH);}
        catch(AssertionError failure){if(!failure.getMessage().contains(message))throw failure;rejected++;return;}
        throw new AssertionError("Invalid capabilities unexpectedly accepted: "+message);
    }
    public static void main(String[] ignored){
        // Vulkan's UINT32_MAX pair means app-selected size, not an actual
        // 4294967295-pixel surface. 0.13's equality assertion rejects this.
        int undefined=-1;
        if(oldFixedExtentAssertion(undefined,undefined)||!oldFixedExtentAssertion(1280,720))throw new AssertionError("Counterexample lost");
        equal(undefined,undefined,1,1,16384,16384,1280,720,1280,720);
        equal(1280,720,1,1,16384,16384,1920,1080,1280,720);
        equal(1920,1080,1,1,16384,16384,1280,720,1920,1080);
        equal(undefined,undefined,1280,720,1280,720,1280,720,1280,720);
        equal(undefined,undefined,1,1,0x80000000,0x80000000,1280,720,1280,720);
        equal(0x80000001,0x80000002,1,1,0xfffffffe,0xfffffffe,1280,720,0x80000001,0x80000002);
        reject(undefined,720,1,1,16384,16384,1280,720,"mixed undefined");
        reject(1280,undefined,1,1,16384,16384,1280,720,"mixed undefined");
        reject(undefined,undefined,0,1,16384,16384,1280,720,"invalid extent limits");
        reject(undefined,undefined,1,0,16384,16384,1280,720,"invalid extent limits");
        reject(undefined,undefined,1920,1,1280,16384,1280,720,"invalid extent limits");
        reject(undefined,undefined,1,1080,16384,720,1280,720,"invalid extent limits");
        reject(undefined,undefined,1,1,0,16384,1280,720,"invalid extent limits");
        reject(undefined,undefined,1,1,16384,0,1280,720,"invalid extent limits");
        reject(undefined,undefined,1,1,16384,16384,0,720,"invalid chosen extent");
        reject(undefined,undefined,1,1,16384,16384,1280,0,"invalid chosen extent");
        reject(undefined,undefined,1,1,-1,-1,-1,720,"invalid chosen extent");
        reject(undefined,undefined,1,1,-1,-1,1280,-1,"invalid chosen extent");
        reject(undefined,undefined,1281,1,16384,16384,1280,720,"outside advertised limits");
        reject(undefined,undefined,1,721,16384,16384,1280,720,"outside advertised limits");
        reject(undefined,undefined,1,1,1279,16384,1280,720,"outside advertised limits");
        reject(undefined,undefined,1,1,16384,719,1280,720,"outside advertised limits");
        reject(1280,720,1,1,1279,16384,1920,1080,"outside advertised limits");
        reject(0,720,1,1,16384,16384,1280,720,"invalid chosen extent");
        System.out.println("EXTENT_REFERENCE_OK accepted="+accepted+" rejected="+rejected+" originalUndefinedExtentCounterexample=1 noGPU=1");
    }
}
