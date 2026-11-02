/* AliLauncher by AliHashemYT. PC JNI derivative reference, not Orbis evidence. */
import org.lwjgl.system.*;
import org.lwjgl.system.libffi.*;
import org.lwjgl.sdl.SDL_CompareCallback;
import java.nio.*;
import java.lang.reflect.Modifier;
import static org.lwjgl.system.MemoryUtil.*;
import static org.lwjgl.system.libffi.LibFFI.*;
public final class Lwjgl343Reference {
    private static void check(boolean v){if(!v)throw new AssertionError("LWJGL3.4.3 reference failed");}
    public static void main(String[] args) throws Exception {
        if(args.length>0&&args[0].equals("platform")){
            check(Platform.get().name().equals("ORBIS"));
            try{org.lwjgl.system.orbis.OrbisLibrary.open("unported","arbitrary.so");throw new AssertionError();}
            catch(UnsatisfiedLinkError expected){check(expected.getMessage().startsWith("Unported Orbis"));}
            System.out.println("LWJGL343_ORBIS_PLATFORM_REFERENCE_OK no_native_call=1");return;
        }
        check(Runtime.version().feature()==25);
        check(Modifier.isNative(JNI.class.getMethod("invokePPI",long.class,long.class,long.class).getModifiers()));
        check(ffi_get_version_number()==30800);
        ByteBuffer data=memAlloc(64);
        try(MemoryStack stack=MemoryStack.stackPush();SDL_CompareCallback compare=SDL_CompareCallback.create((a,b)->memGetInt(a)-memGetInt(b))){
            data.putInt(0,17).putInt(4,59);long a=memAddress(data),b=a+4;
            check(JNI.invokePPI(a,b,compare.address())==-42);
            FFICIF cif=FFICIF.calloc(stack);
            check(ffi_prep_cif(cif,ffi_get_default_abi(),ffi_type_sint32,stack.pointers(ffi_type_pointer.address(),ffi_type_pointer.address()))==FFI_OK);
            long plan=ffi_call_plan_alloc(cif);check(plan!=0&&ffi_call_plan_size(plan)>0);
            try{
                LongBuffer a1=stack.longs(a),a2=stack.longs(b);ByteBuffer result=stack.calloc(8);
                nffi_call_plan_invoke(plan,compare.address(),memAddress(result),memAddress(stack.pointers(memAddress(a1),memAddress(a2))));
                check(result.getInt(0)==-42);
            }finally{ffi_call_plan_free(plan);}
            for(int n=0;n<1000;n++){data.putLong(8,n*17L);check(memGetLong(a+8)==n*17L);}
        }finally{memFree(data);}
        System.out.println("LWJGL343_JNI_REFERENCE_OK java=25 native_JNI=1 ffi=30800 native_callback=1 call_plan=1 memory_roundtrips=1000");
    }
}
