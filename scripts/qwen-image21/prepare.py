"""Explicit isolated runtime setup and authorized, hash-verified weight download."""
import argparse,hashlib,io,json,shutil,subprocess,tarfile,time,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];PILOT=ROOT/'.cache/qwen-image21-pilot'
COMFY='4ff9e8438fef74e5953a852e9ce22b738f0c837a'
GGUF='6ea2651e7df66d7585f6ffee804b20e92fb38b8a'
FILES=[
 ('unsloth/Qwen-Image-2.1-Turbo-GGUF','bd53e520a64472adaff780da0b2f2d7eb1605e30','qwen-image-2.1-turbo-Q4_K_M.gguf',4199565120,'8940e8b522af886e0c0f5afddf720e82dd223cb9a43580b5f61c4d740452ac20','diffusion_models'),
 ('Comfy-Org/Qwen-Image-2.1','aacf31a6d48e707f352ecba714cee0680da3479b','text_encoders/qwen3vl_8b_int8_convrot.safetensors',9350798360,'8bfd0f6e12abf2d2d697ecc888e5e90b0d6741d6708f05799f53afa560452e8f','text_encoders'),
 ('Comfy-Org/Qwen-Image-2.1','aacf31a6d48e707f352ecba714cee0680da3479b','vae/qwen_image_2.1_vae_bf16.safetensors',675509688,'bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9','vae')]

def prepare():
 source=ROOT/'.cache/comfy-runtime';dest=PILOT/'runtime';dest.mkdir(parents=True,exist_ok=True)
 commit=subprocess.check_output(['git','-C',str(source/'ComfyUI'),'rev-parse','HEAD'],text=True).strip();assert commit==COMFY,'Explicit compatibility review needed for another source version'
 repo=dest/'ComfyUI'
 if not repo.exists():
  raw=subprocess.check_output(['git','-C',str(source/'ComfyUI'),'archive','--format=tar',commit]);repo.mkdir()
  with tarfile.open(fileobj=io.BytesIO(raw)) as archive:archive.extractall(repo,filter='data')
 if not (dest/'venv-copy-complete.json').exists():
  shutil.copytree(source/'.venv',dest/'.venv',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  (dest/'venv-copy-complete.json').write_text(json.dumps(dict(source=str(source/'.venv'),completed=time.time())))
 nodes=repo/'custom_nodes/ComfyUI-GGUF'
 if not nodes.exists():
  with urllib.request.urlopen(f'https://codeload.github.com/city96/ComfyUI-GGUF/zip/{GGUF}',timeout=60) as r:data=r.read(8*1024*1024+1)
  assert len(data)<=8*1024*1024
  with zipfile.ZipFile(io.BytesIO(data)) as archive:
   for item in archive.infolist():
    target=nodes.joinpath(*Path(item.filename).parts[1:]);assert target.resolve().is_relative_to(nodes.resolve())
    if item.is_dir():target.mkdir(parents=True,exist_ok=True)
    else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.read(item))
 python=dest/'.venv/Scripts/python.exe'
 subprocess.run([str(python),'-m','pip','install','--only-binary=:all:','gguf==0.19.0','protobuf==7.36.2'],check=True)
 subprocess.run([str(python),'-m','pip','check'],check=True)
 lock=subprocess.check_output([str(python),'-m','pip','freeze'],text=True);(dest/'environment.lock.txt').write_text(lock,encoding='utf-8')
 (dest/'runtime.json').write_text(json.dumps(dict(comfy_commit=COMFY,gguf_commit=GGUF,port=8189,independent_environment=True,source_runtime_modified=False),indent=2))

def download():
 manifest=[]
 for repo,rev,name,size,sha,folder in FILES:
  target=PILOT/'models'/folder/Path(name).name;target.parent.mkdir(parents=True,exist_ok=True);part=target.with_suffix(target.suffix+'.part');start=time.monotonic()
  if not target.exists():
   for attempt in range(8):
    offset=part.stat().st_size if part.exists() else 0
    if offset==size:break
    if offset>size:raise RuntimeError('Oversized partial file')
    req=urllib.request.Request(f'https://huggingface.co/{repo}/resolve/{rev}/{name}?download=true',headers={'Range':f'bytes={offset}-'} if offset else {})
    try:
     with urllib.request.urlopen(req,timeout=90) as r:
      if offset and (r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {offset}-')):raise RuntimeError('Server did not honor exact resume range')
      with part.open('ab' if offset else 'wb') as out:
       last=time.monotonic()
       while chunk:=r.read(4*1024*1024):
        out.write(chunk);offset+=len(chunk)
        if offset>size:raise RuntimeError('Oversized download')
        if time.monotonic()-last>30:print(json.dumps(dict(file=name,bytes=offset,total=size)),flush=True);last=time.monotonic()
     if offset==size:break
    except Exception:
     if attempt==7:raise
     time.sleep(min(2**attempt,20))
   candidate=part
  else:candidate=target
  if candidate.stat().st_size!=size:raise RuntimeError('Incomplete download')
  with candidate.open('rb') as raw:digest=hashlib.file_digest(raw,'sha256').hexdigest()
  if digest!=sha:raise RuntimeError('SHA256 mismatch: '+name)
  if candidate==part:part.replace(target)
  manifest.append(dict(repo=repo,revision=rev,file=name,path=str(target),bytes=size,sha256=sha,verified=True,seconds=round(time.monotonic()-start,3)))
  (PILOT/'download-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print('Verified '+name,flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser(description='No weights downloaded by default. --download-authorized-weights requires prior explicit user approval; research license only.');parser.add_argument('--prepare-runtime',action='store_true');parser.add_argument('--download-authorized-weights',action='store_true');args=parser.parse_args()
 print(json.dumps(dict(files=[dict(repo=r,revision=v,file=n,bytes=s,sha256=h) for r,v,n,s,h,_ in FILES],total_bytes=sum(v[3] for v in FILES),license='Qwen Research: commercial use needs separate license'),indent=2))
 if args.prepare_runtime:prepare()
 if args.download_authorized_weights:download()
