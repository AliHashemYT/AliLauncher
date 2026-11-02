import java.awt.font.NumericShaper;
import java.awt.font.TextAttribute;
import java.io.*;
import java.text.AttributedString;
import java.text.Bidi;
import java.util.EnumSet;

public final class TextRuntimeProbe {
    private static int checks;
    private static void check(boolean b) { if (!b) throw new AssertionError(checks); ++checks; }
    public static void main(String[] args) throws Exception {
        TextAttribute[] attributes = { TextAttribute.FAMILY, TextAttribute.WEIGHT,
            TextAttribute.WIDTH, TextAttribute.POSTURE, TextAttribute.SIZE,
            TextAttribute.RUN_DIRECTION, TextAttribute.NUMERIC_SHAPING, TextAttribute.BIDI_EMBEDDING };
        for (TextAttribute attribute : attributes) {
            ByteArrayOutputStream buffer = new ByteArrayOutputStream();
            try (ObjectOutputStream out = new ObjectOutputStream(buffer)) { out.writeObject(attribute); }
            try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(buffer.toByteArray()))) {
                check(in.readObject() == attribute);
            }
        }
        check(TextAttribute.RUN_DIRECTION_LTR.equals(Boolean.FALSE));
        check(TextAttribute.RUN_DIRECTION_RTL.equals(Boolean.TRUE));
        char[] digits = "0123456789".toCharArray();
        NumericShaper shaper = NumericShaper.getShaper(NumericShaper.ARABIC);
        shaper.shape(digits, 0, digits.length);
        check(new String(digits).equals("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"));
        check(!shaper.isContextual());
        check(shaper.getRanges() == NumericShaper.ARABIC);
        NumericShaper contextual = NumericShaper.getContextualShaper(EnumSet.of(NumericShaper.Range.ARABIC));
        check(contextual.isContextual());
        check(contextual.getRangeSet().equals(EnumSet.of(NumericShaper.Range.ARABIC)));
        AttributedString text = new AttributedString("abc \u05d0\u05d1\u05d2");
        text.addAttribute(TextAttribute.RUN_DIRECTION, TextAttribute.RUN_DIRECTION_LTR);
        Bidi bidi = new Bidi(text.getIterator());
        check(bidi.isMixed());
        check(bidi.baseIsLeftToRight());
        check(bidi.getLength() == 7);
        check(bidi.getRunCount() == 2);
        check(bidi.getRunLevel(0) == 0);
        check(bidi.getRunLevel(1) == 1);
        try { shaper.shape(digits, -1, digits.length); throw new AssertionError(); }
        catch (IndexOutOfBoundsException expected) { ++checks; }
        System.out.println("TEXT_RUNTIME_RESULT " + checks);
    }
}
