package org.ps4java.legacy.clipboard;
/** Application-local transferable ownership; no desktop service, thread or native AWT dependency. */
public final class Clipboard {
 private final String name;private Transferable contents;private ClipboardOwner owner;
 public Clipboard(String name){this.name=name;}
 public String getName(){return name;}
 public synchronized Transferable getContents(Object requestor){return contents;}
 public void setContents(Transferable value,ClipboardOwner next){
  ClipboardOwner previous;Transferable previousContents;
  synchronized(this){previous=owner;previousContents=contents;contents=value;owner=next;}
  // Invoke callbacks after releasing the lock; callers can safely inspect/re-enter the clipboard.
  if(previous!=null&&previous!=next)previous.lostOwnership(this,previousContents);
 }
}
