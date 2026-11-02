/** Deliberately missing native: verify first failure remains distinguishable
 * from a later class-initialization failure in the bounded VM diagnostic log. */
public final class InitFailureReference {
    static final class Poison {
        static native void missingNative();
        static { missingNative(); }
        static void use() {}
    }
    public static void main(String[] args) {
        int checks=0;
        try { Poison.use(); throw new AssertionError(); }
        catch (UnsatisfiedLinkError first) { checks++; }
        try { Poison.use(); throw new AssertionError(); }
        catch (NoClassDefFoundError later) { checks++; }
        if(checks!=2) throw new AssertionError();
        System.out.println("INIT_FAILURE_REFERENCE_PASS checks="+checks);
    }
}
