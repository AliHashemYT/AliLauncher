package org.ps4java.legacy.clipboard;
public final class StringSelection implements Transferable,ClipboardOwner {
 private final String value;
 public StringSelection(String value){if(value!=null&&value.length()>1048576)throw new IllegalArgumentException("Clipboard text exceeds application limit");this.value=value;}
 public DataFlavor[] getTransferDataFlavors(){return new DataFlavor[]{DataFlavor.stringFlavor};}
 public boolean isDataFlavorSupported(DataFlavor flavor){return DataFlavor.stringFlavor.equals(flavor);}
 public Object getTransferData(DataFlavor flavor)throws UnsupportedFlavorException{if(!isDataFlavorSupported(flavor))throw new UnsupportedFlavorException(flavor);return value;}
 public void lostOwnership(Clipboard clipboard,Transferable contents){}
}
