"""Derive isolated options Java/session recipes from the immutable TCP harness."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
for name in ('build.py','session.cpp','test-session.py'):
    target=HERE/name;assert not target.exists()
    text=(ROOT/'native/nio-tcp-probe-v1'/name).read_text()
    text=text.replace('nio-tcp','nio-options').replace('Tcp','Options').replace('tcp','options').replace('TCP','OPTIONS')
    text=text.replace('checks=32','checks=41').replace('==32','==41').replace('!=32','!=41').replace('expectedChecks=32','expectedChecks=41')
    text=text.replace('return 31;','return 40;')
    text=text.replace('actual32-check','actual41-check')
    if name=='build.py':
        a="scope='Two nonblocking IPv4 loopback channel cycles with bounded connect/accept, local/peer address identity, bidirectional data, scatter/gather, empty read, half-close EOF, cancellation and close. PC uses host socket implementations and explicitly disables only the BSD provider assertion. No target OPTIONS/DNS/TLS or physical input claim.'"
        b="scope='Two unconnected IPv4 socket cycles check supported options, no-delay, keepalive, reuse, buffer values, linger, Java validation errors and closed-state cleanup. Host socket implementations check fixture logic only; the BSD provider assertion is disabled explicitly. No target option/IP/multicast/IPv6/DNS/TLS or physical input claim.'"
        assert text.count(a)==1;text=text.replace(a,b)
    target.write_text(text);print(target)
