package org.ps4java.legacy.clipboard;
import java.util.Objects;
/** Only Unicode string transfer is exposed; image/file/desktop drag-and-drop are not advertised. */
public final class DataFlavor {
 public static final DataFlavor stringFlavor=new DataFlavor("application/x-java-serialized-object; class=java.lang.String","Unicode String");
 private final String mime,name;
 public DataFlavor(String mime,String name){this.mime=Objects.requireNonNull(mime);this.name=name;}
 public String getMimeType(){return mime;}
 public String getHumanPresentableName(){return name;}
 public boolean equals(Object other){return other instanceof DataFlavor&&mime.equals(((DataFlavor)other).mime);}
 public int hashCode(){return mime.hashCode();}
}
