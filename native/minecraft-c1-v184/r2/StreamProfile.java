package org.ps4java.launch;
import java.io.IOException;
import java.nio.file.*;
/** Two pre-created benchmark copies; selection performs no save writes/copies/deletes. */
public final class StreamProfile {
 public static Path select(String configured,boolean optimized)throws IOException {
  Path game=Path.of(configured).toRealPath();
  if(optimized)return game;
  if(!game.getFileName().toString().equals("game"))throw new IOException("Unexpected benchmark game directory");
  Path control=game.resolveSibling("vanilla-game").toRealPath();
  if(!control.getParent().equals(game.getParent())||!Files.isDirectory(control))throw new IOException("Benchmark control outside prepared profile");
  return control;
 }
}
