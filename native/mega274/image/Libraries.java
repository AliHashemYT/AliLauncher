// AliLauncher - created and maintained by AliHashemYT. Uses every library that 2.74 adds to Java 25, on the PC.
import java.awt.*;
import java.awt.color.*;
import java.awt.font.TextAttribute;
import java.awt.geom.*;
import java.awt.image.*;
import java.io.*;
import java.util.*;
import java.util.List;
import javax.imageio.*;

public class Libraries {
    static int checks;
    static void ok(boolean good, String what) { if (!good) throw new AssertionError(what); checks++; }
    public static class Bean { private int size; public int getSize() { return size; } public void setSize(int v) { size = v; } }

    static void pictures() throws Exception {
        ImageIO.setUseCache(false);
        for (int type : new int[] {BufferedImage.TYPE_INT_ARGB, BufferedImage.TYPE_INT_RGB, BufferedImage.TYPE_3BYTE_BGR, BufferedImage.TYPE_4BYTE_ABGR, BufferedImage.TYPE_BYTE_GRAY, BufferedImage.TYPE_USHORT_565_RGB,
                                    BufferedImage.TYPE_BYTE_BINARY, BufferedImage.TYPE_BYTE_INDEXED, BufferedImage.TYPE_USHORT_GRAY, BufferedImage.TYPE_INT_ARGB_PRE}) {
            BufferedImage image = new BufferedImage(33, 17, type);
            for (int y = 0; y < 17; y++) for (int x = 0; x < 33; x++) image.setRGB(x, y, 0xff000000 | (x * 7) << 16 | (y * 15) << 8 | (x ^ y));
            ok(image.getSubimage(3, 3, 5, 5).getRGB(1, 1) == image.getRGB(4, 4), "part of a picture, type " + type);
            for (String format : new String[] {"png", "gif", "bmp"}) {
                ByteArrayOutputStream out = new ByteArrayOutputStream(); if (!ImageIO.write(image, format, out)) { ok(!format.equals("png"), "png of type " + type); continue; }
                BufferedImage back = ImageIO.read(new ByteArrayInputStream(out.toByteArray())); ok(back != null && back.getWidth() == 33 && back.getHeight() == 17, format + " of type " + type);
                if (format.equals("png")) for (int y = 0; y < 17; y++) for (int x = 0; x < 33; x++) ok(back.getRGB(x, y) == image.getRGB(x, y) || type == BufferedImage.TYPE_INT_ARGB_PRE, "png pixel, type " + type);
            }
        }
        BufferedImage exact = new BufferedImage(2, 1, BufferedImage.TYPE_INT_ARGB); exact.setRGB(0, 0, 0x80123456); ok(exact.getRGB(0, 0) == 0x80123456, "pixel kept");
        ok(((DataBufferInt) exact.getRaster().getDataBuffer()).getData()[0] == 0x80123456, "pixel array");
        ok(ImageIO.getImageReadersByFormatName("gif").hasNext() && ImageIO.getReaderFormatNames().length > 0, "readers by name");
        new RescaleOp(1.5f, 0, null).filter(exact, null); ok(new Kernel(1, 1, new float[] {1}).getWidth() == 1, "kernel");
        ok(GraphicsEnvironment.isHeadless(), "headless");
        try { exact.createGraphics(); ok(false, "drawing"); } catch (HeadlessException expected) { checks++; }
        File file = new File(System.getProperty("java.io.tmpdir"), "ali274.png"); ok(ImageIO.write(exact, "png", file) && ImageIO.read(file).getRGB(0, 0) == 0x80123456, "png file"); file.delete();
    }
    static void shapes() {
        ok(new Color(1, 2, 3).getRGB() == 0xff010203 && Color.getHSBColor(0, 1, 1).getRed() == 255 && Color.decode("#102030").getBlue() == 48, "colours");
        ok(new Color(10, 20, 30).getColorComponents(null).length == 3 && ColorSpace.getInstance(ColorSpace.CS_sRGB).isCS_sRGB(), "colour space");
        Area a = new Area(new Rectangle(0, 0, 10, 10)); a.subtract(new Area(new Rectangle(5, 0, 5, 10))); ok(a.getBounds().width == 5, "areas");
        ok(new Ellipse2D.Double(0, 0, 4, 4).contains(2, 2) && AffineTransform.getRotateInstance(Math.PI).transform(new Point(1, 0), null).getX() < 0, "geometry");
        Path2D path = new Path2D.Double(); path.moveTo(0, 0); path.lineTo(4, 0); path.lineTo(4, 4); path.closePath(); ok(path.contains(3, 1) && new Polygon(new int[] {0, 9, 9}, new int[] {0, 0, 9}, 3).contains(8, 2), "paths");
        Font font = new Font("Dialog", Font.BOLD, 14); ok(font.getSize() == 14 && font.isBold() && font.deriveFont(20f).getSize() == 20 && font.getAttributes().containsKey(TextAttribute.SIZE), "font data");
        ok(new Insets(1, 2, 3, 4).left == 2 && new Dimension(3, 4).height == 4 && new RenderingHints(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON).size() == 1, "small types");
        ok(AlphaComposite.SrcOver.getRule() == AlphaComposite.SRC_OVER && new BasicStroke(2).getLineWidth() == 2 && new GradientPaint(0, 0, Color.RED, 1, 1, Color.BLUE).getColor1() == Color.RED, "paints");
    }
    static void beans() throws Exception {
        var info = java.beans.Introspector.getBeanInfo(Bean.class); boolean found = false; Bean bean = new Bean();
        for (var p : info.getPropertyDescriptors()) if (p.getName().equals("size")) { p.getWriteMethod().invoke(bean, 7); found = true; }
        ok(found && bean.getSize() == 7, "bean properties"); var editor = java.beans.PropertyEditorManager.findEditor(int.class); editor.setAsText("12"); ok(editor.getValue().equals(12), "property editor");
        int[] seen = {0}; var support = new java.beans.PropertyChangeSupport(bean); support.addPropertyChangeListener(e -> seen[0]++); support.firePropertyChange("size", 1, 2); ok(seen[0] == 1, "property change");
        var out = new ByteArrayOutputStream(); try (var e = new java.beans.XMLEncoder(out)) { e.writeObject(new ArrayList<>(List.of("a", "b"))); }
        try (var d = new java.beans.XMLDecoder(new ByteArrayInputStream(out.toByteArray()))) { ok(d.readObject().equals(List.of("a", "b")), "beans as XML"); }
    }
    static void others(String folder) throws Exception {
        System.setProperty("java.util.prefs.PreferencesFactory", "java.util.prefs.FileSystemPreferencesFactory"); System.setProperty("java.util.prefs.userRoot", folder); System.setProperty("java.util.prefs.systemRoot", folder);
        var node = java.util.prefs.Preferences.userRoot().node("ali/launcher"); node.put("k", "v"); node.flush(); ok(node.get("k", "").equals("v") && java.util.prefs.Preferences.userRoot().nodeExists("ali/launcher"), "preferences");
        ok(new java.awt.datatransfer.StringSelection("x").getTransferData(java.awt.datatransfer.DataFlavor.stringFlavor).equals("x"), "data transfer");
        ok(javax.sql.rowset.RowSetProvider.newFactory().createCachedRowSet() != null, "row set"); ok(new jdk.dynalink.DynamicLinkerFactory().createLinker() != null, "dynamic linker");
        ok(org.w3c.dom.xpath.XPathResult.NUMBER_TYPE == 1 && jdk.nio.mapmode.ExtendedMapMode.READ_ONLY_SYNC != null, "constants");
        ok(new javax.sound.sampled.AudioFormat(44100, 16, 2, true, false).getFrameSize() == 4, "audio format");
    }
    public static void main(String[] a) throws Exception { pictures(); shapes(); beans(); others(a[0]); System.out.println("LIBRARIES_OK " + checks + " checks"); }
}
