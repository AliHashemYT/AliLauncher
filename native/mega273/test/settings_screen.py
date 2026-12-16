"""AliLauncher by AliHashemYT. PC check of 2.73 with the real 26.4 + Fabric + Controlify and the PS4's set of Java classes:
the whole controller test of 2.71, then every page of Controlify's controller settings and of its global settings.
usage: python settings_screen.py [--old]     --old: the classes of 2.71, which must crash there as on the PS4"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
OLD = '--old' in sys.argv
sys.argv = [sys.argv[0], '26.4', 'pad', '420']
sys.path[:0] = [str(HERE.parents[1] / 'mega271/controller/test'), str(HERE.parent)]
import host as h, sources
h.OUT = Path('G:/OrbisCraft-Builds/mega273-host') / ('old' if OLD else 'new'); h.OUT.mkdir(parents=True, exist_ok=True)
h.GAME25 = sources.merged(h.OUT / 'game25-sources', not OLD)
import run_host_game as game

STEP = '''        settings();

        act(pad::detach);
'''
CODE = '''
    static Object field(Object o, Class<?> c, String n) throws Exception { var f = c.getDeclaredField(n); f.setAccessible(true); return f.get(o); }
    static Object entry(GuiEventListener g) {
        if (g.getClass().getSimpleName().equals("ProfileSlotEntry")) return g;
        if (g instanceof ContainerEventHandler c) for (GuiEventListener x : c.children()) { Object e = entry(x); if (e != null) return e; }
        return null;
    }
    /** Every page, with the pad going down through its options, so that their help texts and pictures are asked for. */
    static void pages(String name) throws Exception {
        ok(screen().equals("YACLScreen"), name + " opened: " + screen());
        Screen s = on(() -> mc().gui.screen());
        var bar = field(s, s.getClass(), "tabNavigationBar");
        var list = (java.util.List<?>) bar.getClass().getMethod("getTabs").invoke(bar);
        for (int i = 0; i < list.size(); i++) {
            int n = i; act(() -> { try { bar.getClass().getMethod("selectTab", int.class, boolean.class).invoke(bar, n, false); } catch (Exception e) { throw new RuntimeException(e); } });
            Thread.sleep(500); for (int k = 0; k < 14; k++) press(VirtualPad.DOWN);
            shot("settings-" + name + "-" + i + ".png");
            ok(screen().equals("YACLScreen"), name + " page " + (i + 1) + " of " + list.size());
        }
    }
    static void settings() throws Exception {
        Class<?> settings = Class.forName("dev.isxander.controlify.impl.gui.screen.ControlifySettingsScreen");
        act(() -> { try { mc().gui.setScreen((Screen) settings.getConstructor(Screen.class).newInstance((Screen) null)); } catch (Exception e) { throw new RuntimeException(e); } });
        Thread.sleep(1500); shot("settings-list.png");
        Object row = on(() -> entry(mc().gui.screen())); ok(row != null, "the controller is listed");
        var open = row.getClass().getDeclaredMethod("onSettingsButtonPressed"); open.setAccessible(true);
        act(() -> { try { open.invoke(row); } catch (Exception e) { throw new RuntimeException(e.getCause()); } });
        Thread.sleep(1500); pages("controller");
        act(() -> { try { mc().gui.setScreen((Screen) Class.forName("dev.isxander.controlify.impl.gui.screen.GlobalSettingsScreenFactory").getMethod("createGlobalSettingsScreen", Screen.class).invoke(null, (Screen) null)); } catch (Exception e) { throw new RuntimeException(e.getCause()); } });
        Thread.sleep(1500); pages("global");
        act(() -> mc().gui.setScreen(null)); Thread.sleep(500);
    }
}
'''


def test_mod(cp):
    import shutil
    src = h.OUT / 'mod-src'
    if src.exists(): shutil.rmtree(src)
    shutil.copytree(h.HERE / 'mod/src', src)
    p = src / 'ali269test/PadTest.java'; t = p.read_text(encoding='utf8')
    a = '        act(pad::detach);\n'; assert t.count(a) == 1
    t = t.replace(a, STEP).rstrip(); assert t.endswith('}')
    p.write_text(t[:-1] + CODE, encoding='utf8')
    work, jar = h.OUT / 'testmod', h.OUT / 'ali269padtest.jar'
    h.javac(work, cp + [h.DEPS / 'mods/controlify-4.1.0+mc26.4-universal.jar', h.DEPS / 'libs/fabric-loader-0.20.1.jar'], sorted(src.rglob('*.java')))
    import zipfile
    with zipfile.ZipFile(jar, 'w') as z:
        z.write(h.HERE / 'mod/fabric.mod.json', 'fabric.mod.json')
        for c in work.rglob('*.class'): z.write(c, c.relative_to(work).as_posix())
    return jar


game.test_mod = test_mod
sys.exit(game.main())
