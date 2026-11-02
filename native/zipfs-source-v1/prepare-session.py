"""Create ZIP-provider session boundary checks, separate from frozen1.41."""
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
target=HERE/'session.cpp';assert not target.exists()
text=(ROOT/'native/audio-format-subset-v1/session.cpp').read_text().replace('ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs').replace('Java AUDIO FORMAT','Java ZIPFS').replace('AudioFormatRuntimeProbe','ZipfsRuntimeProbe').replace('javaAudioFormat','javaZipfs')
target.write_text(text)
target=HERE/'test-session.py';assert not target.exists()
text=(ROOT/'native/audio-format-subset-v1/test-session.py').read_text().replace('audio-format-java-session-reference-v1','zipfs-java-session-reference-v1').replace('audio-format-java-session-v1','zipfs-java-session-v1').replace('java-audio-format-subset-v2','java-zipfs-source-v1')
text=text.replace('ps4java_gpu_java_audio_format','ps4java_gpu_java_zipfs').replace('javaAudioFormat','javaZipfs').replace('AudioFormatRuntimeProbe','ZipfsRuntimeProbe').replace('AudioFormatSessionReference','ZipfsSessionReference').replace('audio-format-session.dll','zipfs-session.dll')
text=text.replace("'--patch-module','java.desktop='+str(Path(ref['outputDirectory'])/'classes')", "'--add-modules','jdk.zipfs','--patch-module','jdk.zipfs='+str(Path(ref['outputDirectory'])/'classes'),'-Djava.io.tmpdir='+str(out)")
text=text.replace('passed_actual_audio_format_jni_session_host_reference','passed_actual_zipfs_jni_session_host_reference').replace('audio-format JNI wrapper','ZIP-provider JNI wrapper')
target.write_text(text);print(target)
