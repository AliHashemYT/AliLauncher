"""Preserve image-v1; make unavailable native ImageIO fail through IOException."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
old=HERE/'build-image.py';new=HERE/'build-image-v2.py';assert not new.exists();t=old.read_text().replace('java-minecraft-world-image-v1','java-minecraft-world-image-v2')
a="bind(p);copy=selected/p.relative_to(SOURCE/'src/java.desktop/share/classes');copy.parent.mkdir(parents=True,exist_ok=True);copy.write_bytes(p.read_bytes());bind(copy);sources.append(copy)"
b="""bind(p);copy=selected/p.relative_to(SOURCE/'src/java.desktop/share/classes');copy.parent.mkdir(parents=True,exist_ok=True);content=p.read_text()
  if p.name=='ImageIO.java':
   anchor='    private static final IIORegistry theRegistry =\\n        IIORegistry.getDefaultInstance();'
   assert content.count(anchor)==1
   content=content.replace(anchor,'''    // Orbis has no Java2D/AWT native ImageIO provider yet. Expose that capability
    // as a checked codec error; Minecraft can omit its optional status icon.
    // Game textures and world thumbnails continue through actual LWJGL/STB.
    private static final boolean ORBIS_NO_PROVIDER =
        Boolean.getBoolean("ps4java.imageio.unavailable") || "Orbis".equals(System.getProperty("os.name"));
    private static final IIORegistry theRegistry =
        ORBIS_NO_PROVIDER ? null : IIORegistry.getDefaultInstance();
    private static void requireNativeProvider() throws IIOException {
        if (ORBIS_NO_PROVIDER) throw new IIOException("Orbis native AWT/ImageIO codec provider is unavailable");
    }''')
   import re
   # Guard checked-IOException entry points before any AppContext/native use.
   expression=r'(public static (?:BufferedImage read|boolean write|ImageInputStream createImageInputStream|ImageOutputStream createImageOutputStream)\\([^{{]*?throws IOException\\s*\\{{)'
   content,count=re.subn(expression,lambda m:m[1]+'\\n        requireNativeProvider();',content,flags=re.S)
   assert count==9,count
  copy.write_text(content);bind(copy);sources.append(copy)"""
assert t.count(a)==1;t=t.replace(a,b)
t=t.replace("newNativeBindings", "newNativeBindings")
t=t.replace("nativeAwtImplemented=False,consoleTested=False", "nativeAwtImplemented=False,optionalIconCodecFailsWithCheckedIOException=True,imageIoSourcePatch='Source-derived ImageIO static registry and nine checked-I/O entry points fail explicitly when Orbis native provider is unavailable; no fake decoded image or write success.',consoleTested=False")
new.write_text(t);print(str(new))
