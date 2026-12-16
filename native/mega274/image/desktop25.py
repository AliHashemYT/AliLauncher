"""AliLauncher - created and maintained by AliHashemYT. 2.74: module java.desktop for the Java 25 image, without a desktop.

Built from the same OpenJDK 25 source as the rest. In it: pictures (java.awt.image), shapes, colours and fonts as data,
java.beans as a whole, and ImageIO with its PNG, GIF, BMP and WBMP formats. All of that is plain Java once the calls that
tell the native AWT library about field offsets are gone, and that is what patch() does. Not in it: windows, drawing on
pictures (Graphics2D), the native JPEG code. A program that asks for those gets the same errors as on a PC without a screen."""
import re
from pathlib import Path
SHARE = 'src/java.desktop/share/classes'
FOLDERS = ('java/awt/image', 'java/awt/geom', 'java/awt/color', 'java/awt/font', 'java/beans', 'com/sun/beans', 'javax/imageio', 'com/sun/imageio/spi', 'com/sun/imageio/stream',
           'com/sun/imageio/plugins/common', 'com/sun/imageio/plugins/png', 'com/sun/imageio/plugins/gif', 'com/sun/imageio/plugins/bmp', 'com/sun/imageio/plugins/wbmp')
AWT = '''Image Shape Transparency Rectangle Point Dimension Insets Graphics Graphics2D Color SystemColor Font FontMetrics FontFormatException Paint PaintContext ColorPaintContext Stroke Composite CompositeContext
RenderingHints BasicStroke AlphaComposite GradientPaint GradientPaintContext MultipleGradientPaint MultipleGradientPaintContext LinearGradientPaint LinearGradientPaintContext RadialGradientPaint RadialGradientPaintContext
TexturePaint TexturePaintContext AWTError AWTException AWTPermission HeadlessException IllegalComponentStateException ImageCapabilities BufferCapabilities DisplayMode GraphicsConfiguration GraphicsDevice GraphicsEnvironment Polygon PrintGraphics
ItemSelectable Adjustable ActiveEvent GraphicsConfigTemplate'''.split()
INTERNAL = '''sun/awt/image/ByteBandedRaster sun/awt/image/ByteComponentRaster sun/awt/image/ByteInterleavedRaster sun/awt/image/BytePackedRaster sun/awt/image/IntegerComponentRaster
sun/awt/image/IntegerInterleavedRaster sun/awt/image/ShortBandedRaster sun/awt/image/ShortComponentRaster sun/awt/image/ShortInterleavedRaster sun/awt/image/SunWritableRaster sun/awt/image/ImagingLib
sun/java2d/StateTrackable sun/java2d/StateTrackableDelegate sun/java2d/StateTracker sun/java2d/Disposer sun/java2d/DisposerRecord sun/java2d/DisposerTarget sun/java2d/cmm/CMSManager sun/java2d/cmm/CMMServiceProvider sun/java2d/cmm/ColorTransform
sun/java2d/cmm/PCMM sun/java2d/cmm/Profile sun/java2d/cmm/ProfileDataVerifier sun/java2d/cmm/ProfileDeferralInfo sun/awt/util/ThreadGroupUtils sun/awt/geom/AreaOp sun/awt/geom/ChainEnd sun/awt/geom/Crossings sun/awt/geom/Curve
sun/awt/geom/CurveLink sun/awt/geom/Edge sun/awt/geom/Order0 sun/awt/geom/Order1 sun/awt/geom/Order2 sun/awt/geom/Order3 sun/awt/geom/PathConsumer2D sun/font/AttributeValues sun/font/EAttribute sun/font/AttributeMap sun/font/FontAccess sun/font/BidiUtils sun/font/CodePointIterator sun/awt/image/OffScreenImageSource sun/awt/image/PixelConverter sun/swing/PrintColorUIResource sun/awt/AWTAccessor sun/awt/SunHints sun/font/CoreMetrics'''.split()
# The per-program store of the desktop; here there is one program.
CONTEXT = '''package sun.awt;
public final class AppContext {
    private static final AppContext ONLY = new AppContext();
    private final java.util.Map<Object, Object> table = new java.util.concurrent.ConcurrentHashMap<>();
    private AppContext() {}
    public static AppContext getAppContext() { return ONLY; }
    public Object get(Object key) { return table.get(key); }
    public Object put(Object key, Object value) { return value == null ? table.remove(key) : table.put(key, value); }
    public Object remove(Object key) { return table.remove(key); }
    public boolean isDisposed() { return false; }
}
'''
PACKAGES = 'java.awt java.awt.color java.awt.font java.awt.geom java.awt.image java.awt.image.renderable java.beans java.beans.beancontext javax.imageio javax.imageio.event javax.imageio.metadata javax.imageio.plugins.bmp ' \
           'javax.imageio.plugins.jpeg javax.imageio.plugins.tiff javax.imageio.spi javax.imageio.stream javax.sound.sampled'.split()


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def patch(name, t):
    """No native code: the calls that only announce fields to it go, and the few real switches are set."""
    t = re.sub(r'^\s*(ColorModel\.|Toolkit\.|NativeLibLoader\.)?loadLibraries\(\);[^\n]*\n', '', t, flags=re.M)
    t = re.sub(r'^\s*initIDs\(\);[^\n]*\n', '', t, flags=re.M)
    t = re.sub(r'^\s*if \(!GraphicsEnvironment\.isHeadless\(\)\) \{\s*\}\n', '', t, flags=re.M)
    if name == 'sun/awt/image/SunWritableRaster.java':
        t = once(t, 'import sun.java2d.SurfaceData;\n', ''); t = once(t, 'SurfaceData.getPrimarySurfaceData(img).markDirty();', '')
    if name == 'sun/awt/image/ImagingLib.java': t = once(t, 'static boolean useLib = true;', 'static boolean useLib = false;'); t = once(t, 'useLib = success;', ''); t = once(t, 'System.loadLibrary("mlib_image");', '')
    if name == 'java/awt/image/ColorModel.java': t = once(t, 'System.loadLibrary("awt");', '')
    if name == 'java/awt/GraphicsEnvironment.java':
        t = re.sub(r'    private static final class LocalGE \{.*?\n    \}\n', '', t, count=1, flags=re.S); t = once(t, 'return LocalGE.INSTANCE;', 'throw new HeadlessException("the PS4 has no desktop");')
        t = once(t, 'PlatformGraphicsInfo.getDefaultHeadlessProperty()', 'Boolean.TRUE'); t = once(t, 'PlatformGraphicsInfo.getDefaultHeadlessMessage()', '"The PS4 has no desktop."')
        t = re.sub(r'import sun\.(awt\.PlatformGraphicsInfo|java2d\.HeadlessGraphicsEnvironment);\n', '', t)
    if name == 'javax/imageio/spi/IIORegistry.java': t = re.sub(r'^.*(JPEG|TIFF)Image(Reader|Writer)Spi.*\n', '', t, flags=re.M)
    if name == 'javax/imageio/ImageIO.java': t = once(t, 'boolean useCache = true;', 'boolean useCache = false;')
    if name == 'java/awt/Image.java':
        t = once(t, 'import sun.awt.image.SurfaceManager;\n', ''); t = re.sub(r'    SurfaceManager surfaceManager;\n\n    static \{.*?\n    \}\n', '', t, count=1, flags=re.S)
        t = re.sub(r'        if \(surfaceManager != null\) \{.*?\n        \}\n', '', t, flags=re.S); assert not re.search(r'^[^/*]*[sS]urfaceManager', t, re.M)
    if name == 'java/beans/BeanDescriptor.java':  # the Swing annotation says how a window part holds others
        t = once(t, 'import javax.swing.SwingContainer;\n', ''); t = re.sub(r'        SwingContainer container = .*?\n        \}\n', '', t, count=1, flags=re.S); assert 'SwingContainer' not in t
    if name == 'java/beans/Introspector.java': t = once(t, 'import java.awt.Component;\n', ''); t = once(t, 'if (Component.class.isAssignableFrom(type) && Customizer.class.isAssignableFrom(type)) {', 'if (Customizer.class.isAssignableFrom(type)) {')
    if name == 'java/beans/DefaultPersistenceDelegate.java': t = once(t, 'if (!java.awt.Component.class.isAssignableFrom(type)) {', 'if (true) {')
    if name == 'sun/java2d/Disposer.java': t = re.sub(r'^\s*System\.loadLibrary\("awt"\);\n', '', t, flags=re.M)
    return t


def sources(tree, out):
    """Writes the patched sources below out and returns them."""
    root = Path(tree) / SHARE; names = set()
    for f in FOLDERS: names |= {p.relative_to(root).as_posix() for p in (root / f).rglob('*.java') if p.name != 'package-info.java' and 'snippet-files' not in p.parts}
    names |= {f'java/awt/{n}.java' for n in AWT} | {n + '.java' for n in INTERNAL}
    written = []
    for n in sorted(names):
        p = Path(out) / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(patch(n, (root / n).read_text(encoding='utf8')), encoding='utf8'); written.append(p)
    p = Path(out) / 'sun/awt/AppContext.java'; p.write_text(CONTEXT, encoding='utf8'); written.append(p)
    return written


def resources(tree):
    root = Path(tree) / SHARE
    return {p.relative_to(root).as_posix(): p for f in ('sun/java2d/cmm/profiles', *FOLDERS) for p in (root / f).rglob('*') if p.is_file() and p.suffix not in ('.java', '.html', '.md') and 'doc-files' not in p.parts}
