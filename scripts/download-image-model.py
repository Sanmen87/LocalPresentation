"""Explicit, resumable download of the reviewed SDXL base checkpoint, with SHA verification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT=Path(__file__).resolve().parents[1]
REVISION='462165984030d82259a11f4367a4eed129e94a7b'
NAME='sd_xl_base_1.0.safetensors'
SIZE=6938078334
SHA256='31e35c80fc4829d14f90153f4c74cd59c90b779f6afe05a74cd6120b893f7e5b'
URL=f'https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/resolve/{REVISION}/{NAME}'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--download-sdxl-base',action='store_true');args=parser.parse_args()
    if not args.download_sdxl_base:raise SystemExit('Explicit --download-sdxl-base is required; see docs/PHASE3_IMAGES.md for source, license and size')
    folder=ROOT/'.cache/comfy-runtime/ComfyUI/models/checkpoints'
    if folder.is_symlink() or not folder.resolve().is_relative_to((ROOT/'.cache/comfy-runtime').resolve()):raise SystemExit('Unexpected model directory')
    folder.mkdir(parents=True,exist_ok=True);target=folder/NAME;partial=folder/(NAME+'.part')
    lock_path=folder/(NAME+'.download.lock')
    if lock_path.is_symlink():raise SystemExit('Refusing symlink download lock')
    lock=lock_path.open('a+b')
    lock.seek(0)
    try:
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    except OSError:raise SystemExit('Another model download is already running; partial files were left unchanged')
    if target.is_symlink() or partial.is_symlink():raise SystemExit('Refusing symlink model targets')
    path=target if target.exists() else partial
    if not target.exists():
        offset=partial.stat().st_size if partial.exists() else 0
        if offset>SIZE:raise SystemExit('Partial file exceeds reviewed model size; it was left unchanged')
        if shutil.disk_usage(folder).free<SIZE-offset+512*1024**2:raise SystemExit('Insufficient free disk space')
        if offset<SIZE:
            ranges=[(start,min(SIZE,start+256*1024**2)-1) for start in range(offset,SIZE,256*1024**2)]
            def segment(bounds):
                start,end=bounds;part=folder/f'{NAME}.range-{start}-{end}'
                if part.is_symlink():raise RuntimeError('Refusing symlink partial download')
                length=part.stat().st_size if part.exists() else 0
                if length>end-start+1:raise RuntimeError('Partial segment exceeds bounds')
                if length==end-start+1:return part
                for attempt in range(3):
                    length=part.stat().st_size if part.exists() else 0
                    if length==end-start+1:return part
                    try:
                        while length<end-start+1:
                            position=start+length;request_end=min(end,position+16*1024**2-1)
                            request=urllib.request.Request(URL+f'?download=true&lps_range={position}-{request_end}&connection={time.monotonic_ns()}',headers={'Range':f'bytes={position}-{request_end}'})
                            deadline=time.monotonic()+60
                            with urllib.request.urlopen(request,timeout=20) as response:
                                if response.status!=206 or response.headers.get('Content-Range')!=f'bytes {position}-{request_end}/{SIZE}':raise RuntimeError('Server did not confirm exact requested range')
                                received=0
                                with part.open('ab' if length else 'wb') as output:
                                    while chunk:=response.read(256*1024):
                                        received+=len(chunk)
                                        if received>request_end-position+1:raise RuntimeError('Segment exceeds reviewed byte range')
                                        output.write(chunk);length+=len(chunk)
                                        if time.monotonic()>deadline:raise TimeoutError('Segment connection deadline exceeded')
                                    output.flush();os.fsync(output.fileno())
                                if received!=request_end-position+1:raise OSError('Incomplete subrange')
                        if length!=end-start+1:raise OSError('Incomplete segment')
                        return part
                    except (OSError,TimeoutError) as error:
                        if attempt==2:raise
                        print(f'Retrying range {start}-{end} from {part.stat().st_size if part.exists() else 0} bytes: {type(error).__name__}',flush=True)
                        time.sleep(2)
            ready={};received=offset
            with ThreadPoolExecutor(max_workers=4) as pool:
                for future in as_completed({pool.submit(segment,bounds):bounds for bounds in ranges}):
                    part=future.result();ready[int(part.name.split('.range-')[1].split('-')[0])]=part;received+=part.stat().st_size
                    print(f'{received}/{SIZE} bytes received ({100*received/SIZE:.1f}%)',flush=True)
            with partial.open('ab' if offset else 'wb') as output:
                for start,end in ranges:
                    with ready[start].open('rb') as source:shutil.copyfileobj(source,output,8*1024**2)
                output.flush();os.fsync(output.fileno())
            # Each exact path is workspace-owned and range-named; no recursive cleanup.
            for part in ready.values():
                if part.resolve().parent!=folder.resolve():raise RuntimeError('Unexpected segment location')
                part.unlink()
    digest=hashlib.sha256()
    with path.open('rb') as source:
        while chunk:=source.read(8*1024**2):digest.update(chunk)
    if path.stat().st_size!=SIZE or digest.hexdigest()!=SHA256:raise SystemExit('Model size/hash mismatch; checkpoint was NOT activated')
    if not target.exists():os.replace(partial,target)
    manifest={'provider':'stabilityai','model':'SDXL base 1.0','filename':NAME,'revision':REVISION,'size':SIZE,'sha256':SHA256,'license':'CreativeML Open RAIL++-M','source':URL}
    (folder/(NAME+'.manifest.json')).write_text(json.dumps(manifest,indent=2),encoding='utf-8');print(json.dumps(manifest),flush=True)


if __name__=='__main__':main()
