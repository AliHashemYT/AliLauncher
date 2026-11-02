package net.minecraft.server;
/** Host-only owner fixture. Never packaged. */
public class MinecraftServer {
 private final Thread renamedServerOwner;
 public MinecraftServer(Thread owner){renamedServerOwner=owner;}
}
