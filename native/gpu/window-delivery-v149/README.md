# Native network setup candidate 1.49

`package.py` builds the separate candidate from
`artifacts/gpu-java-window-build-1.49.json`. `stage.py --host 192.168.1.18
--port 2121 --upload` verifies the complete source closure, exact delta from
1.48, all payloads, native import/lifecycle checks and receiver references,
then freezes inputs and uploads only the absent 1.49 package with full readback.
`freeze_148.py` rehashes every reused ancestor copy; completed versions remain
unchanged. The selected reuse test is `test-freeze-148.py`.

`record.py` accepts only exact 1.49 build/run evidence. It requires successful
native setup, ordered durable init/pool/DNS/release markers and the complete
prior workload plus Java DNS/random checks and clean shutdown. A user report
of return home alone cannot satisfy it. The void pool-destroy API is recorded
as a returned call, not a firmware cleanup status. No global NetTerm or remote
console control is used. Read `docs/native-gpu-stb-1.49.md` for scope.
