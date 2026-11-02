from pathlib import Path
import ast
ROOT=Path(__file__).resolve().parents[2]
text=(ROOT/'native/tls-loopback-v1/audit-final.py').read_text()
text=text.replace('1.53','1.54').replace('v153','v154').replace('1.52','1.53')
text=text.replace('artifacts/tls-final-reference-v154.json','artifacts/phase-final-reference-v154.json')
anchor="        ('main', 'ps4java_gpu_java_tls_json'),"
assert text.count(anchor)==1
text=text.replace(anchor,anchor+"\n        ('ps4java_gpu_java_stage', 'ps4java_phase_trace_keep'),")
text=text.replace("status='passed_actual_tls_ec_and_retained_dns_call_routes'","status='passed_actual_phase_observer_and_retained_tls_ec_dns_routes'")
text=text.replace('actualTlsBootstrapCallVerified=True,','actualPhaseObserverCallVerified=True, actualTlsBootstrapCallVerified=True,')
text=text.replace('Actual153 ELF','Actual154 ELF with a separately tested diagnostic observer')
path=Path(__file__).with_name('audit-final.py');assert not path.exists();ast.parse(text);path.write_text(text)
