package org.orbiscraft.controller.mixin;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.orbiscraft.controller.OrbisController;
@Mixin(targets="net.minecraft.class_310",remap=false)
public abstract class ControllerMixin {
 @Inject(method="method_1523(Z)V",at=@At("HEAD"),require=1,remap=false)
 private void orbiscraft$controller(boolean tick,CallbackInfo info){OrbisController.frame(this);}
}
