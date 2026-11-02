"""Wait for this already-running builder, then validate/upload once."""
from pathlib import Path
import argparse,ctypes,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--package-pid',required=True,type=int);a=p.parse_args()
 kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.OpenProcess.restype=ctypes.c_void_p
 kernel.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];kernel.CloseHandle.argtypes=[ctypes.c_void_p]
 handle=kernel.OpenProcess(0x100000,False,a.package_pid)
 if handle:
  try:
   deadline=time.monotonic()+3600
   while kernel.WaitForSingleObject(handle,1000)==0x102:
    if time.monotonic()>deadline:raise TimeoutError('Existing package builder did not finish')
  finally:kernel.CloseHandle(handle)
 report=ROOT/'artifacts/gpu-java-package-1.58.json';d=json.loads(report.read_text())
 assert d['status']=='native_java_gpu_experimental_package_structurally_validated' and d['appVersion']=='1.58'
 print('Completed159 package found; starting independent validation and one upload',flush=True)
 r=subprocess.run([sys.executable,'-u',str(HERE/'stage.py'),'--upload','--host','192.168.1.18','--port','2121'],cwd=ROOT)
 return r.returncode
if __name__=='__main__':raise SystemExit(main())
