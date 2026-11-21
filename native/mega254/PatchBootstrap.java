/* AliLauncher by AliHashemYT. Build-time change to our bootstrap only. */
import java.lang.classfile.*;
import java.lang.classfile.instruction.ConstantInstruction;
import java.lang.constant.*;
import java.nio.file.*;

public final class PatchBootstrap {
    public static void main(String[] args) throws Exception {
        ClassFile cf = ClassFile.of();
        Path path = Path.of(args[0]);
        int[] calls = {0};
        byte[] bytes = cf.transformClass(cf.parse(path), ClassTransform.transformingMethodBodies((builder, element) -> {
            if (element instanceof ConstantInstruction c && "net.minecraft.client.main.Main".equals(c.constantValue())) {
                calls[0]++;
                builder.invokestatic(ClassDesc.of("org.alilauncher.port263.TransientBufferFix"),"install",MethodTypeDesc.of(ConstantDescs.CD_void));
            }
            builder.with(element);
        }));
        if (calls[0] != 1) throw new IllegalStateException("Expected exactly one genuine main-class load");
        Files.write(path, bytes);
    }
}
