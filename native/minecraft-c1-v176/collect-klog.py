"""Bounded read-only kernel-log capture; sends no controller or console command."""
from pathlib import Path
from datetime import datetime,timezone
import json,socket,time
from build import ROOT,bind

def main():
 out=Path('D:/PS4-Java-Builds/minecraft-c1-console-1.76')/datetime.now(timezone.utc).strftime('klog-%Y%m%dT%H%M%S%fZ');out.mkdir(parents=True)
 data=bytearray();error=None;deadline=time.monotonic()+8
 try:
  with socket.create_connection(('192.168.1.18',3232),timeout=2)as s:
   s.settimeout(2)
   while len(data)<4*1024*1024 and time.monotonic()<deadline:
    try:block=s.recv(min(65536,4*1024*1024-len(data)))
    except socket.timeout:break
    if not block:break
    data.extend(block)
 except OSError as e:error=str(e)
 path=out/'kernel.log';path.write_bytes(data)
 report=dict(schema=1,status='bounded_read_only_kernel_log_capture',endpoint='192.168.1.18:3232',log=bind(path),error=error,consoleControlled=False,
  scope='Kernel ring buffer may contain earlier or unrelated events. Match title PSJV00003, app version, timestamps and ELF module addresses before attributing a crash to a collected game run.')
 (out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(report=str(out/'receipt.json'),bytes=len(data),error=error)))

if __name__=='__main__':main()
