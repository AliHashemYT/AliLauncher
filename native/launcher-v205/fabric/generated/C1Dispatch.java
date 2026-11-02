package org.ps4java.perf;

import java.util.HashSet;

/** Regression for actual C1 megamorphic virtual/interface dispatch, not a game. */
public final class C1Dispatch {
    private static final boolean HOST=Boolean.getBoolean("ps4java.c1.hostReference");
    private static native int nativeStatus(int id);
    private interface Operation { int evaluate(int n); }
    private static abstract class Base implements Operation {
        final int tag;
        Base(int t){tag=t;}
        @Override public int hashCode(){return 0x12340000+tag;}
        @Override public boolean equals(Object value){return this==value;}
    }
    private static final class A extends Base {A(){super(1);}public int evaluate(int n){return n*31+1;}}
    private static final class B extends Base {B(){super(2);}public int evaluate(int n){return n*31+2;}}
    private static final class C extends Base {C(){super(3);}public int evaluate(int n){return n*31+3;}}
    private static final class D extends Base {D(){super(4);}public int evaluate(int n){return n*31+4;}}
    private static final class E extends Base {E(){super(5);}public int evaluate(int n){return n*31+5;}}
    private static final class F extends Base {F(){super(6);}public int evaluate(int n){return n*31+6;}}
    private static final class G extends Base {G(){super(7);}public int evaluate(int n){return n*31+7;}}
    private static final class H extends Base {H(){super(8);}public int evaluate(int n){return n*31+8;}}
    private static volatile Base selected;
    private static volatile Operation selectedInterface;
    private static volatile int sink;
    public static int checks,virtualStatus,interfaceStatus,hashStatus,nullChecks;
    public static long checksum;
    // Kept as separate methods so native inspection and host compiler logs
    // establish actual compiled call sites. All eight concrete types are used.
    public static int compiledVirtual(Base receiver,int n){return receiver.evaluate(n);}
    public static int compiledInterface(Operation receiver,int n){return receiver.evaluate(n);}
    public static int compiledHash(Object receiver){return receiver.hashCode();}
    private static void require(boolean good,String message){if(!good)throw new AssertionError(message);}
    public static int run(){
        Base[] values={new A(),new B(),new C(),new D(),new E(),new F(),new G(),new H()};
        for(int n=0;n<16384;n++){
            selected=values[n&7];selectedInterface=selected;
            sink=compiledVirtual(selected,n)^compiledInterface(selectedInterface,n)^compiledHash(selected);
        }
        virtualStatus=HOST?-1:nativeStatus(0);interfaceStatus=HOST?-1:nativeStatus(1);hashStatus=HOST?-1:nativeStatus(2);
        require(HOST||(virtualStatus==31&&interfaceStatus==31&&hashStatus==31),"real installed C1 dispatch methods");
        checks=0;checksum=0;nullChecks=0;
        HashSet<Object> set=new HashSet<>();
        for(Base value:values){require(set.add(value),"initial HashSet add");checks++;}
        for(int n=0;n<8192;n++){
            Base value=values[n&7];selected=value;selectedInterface=value;
            int expected=n*31+((n&7)+1);
            int a=compiledVirtual(selected,n),b=compiledInterface(selectedInterface,n),h=compiledHash(value);
            require(a==expected&&b==expected&&h==0x12340000+((n&7)+1),"virtual/interface/hash result");
            require(set.contains(value)&&!set.add(value)&&set.size()==8,"HashSet virtual hash path");
            checksum+=(long)a+b+h;checks+=2;
        }
        try{compiledVirtual(null,19);throw new AssertionError("virtual null accepted");}catch(NullPointerException expected){nullChecks++;}
        try{compiledInterface(null,19);throw new AssertionError("interface null accepted");}catch(NullPointerException expected){nullChecks++;}
        try{compiledHash(null);throw new AssertionError("hash null accepted");}catch(NullPointerException expected){nullChecks++;}
        require(nullChecks==3&&checks==16392,"dispatch coverage");
        long oracle=0;for(int n=0;n<8192;n++)oracle+=2L*(n*31+((n&7)+1))+0x12340000+((n&7)+1);
        require(checksum==oracle,"independent checksum");return 1;
    }
    public static void main(String[] args){int result=run();System.out.println("C1_DISPATCH_HOST {\"result\":"+result+",\"checks\":"+checks+",\"nullChecks\":"+nullChecks+",\"checksum\":"+checksum+",\"hostReference\":"+HOST+",\"nativeInspectionSkipped\":"+HOST+"}");}
}
