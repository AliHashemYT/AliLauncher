# Native network module candidate 1.50

`package.py` packages the exact 1.50 session. `stage.py --host 192.168.1.18
--port 2121 --upload` verifies source closure, the preserved 1.49 gate and
actual rejected run, the module-load delta, payloads and static checks. It
freezes inputs and verifies the complete FTP readback. `freeze_149.py` rehashes
every reused copy; no completed ancestor is modified.

`record.py` accepts only the exact package/build/run. It requires module load
and Net initialization success, ordered pool/DNS/release stages, all prior
workload assertions, Java NativePRNG results and clean shutdown. The module
failure cases cannot pass. Returning home alone does not establish success.
The user's manual launch/exit observation remains separate evidence. No remote
console control or repeated physical keyboard/mouse exercise is used.
