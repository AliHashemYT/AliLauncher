package org.ps4java.legacy.clipboard;
public final class UnsupportedFlavorException extends Exception {
 public UnsupportedFlavorException(DataFlavor flavor){super(flavor==null?"null flavor":flavor.getHumanPresentableName());}
}
