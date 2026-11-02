package org.ps4java.launch;

import java.security.MessageDigest;
import java.util.HexFormat;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Narrow, hash-guarded platform adaptations. Upstream mod JARs remain unchanged.
 * Runs on raw bytes before Fabric's normal access-widener and Mixin transforms. */
public final class ModCompatibility {
    private static final String IF = "dev.isxander.controlify.compatibility.immediatelyfast.ImmediatelyFastCompat";
    private static final String HID = "dev.isxander.controlify.hid.ControllerHIDService";
    private static final String CONTROLLER = "dev.isxander.controlify.controller.AbstractController";
    public static byte[] transform(String name, byte[] bytes) {
        if (bytes == null) return bytes;
        if(GraphicsPatches.expected(name)!=null)return GraphicsPatches.transform(name,bytes,bytes);
        if (!IF.equals(name) && !HID.equals(name) && !CONTROLLER.equals(name)) return StreamingPatches.transform(name,bytes,PipelineProfile.transform(name,bytes));
        String expected = IF.equals(name)
            ? "92df7a02fdad3fdde8ac204f4350e0d5e78c3843ec274e4a65d03406eba4582c"
            : HID.equals(name)?"90c2c4512751f815ad2035a049114124bbb95a6b843afa8cbbe53ee06731bcc3"
            : "ff193e63eee8463d7558d50def2cff34a7795e886dd429660aff24ccc9e49d5f";
        try {
            String actual = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
            // Unknown upstream versions continue through their original code. Never patch by name alone.
            if (!expected.equals(actual)) {
                System.out.println("ORBIS_MOD_COMPAT skipped=unknown-upstream-class class=" + name);
                return bytes;
            }
            ClassNode node = new ClassNode(Opcodes.ASM8);
            new ClassReader(bytes).accept(node, 0);
            int changed = IF.equals(name) ? batching(node) : HID.equals(name)?identity(node):preservePlatformType(node);
            if (changed != (IF.equals(name) ? 2 : 1)) throw new SecurityException("Unexpected Controlify method shape");
            ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);
            node.accept(writer);
            System.out.println("ORBIS_MOD_COMPAT applied=" + (IF.equals(name) ? "immediatelyfast-public-api" : HID.equals(name)?"orbis-ds4-platform-type":"ds4-type-survives-without-usb-hid") + " methods=" + changed + " upstreamJarsUnchanged=true");
            return writer.toByteArray();
        } catch (java.security.NoSuchAlgorithmException impossible) { throw new AssertionError(impossible); }
    }
    private static int preservePlatformType(ClassNode node) {
        int count=0;
        for(MethodNode method:node.methods) if(method.name.equals("<init>")&&method.desc.equals("(ILdev/isxander/controlify/hid/ControllerHIDService$ControllerHIDInfo;)V")) {
            for(AbstractInsnNode i:method.instructions.toArray()) if(i instanceof FieldInsnNode field
                &&field.getOpcode()==Opcodes.GETSTATIC&&field.owner.equals("dev/isxander/controlify/controller/ControllerType")&&field.name.equals("UNKNOWN")) {
                AbstractInsnNode next=i.getNext();while(next!=null&&next.getOpcode()<0)next=next.getNext();
                if(!(next instanceof FieldInsnNode assigned)||assigned.getOpcode()!=Opcodes.PUTFIELD||!assigned.owner.equals(node.name)||!assigned.name.equals("type"))continue;
                // Keep the original GUID-based UID/calibration path. Only resolve the already
                // supplied Orbis type instead of discarding it because no USB HID handle exists.
                InsnList code=new InsnList();code.add(new VarInsnNode(Opcodes.ILOAD,1));code.add(new VarInsnNode(Opcodes.ALOAD,2));
                code.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL,"dev/isxander/controlify/hid/ControllerHIDService$ControllerHIDInfo","type","()Ldev/isxander/controlify/controller/ControllerType;",false));
                code.add(new MethodInsnNode(Opcodes.INVOKESTATIC,"org/ps4java/launch/OrbisControllerIdentity","preserveType","(ILjava/lang/Object;)Ljava/lang/Object;",false));
                code.add(new TypeInsnNode(Opcodes.CHECKCAST,"dev/isxander/controlify/controller/ControllerType"));
                method.instructions.insertBefore(i,code);method.instructions.remove(i);count++;
            }
        }
        return count;
    }
    private static int batching(ClassNode node) {
        int count = 0;
        for (MethodNode method : node.methods) {
            if (!method.desc.equals("()V") || !(method.name.equals("beginHudBatching") || method.name.equals("endHudBatching"))) continue;
            int original = 0;
            for (AbstractInsnNode i : method.instructions) if (i instanceof MethodInsnNode call
                && call.owner.equals("net/raphimc/immediatelyfast/feature/batching/BatchingBuffers")
                && call.name.equals(method.name) && call.desc.equals("()V")) original++;
            if (original != 1) throw new SecurityException("Unknown batching call");
            // ImmediatelyFast 1.2.1 moved its implementation into fabric.* and exposes this stable API.
            // Invoke the real batching implementation; neither batching nor error reporting is disabled.
            method.instructions.clear(); method.tryCatchBlocks.clear();
            if (method.localVariables != null) method.localVariables.clear();
            method.instructions.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "net/raphimc/immediatelyfastapi/ImmediatelyFastApi", "getApiImpl", "()Lnet/raphimc/immediatelyfastapi/ApiAccess;", false));
            method.instructions.add(new MethodInsnNode(Opcodes.INVOKEINTERFACE, "net/raphimc/immediatelyfastapi/ApiAccess", "getBatching", "()Lnet/raphimc/immediatelyfastapi/BatchingAccess;", true));
            method.instructions.add(new MethodInsnNode(Opcodes.INVOKEINTERFACE, "net/raphimc/immediatelyfastapi/BatchingAccess", method.name, "()V", true));
            method.instructions.add(new InsnNode(Opcodes.RETURN)); count++;
        }
        return count;
    }
    private static int identity(ClassNode node) {
        int count = 0;
        String info = "dev/isxander/controlify/hid/ControllerHIDService$ControllerHIDInfo";
        String type = "dev/isxander/controlify/controller/ControllerType";
        for (MethodNode method : node.methods) if (method.name.equals("fetchType") && method.desc.equals("(I)L" + info + ";")) {
            LabelNode original = new LabelNode(); InsnList code = new InsnList();
            code.add(new VarInsnNode(Opcodes.ILOAD, 1));
            code.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "org/ps4java/launch/OrbisControllerIdentity", "isDualShock4", "(I)Z", false));
            code.add(new JumpInsnNode(Opcodes.IFEQ, original));
            code.add(new TypeInsnNode(Opcodes.NEW, info)); code.add(new InsnNode(Opcodes.DUP));
            code.add(new TypeInsnNode(Opcodes.NEW, type)); code.add(new InsnNode(Opcodes.DUP));
            code.add(new LdcInsnNode("DualShock 4")); code.add(new InsnNode(Opcodes.ACONST_NULL));
            code.add(new LdcInsnNode("dualshock4")); code.add(new InsnNode(Opcodes.ICONST_0)); code.add(new InsnNode(Opcodes.ICONST_0));
            code.add(new MethodInsnNode(Opcodes.INVOKESPECIAL, type, "<init>", "(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;ZZ)V", false));
            code.add(new MethodInsnNode(Opcodes.INVOKESTATIC, "java/util/Optional", "empty", "()Ljava/util/Optional;", false));
            code.add(new MethodInsnNode(Opcodes.INVOKESPECIAL, info, "<init>", "(L" + type + ";Ljava/util/Optional;)V", false));
            code.add(new InsnNode(Opcodes.ARETURN)); code.add(original);
            code.add(new FrameNode(Opcodes.F_SAME, 0, null, 0, null));
            method.instructions.insert(code); count++;
        }
        return count;
    }
}
