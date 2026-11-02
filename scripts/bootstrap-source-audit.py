#!/usr/bin/env python3
"""AliLauncher — created and maintained by AliHashemYT.
Fetch the reviewed Windows scanner through certificate-validated HTTPS.
"""
from pathlib import Path
import hashlib,os,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[1]
VERSION='8.30.1'
SHA256='d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e'
def main():
    if os.name!='nt':raise SystemExit('Install Gitleaks8.30.1 for your OS and set GITLEAKS_BIN; this bootstrap is Windows-only.')
    folder=ROOT/'.deps/gitleaks-audit';folder.mkdir(parents=True,exist_ok=True)
    archive=folder/f'gitleaks_{VERSION}_windows_x64.zip'
    if not archive.is_file():
        partial=archive.with_suffix('.zip.part')
        subprocess.run(['curl.exe','--fail','--location','--silent','--show-error','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','33554432','--output',str(partial),f'https://github.com/gitleaks/gitleaks/releases/download/v{VERSION}/{archive.name}'],check=True)
        if hashlib.sha256(partial.read_bytes()).hexdigest()!=SHA256:raise SystemExit('Scanner checksum mismatch; nothing executed')
        partial.replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA256:raise SystemExit('Cached scanner archive mismatch; nothing executed')
    with zipfile.ZipFile(archive) as z:
        for name in ['gitleaks.exe','LICENSE']:
            data=z.read(name);dest=folder/name
            if not dest.exists() or dest.read_bytes()!=data:dest.write_bytes(data)
    r=subprocess.run([str(folder/'gitleaks.exe'),'version'],capture_output=True,text=True,check=True)
    if r.stdout.strip()!=VERSION:raise SystemExit('Unexpected scanner version')
    print(f'Verified Gitleaks{VERSION}; official archive SHA256 {SHA256}')
if __name__=='__main__':main()
