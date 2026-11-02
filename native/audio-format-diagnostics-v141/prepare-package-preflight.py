"""Create a completed-package metadata check; fresh upload gets no cache."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'preflight-package-metadata.py';assert not target.exists()
text=(ROOT/'native/options-diagnostics-v140/preflight-metadata-v2.py').read_text().replace('1.40','1.41').replace('v140','v141')
text=text.replace('options-stage-metadata-preflight-v141-v2.json','audio-format-package-metadata-preflight-v141-v1.json').replace('stb_gates_options_v5.py','stb_gates_audio_format_v7.py').replace('passed_actual_options_outer_stage_metadata_preflight_only','passed_actual_audio_format_outer_package_metadata_preflight_only')
target.write_text(text);print(target)
