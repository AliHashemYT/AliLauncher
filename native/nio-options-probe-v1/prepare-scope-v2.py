"""Correct host-socket scope in a new report, preserving completed v1 evidence."""
from pathlib import Path
HERE=Path(__file__).parent
target=HERE/'build-v2.py';assert not target.exists()
text=(HERE/'build.py').read_text().replace('nio-options-java-probe-v1.json','nio-options-java-probe-v2.json').replace('nio-options-java-v1','nio-options-java-v2')
assert text.count('hostLoopbackUsed=True')==1
text=text.replace('hostLoopbackUsed=True','hostLoopbackUsed=False,hostSocketsUsed=True')
text=text.replace('compiled_target_options_fixture_and_checked_host_loopback_logic','compiled_target_options_fixture_and_checked_host_socket_logic')
target.write_text(text)
target=HERE/'test-session-v2.py';assert not target.exists()
text=(HERE/'test-session.py').read_text().replace('nio-options-java-probe-v1.json','nio-options-java-probe-v2.json').replace('nio-options-java-session-reference-v1.json','nio-options-java-session-reference-v2.json').replace('nio-options-java-session-v1','nio-options-java-session-v2')
target.write_text(text)
print('New v2 host-socket scope recipes created; v1 report metadata is retained as superseded.')
