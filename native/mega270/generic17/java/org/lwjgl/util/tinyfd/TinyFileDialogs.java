/* AliLauncher, created and maintained by AliHashemYT.
 * 2.70: the two native dialog calls Minecraft 1.15 to 1.20.4 can make. A PS4 has no desktop dialogs, so a message goes
 * to the log with its default answer, and choosing a file gives "nothing chosen". */
package org.lwjgl.util.tinyfd;

import org.lwjgl.PointerBuffer;

public final class TinyFileDialogs {
    private TinyFileDialogs() {}

    public static boolean tinyfd_messageBox(CharSequence title, CharSequence message, CharSequence type, CharSequence icon, boolean defaultButton) {
        System.err.println("GENERIC17 message: " + title + ": " + message);
        return defaultButton;
    }

    public static String tinyfd_openFileDialog(CharSequence title, CharSequence folder, PointerBuffer patterns, CharSequence description, boolean many) {
        System.err.println("GENERIC17 no file dialog on this console: " + title);
        return null;
    }
}
