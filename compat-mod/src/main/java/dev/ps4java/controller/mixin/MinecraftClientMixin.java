package dev.ps4java.controller.mixin;
import dev.ps4java.controller.ControllerMod;
import net.minecraft.client.MinecraftClient;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(MinecraftClient.class)
public abstract class MinecraftClientMixin {
    @Inject(method = "tick", at = @At("HEAD")) private void ps4java$tick(CallbackInfo ci) { ControllerMod.BRIDGE.tick((MinecraftClient)(Object)this); }
    @Inject(method = "render", at = @At("HEAD")) private void ps4java$render(CallbackInfo ci) { ControllerMod.BRIDGE.frame((MinecraftClient)(Object)this); }
}
