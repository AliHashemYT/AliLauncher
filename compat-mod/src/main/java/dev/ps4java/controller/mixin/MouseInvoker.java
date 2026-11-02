package dev.ps4java.controller.mixin;
import net.minecraft.client.Mouse;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;
@Mixin(Mouse.class)
public interface MouseInvoker {
    @Invoker("onMouseButton") void ps4java$onMouseButton(long window, int button, int action, int mods);
    @Invoker("onCursorPos") void ps4java$onCursorPos(long window, double x, double y);
    @Invoker("onMouseScroll") void ps4java$onMouseScroll(long window, double horizontal, double vertical);
}
