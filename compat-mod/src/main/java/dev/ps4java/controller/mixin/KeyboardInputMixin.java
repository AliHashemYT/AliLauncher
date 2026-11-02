package dev.ps4java.controller.mixin;
import dev.ps4java.controller.ControllerMod;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.input.Input;
import net.minecraft.client.input.KeyboardInput;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(KeyboardInput.class)
public abstract class KeyboardInputMixin extends Input {
    @Inject(method = "tick", at = @At("TAIL")) private void ps4java$input(boolean slowDown, float factor, CallbackInfo ci) { ControllerMod.BRIDGE.applyInput(MinecraftClient.getInstance(), this, slowDown, factor); }
}
