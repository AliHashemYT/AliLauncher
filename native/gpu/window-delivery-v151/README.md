# Application-only DNS candidate 1.51

`package.py` packages the selected 1.51 executable. Use **stage-v2.py** with
`--host 192.168.1.18 --port 2121 --upload`; it selects **network_gates-v2.py**,
retains complete ancestor gates and the actual failed 1.50 receipt, and checks
the policy object, direct-link options, compiled resolver routing, all payloads,
source closure and full readback. The first stage.py/gate remain preserved as
the pre-correction recipe; the compiler-driver/direct-LLD distinction is bound.

`freeze_150.py` rehashes reused frozen copies. `record.py` requires the exact
package/build/run, exercised selected-router policy, successful native lookup
and Java DNS assertions, unchanged prior work and clean shutdown. Returning
home or configuration alone cannot pass. No PS4 remote control is performed.
