package org.ps4java.legacy.clipboard;
/** Headless text integration. This is a process-local clipboard, not a PS4 system clipboard. */
public final class Toolkit {
 private static final Toolkit INSTANCE=new Toolkit();
 private final Clipboard clipboard=new Clipboard("OrbisCraft game text");
 private Toolkit(){}
 public static Toolkit getDefaultToolkit(){return INSTANCE;}
 public Clipboard getSystemClipboard(){return clipboard;}
}
