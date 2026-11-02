package org.ps4java.fabric.probe.mixin;
import org.spongepowered.asm.mixin.Mixin;
/** Adds an executable method to the real intermediary game class through actual Mixin. */
@Mixin(targets="net.minecraft.class_155",remap=false)
public abstract class SharedConstantsMixin {
 private static String orbiscraft$mixinProof(){return "real-knot-mixin";}
}
