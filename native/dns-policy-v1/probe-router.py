"""Query only the user-selected router; no OS/console DNS changes or credentials."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib,json,socket,struct,time
ROOT=Path(__file__).resolve().parents[2];SERVER='192.168.1.1'
HOSTS=('piston-meta.mojang.com','login.microsoftonline.com','api.minecraftservices.com')
def binding(p):
    p=Path(p).resolve();b=p.read_bytes();return dict(path=str(p),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def read_exact(s,n):
    b=bytearray()
    while len(b)<n:
        piece=s.recv(n-len(b))
        if not piece:raise EOFError('Truncated DNS TCP response')
        b.extend(piece)
    return bytes(b)
def name_end(b,pos):
    while True:
        if pos>=len(b):raise ValueError('Name bounds')
        n=b[pos];pos+=1
        if not n:return pos
        if n&0xc0==0xc0:
            if pos>=len(b):raise ValueError('Pointer bounds')
            return pos+1
        if n>63 or pos+n>len(b):raise ValueError('Label bounds')
        pos+=n
def main():
    target=ROOT/'artifacts/router-dns-reference-v1.json';assert not target.exists()
    out=Path('D:/PS4-Java-Builds/router-dns-reference-v1')/datetime.now(timezone.utc).strftime('run-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
    rows=[]
    for i,host in enumerate(HOSTS):
        ident=0x5100+i;query=struct.pack('!6H',ident,0x0100,1,0,0,0)+b''.join(bytes([len(v)])+v.encode('ascii') for v in host.split('.'))+b'\0'+struct.pack('!2H',1,1)
        started=time.monotonic();row=dict(host=host,server=SERVER,queryType='A')
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
                s.settimeout(4);s.connect((SERVER,53));s.send(query);answer=s.recv(65535)
            if len(answer)<12:raise ValueError('Header bounds')
            header=struct.unpack_from('!6H',answer);assert header[0]==ident and header[1]&0x8000
            tcp=bool(header[1]&0x0200)
            if tcp:
                with socket.create_connection((SERVER,53),timeout=4) as s:
                    s.sendall(struct.pack('!H',len(query))+query);length=struct.unpack('!H',read_exact(s,2))[0]
                    if length<12 or length>65535:raise ValueError('TCP length')
                    answer=read_exact(s,length)
                header=struct.unpack_from('!6H',answer);assert header[0]==ident and header[1]&0x8000 and not header[1]&0x0200
            raw=out/(host+'.dns');raw.write_bytes(answer);pos=12
            for _ in range(header[2]):pos=name_end(answer,pos)+4;assert pos<=len(answer)
            ipv4=[]
            for _ in range(header[3]):
                pos=name_end(answer,pos);assert pos+10<=len(answer)
                typ,cls,ttl,n=struct.unpack_from('!HHIH',answer,pos);pos+=10;assert pos+n<=len(answer)
                if typ==cls==1 and n==4:ipv4.append(socket.inet_ntoa(answer[pos:pos+4]))
                pos+=n
            row.update(status='answered',rcode=header[1]&15,answerRecords=header[3],ipv4Addresses=ipv4,tcpFallback=tcp,rawResponse=binding(raw),positive=header[1]&15==0 and bool(ipv4))
        except (OSError,EOFError,ValueError,AssertionError) as e:row.update(status='failed',failureType=type(e).__name__,positive=False)
        row['elapsedMilliseconds']=round((time.monotonic()-started)*1000);rows.append(row)
    value=dict(schema=1,status='pc_direct_router_dns_observations',recordedAtUtc=datetime.now(timezone.utc).isoformat(),selectedServer=SERVER,selection='User selected router for application-only DNS; console127.0.0.1/0.0.0.0 unchanged.',queries=rows,allPositive=all(r['positive'] for r in rows),consoleTested=False,systemDnsChanged=False,credentialsUsed=False,inputs=[binding(__file__)],scope='Direct PC queries to the selected router, not Windows default resolution or PS4 evidence. Fixed public service names only; no alternate server fallback.')
    target.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(status=value['status'],allPositive=value['allPositive'],queries=rows,report=str(target))))
if __name__=='__main__':main()
