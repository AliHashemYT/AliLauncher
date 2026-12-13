"""Render every release's launch-argument templates against a fixed identity.

Fails if any release uses a ${placeholder} the generic launchers do not know, or
an argument rule feature that is new. This is the early warning that a new
Minecraft release changed the launcher contract.

  python tools/versions/args_render_test.py
"""
import sys
from common import releases, version_json
import era_receipt

KNOWN_FEATURES = {'is_demo_user', 'has_custom_resolution', 'has_quick_plays_support',
                  'is_quick_play_singleplayer', 'is_quick_play_multiplayer', 'is_quick_play_realms'}


def main():
    bad = []
    for vid in releases():
        vj = version_json(vid)
        game, jvm, unknown = era_receipt.render(vj)
        args = vj.get('arguments', {})
        feats = era_receipt.feature_names(args.get('game', [])) | era_receipt.feature_names(args.get('jvm', []))
        if unknown:
            bad.append(f'{vid}: unknown placeholders {unknown}')
        if feats - KNOWN_FEATURES:
            bad.append(f'{vid}: new rule features {sorted(feats - KNOWN_FEATURES)}')
        if any('${' in a for a in game + jvm):
            bad.append(f'{vid}: unrendered template left in arguments')
        if vid in ('1.8.9', '1.20.1', '26.3', '26.4'):
            assert '--version' in game and game[game.index('--version') + 1] == vid, vid
            assert '--accessToken' in game, vid
            assert '--assetIndex' in game and game[game.index('--assetIndex') + 1] == vj['assets'], vid
            # Demo and custom-resolution rules are off for the identity.
            assert '--demo' not in game and '--width' not in game, vid
    for b in bad:
        print('FAIL', b)
    print(f'{len(releases())} releases rendered, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
