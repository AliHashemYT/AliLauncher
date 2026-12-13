/* AliLauncher by AliHashemYT. Exercise the text path reached by the console failure. */
import java.awt.font.*;
import java.beans.*;
import java.nio.file.*;
import java.util.Arrays;
import java.text.AttributedString;
import com.ibm.icu.text.Bidi;
import net.minecraft.client.resources.language.ClientLanguage;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.network.chat.FormattedText;

public class MenuTextTest {
    static String display(String text, boolean rtl) {
        var output = new StringBuilder();
        ClientLanguage.loadFrom(ResourceManager.Empty.INSTANCE, java.util.List.of(), rtl).getVisualOrder(FormattedText.of(text))
            .accept((index, style, cp) -> { output.appendCodePoint(cp); return true; });
        return output.toString();
    }
    public static void main(String[] args) throws Exception {
        for (var type : new Class<?>[]{TextAttribute.class, NumericShaper.class, PropertyChangeSupport.class, Transient.class}) {
            String file = type.getName().replace('.','/')+".class";
            try (var stream=type.getResourceAsStream("/"+file)) {
                if (!Arrays.equals(stream.readAllBytes(), Files.readAllBytes(Path.of(args[0],file)))) throw new AssertionError(file);
            }
        }
        if (!display("Accessibility",false).equals("Accessibility")) throw new AssertionError();
        if (!display("\u05d0\u05d1",true).equals("\u05d1\u05d0")) throw new AssertionError();
        var shaper = NumericShaper.getShaper(NumericShaper.Range.ARABIC);
        var text = new AttributedString("123");
        text.addAttribute(TextAttribute.NUMERIC_SHAPING,shaper);
        var bidi = new Bidi();
        bidi.setPara(text.getIterator());
        char[] digits = "123".toCharArray();
        shaper.shape(digits,0,3);
        if (digits[0] != '\u0661') throw new AssertionError();
        var support = new PropertyChangeSupport(digits);
        int[] seen = {0};
        support.addPropertyChangeListener("menu",e -> seen[0]++);
        support.fireIndexedPropertyChange("menu",2,false,true);
        if (seen[0]!=1) throw new AssertionError();
        System.out.println("Client menu text, ICU numeric shaping and indexed property events passed.");
    }
}
