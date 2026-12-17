"""AliLauncher - created and maintained by AliHashemYT. 2.77: java.desktop of 2.74 plus what popular mods still missed
(libraries/scan_mods.py): java.awt.Desktop, which says that there is no desktop, and javax.sound without any device."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'mega274/image'))
import desktop25
NATIVE = re.compile(r'^(DirectAudioDevice|MidiInDevice|MidiOutDevice|PortMixer|JavaSoundAudioClip|Platform\.)')
SOUND = ('javax/sound/sampled', 'javax/sound/midi', 'com/sun/media/sound')
PACKAGES = [*desktop25.PACKAGES, 'javax.sound.sampled.spi', 'javax.sound.midi', 'javax.sound.midi.spi']
DESKTOP = '''package java.awt;
import java.io.*;
import java.net.URI;
/** The PS4 has no desktop: the same answers as OpenJDK gives on a system without one. */
public class Desktop {
    public static enum Action { OPEN, EDIT, PRINT, MAIL, BROWSE, APP_EVENT_FOREGROUND, APP_EVENT_HIDDEN, APP_EVENT_REOPENED, APP_EVENT_SCREEN_SLEEP, APP_EVENT_SYSTEM_SLEEP, APP_EVENT_USER_SESSION,
        APP_ABOUT, APP_PREFERENCES, APP_OPEN_FILE, APP_PRINT_FILE, APP_OPEN_URI, APP_QUIT_HANDLER, APP_QUIT_STRATEGY, APP_SUDDEN_TERMINATION, APP_REQUEST_FOREGROUND, APP_HELP_VIEWER, APP_MENU_BAR, BROWSE_FILE_DIR, MOVE_TO_TRASH }
    private Desktop() {}
    private static UnsupportedOperationException no() { return new UnsupportedOperationException("Desktop API is not supported on the current platform"); }
    public static synchronized Desktop getDesktop() { throw no(); }
    public static boolean isDesktopSupported() { return false; }
    public boolean isSupported(Action action) { return false; }
    public void open(File file) throws IOException { throw no(); }
    public void edit(File file) throws IOException { throw no(); }
    public void print(File file) throws IOException { throw no(); }
    public void browse(URI uri) throws IOException { throw no(); }
    public void mail() throws IOException { throw no(); }
    public void mail(URI uri) throws IOException { throw no(); }
    public void browseFileDirectory(File file) { throw no(); }
    public boolean moveToTrash(File file) { throw no(); }
}
'''


def once(t, a, b):
    assert t.count(a) == 1, (t.count(a), a); return t.replace(a, b)


def services(tree, share):
    """uses and provides of javax.sound from the module's own description, without the providers that need native code."""
    t = re.sub(r'/\*.*?\*/', '', (Path(tree) / share / 'module-info.java').read_text(encoding='utf8'), flags=re.S); uses, provides = [], {}
    for s in re.findall(r'uses (javax\.sound\.\S+);', t): uses.append(s)
    for s, l in re.findall(r'provides (javax\.sound\.\S+) with([^;]+);', t):
        names = [n.strip() for n in l.split(',')]; provides[s] = [n for n in names if not NATIVE.match(n.rsplit('.', 1)[1] + '.')]
    return uses, {s: n for s, n in provides.items() if n}


def sound(tree, share, out):
    root, written = Path(tree) / share, []
    for f in SOUND:
        for p in sorted((root / f).rglob('*.java')):
            if p.name == 'package-info.java' or (f.startswith('com/') and NATIVE.match(p.name)): continue
            t = p.read_text(encoding='utf8')
            if f.startswith('com/'):
                assert not re.search(r'\bnative\b[^*\n"]*\(', t), p
                t = re.sub(r'^\s*Platform\.initialize\(\);[^\n]*\n', '', t, flags=re.M); t = t.replace('Platform.isBigEndian()', 'false')
            q = Path(out) / p.relative_to(root); q.parent.mkdir(parents=True, exist_ok=True); q.write_text(t, encoding='utf8'); written.append(q)
    p = Path(out) / 'java/awt/Desktop.java'; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(DESKTOP, encoding='utf8'); written.append(p)
    return written
