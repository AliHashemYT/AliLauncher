"""Create a scoped audio-format JNI session and real host boundary tests."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
source=HERE/'session.cpp';assert not source.exists()
text=(ROOT/'native/nio-options-probe-v1/session.cpp').read_text()
text=text.replace('ps4java_gpu_java_options','ps4java_gpu_java_audio_format').replace('Java OPTIONS','Java AUDIO FORMAT').replace('OptionsRuntimeProbe','AudioFormatRuntimeProbe').replace('javaOptions','javaAudioFormat').replace('state.checks!=41','state.checks!=32')
source.write_text(text)
target=HERE/'test-session.py';assert not target.exists()
text=(ROOT/'native/nio-options-probe-v1/test-session-v2.py').read_text()
text=text.replace('production selector JNI wrapper and actual41-check host fixture logic','production audio-format JNI wrapper and actual32-check source host fixture logic')
text=text.replace('nio-options-java-session-reference-v2','audio-format-java-session-reference-v1').replace('nio-options-java-session-v2','audio-format-java-session-v1').replace('nio-options-java-probe-v2','java-audio-format-subset-v2')
text=text.replace('ps4java_gpu_java_options','ps4java_gpu_java_audio_format').replace('javaOptions','javaAudioFormat').replace('OptionsRuntimeProbe','AudioFormatRuntimeProbe').replace('OptionsSessionReference','AudioFormatSessionReference').replace('options-session.dll','audio-format-session.dll')
text=text.replace("'-Dps4java.options.requireKqueue=false'", "'--patch-module','java.desktop='+str(Path(ref['outputDirectory'])/'classes')")
text=text.replace("'return 40;'", "'return 31;'").replace("v['result']==41", "v['result']==32").replace('expectedChecks=41','expectedChecks=32')
text=text.replace('passed_actual_options_jni_session_host_reference','passed_actual_audio_format_jni_session_host_reference')
target.write_text(text);print('Created separate audio-format session and boundary test.')
