package org.ps4java.launch;
import java.util.ArrayDeque;
/** Per-thread/nested transition tokens keep original game locals and stack maps unchanged. */
public final class FabricEvents {
 private static final ThreadLocal<ArrayDeque<Long>> transitions=ThreadLocal.withInitial(ArrayDeque::new);
 public static void begin(Object screen){transitions.get().push(TransitionHooks.begin(screen));}
 public static void end(boolean failed){ArrayDeque<Long> stack=transitions.get();if(stack.isEmpty())throw new IllegalStateException("Unbalanced Fabric transition");TransitionHooks.end(stack.pop(),failed);if(!failed)ControllerInventory.capture();}
}
