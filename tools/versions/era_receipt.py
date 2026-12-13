"""Per-version facts from Mojang's version JSON (no client jar needed), plus the
argument-template renderer used by args_render_test.py."""
import re
from fetch_meta import java_libraries, library_allowed

PINNED = {'1.8.9': 'eboot.bin legacy route (pinned)', '1.20.1': 'eboot.bin / game-c2.bin (pinned)',
          '26.3': 'game263.bin (pinned)'}

# Placeholders the generic launchers must fill. Anything else in a template is
# reported as unknown, which is the early warning for a new launcher contract.
IDENTITY = {
    'auth_player_name': 'Player', 'version_name': '{id}', 'game_directory': '/data/ps4java/instances/x',
    'assets_root': '/data/ps4java/assets', 'game_assets': '/data/ps4java/assets/virtual/legacy',
    'assets_index_name': '{assets}', 'auth_uuid': '00000000-0000-0000-0000-000000000000',
    'auth_access_token': 'redacted', 'auth_session': 'redacted', 'clientid': 'redacted',
    'auth_xuid': '0', 'user_type': 'msa', 'version_type': 'release', 'user_properties': '{}',
    'natives_directory': '/app0/natives', 'launcher_name': 'AliLauncher', 'launcher_version': '2.63',
    'classpath': 'CP', 'classpath_separator': ':', 'library_directory': '/data/ps4java/libraries',
    'resolution_width': '1920', 'resolution_height': '1080',
    'quickPlayPath': 'qp', 'quickPlaySingleplayer': 'w', 'quickPlayMultiplayer': 's', 'quickPlayRealms': 'r',
}
PLACEHOLDER = re.compile(r'\$\{([^}]+)\}')


def _rule_ok(rules, features):
    if not rules:
        return True
    ok = False
    for r in rules:
        if 'os' in r and r['os'].get('name') not in (None, 'linux'):
            continue
        if 'os' in r and r['os'].get('arch') not in (None, 'x86_64', 'x64'):
            continue
        if 'features' in r and any(features.get(k, False) != v for k, v in r['features'].items()):
            continue
        ok = r['action'] == 'allow'
    return ok


def feature_names(args):
    names = set()
    for a in args:
        if isinstance(a, dict):
            for r in a.get('rules', []):
                names.update(r.get('features', {}))
    return names


def render(vjson, features=None):
    """Render game and jvm args; return (game, jvm, unknown placeholders)."""
    features = features or {}
    ident = dict(IDENTITY)
    ident['version_name'] = vjson['id']
    ident['assets_index_name'] = vjson.get('assets', '')
    unknown = set()

    def sub(s):
        def rep(m):
            k = m.group(1)
            if k not in ident:
                unknown.add(k)
                return m.group(0)
            return ident[k]
        return PLACEHOLDER.sub(rep, s)

    def flatten(items):
        out = []
        for a in items:
            if isinstance(a, str):
                out.append(sub(a))
            elif _rule_ok(a.get('rules'), features):
                v = a['value']
                out.extend(sub(x) for x in ([v] if isinstance(v, str) else v))
        return out

    if 'arguments' in vjson:
        game = flatten(vjson['arguments'].get('game', []))
        jvm = flatten(vjson['arguments'].get('jvm', []))
    else:
        game = [sub(x) for x in vjson.get('minecraftArguments', '').split()]
        jvm = []
    return game, jvm, sorted(unknown)


def lwjgl_modules(vjson):
    mods = {}
    for lib in java_libraries(vjson):
        g, a, v = lib['name'].split(':')[:3]
        if g in ('org.lwjgl', 'org.lwjgl.lwjgl'):
            mods[a] = {'version': v, 'sha1': lib['sha1'], 'path': lib['path']}
    return mods


def receipt(vjson):
    vid = vjson['id']
    mods = lwjgl_modules(vjson)
    versions = sorted({m['version'] for m in mods.values()})
    lwjgl2 = any(v.startswith('2.') for v in versions)
    has_sdl = 'lwjgl-sdl' in mods
    has_glfw = 'lwjgl-glfw' in mods
    java = vjson.get('javaVersion', {}).get('majorVersion', 8)
    if vid in PINNED:
        route = 'existing: ' + PINNED[vid]
    elif lwjgl2:
        route = 'M4 generic LWJGL2 (Java 17 + legacy facade)'
    elif has_sdl:
        route = 'M2 generic Java 25 + SDL3 (game263 family)'
    elif java <= 17:
        route = 'M3 generic Java 17 + GLFW (game-c2 family)'
    else:
        route = 'M5 Java 25 + GLFW/GL (new game25gl.bin)'
    game, jvm, unknown = render(vjson)
    args = vjson.get('arguments', {})
    feats = sorted(feature_names(args.get('game', [])) | feature_names(args.get('jvm', [])))
    logging = vjson.get('logging', {}).get('client', {})
    return {
        'id': vid, 'type': vjson.get('type'), 'releaseTime': vjson.get('releaseTime'),
        'javaMajor': java, 'javaComponent': vjson.get('javaVersion', {}).get('component'),
        'mainClass': vjson.get('mainClass'),
        'lwjglVersions': versions, 'lwjglModules': sorted(mods), 'lwjgl2': lwjgl2,
        'hasSdl': has_sdl, 'hasGlfw': has_glfw, 'hasVulkan': 'lwjgl-vulkan' in mods,
        'argumentEra': 'arguments' if 'arguments' in vjson else 'minecraftArguments',
        'argumentFeatures': feats, 'unknownPlaceholders': unknown,
        'renderedGameArgCount': len(game), 'renderedJvmArgCount': len(jvm),
        'assetIndex': vjson.get('assetIndex', {}).get('id'), 'assets': vjson.get('assets'),
        'complianceLevel': vjson.get('complianceLevel'),
        'loggingFile': logging.get('file', {}).get('id'),
        'clientSha1': vjson.get('downloads', {}).get('client', {}).get('sha1'),
        'route': route,
        '_lwjgl': mods,
    }
