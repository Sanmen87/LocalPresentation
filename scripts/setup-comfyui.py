"""Install the official ComfyUI runtime in an isolated workspace; never AI weights."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parents[1]
COMFY_TAG='v0.47.0'
TORCH='2.14.1+xpu'
VISION='0.29.1+xpu'
ORIGIN='https://github.com/Comfy-Org/ComfyUI.git'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--install',action='store_true');args=parser.parse_args()
    if not args.install:raise SystemExit('Use --install to install the isolated runtime, without model weights')
    if sys.platform!='win32':raise SystemExit('This setup selects Windows / Intel XPU wheels; use a compatible runtime on other systems')
    folder=(ROOT/'.cache/comfy-runtime').resolve()
    if folder.parent!= (ROOT/'.cache').resolve() or folder.is_symlink():raise SystemExit('Runtime must remain in the workspace cache')
    folder.mkdir(parents=True,exist_ok=True);repo=folder/'ComfyUI';env=folder/'.venv';git=shutil.which('git')
    if not git:raise SystemExit('Git is required')
    if not repo.exists():subprocess.run([git,'clone','--depth','1','--branch',COMFY_TAG,ORIGIN,str(repo)],check=True)
    else:
        remote=subprocess.check_output([git,'-C',str(repo),'remote','get-url','origin'],text=True).strip()
        tag=subprocess.check_output([git,'-C',str(repo),'describe','--tags','--exact-match'],text=True).strip()
        if remote!=ORIGIN or tag!=COMFY_TAG:raise SystemExit('Existing runtime has a different origin/version; it was not overwritten')
    if not (env/'Scripts/python.exe').exists():venv.EnvBuilder(with_pip=True).create(env)
    python=env/'Scripts/python.exe';environment={**os.environ,'PIP_CACHE_DIR':str(folder/'pip-cache'),'PIP_CONFIG_FILE':os.devnull,'PIP_DISABLE_PIP_VERSION_CHECK':'1','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
    constraints=folder/'xpu-constraints.txt';constraints.write_text(f'torch=={TORCH}\ntorchvision=={VISION}\n',encoding='utf-8')
    def pip(*items):subprocess.run([str(python),'-m','pip','--disable-pip-version-check','install','--no-input','--retries','2','--timeout','60',*items],env=environment,check=True)
    pip('torch=='+TORCH,'torchvision=='+VISION,'--index-url','https://download.pytorch.org/whl/xpu','--extra-index-url','https://pypi.org/simple')
    pip('-r',str(repo/'requirements.txt'),'-c',str(constraints))
    probe='import json,torch; ok=torch.xpu.is_available(); value=float(torch.ones((8,8),device="xpu").sum().item()) if ok else None; print(json.dumps({"torch":torch.__version__,"xpu_available":ok,"kernel_probe":value,"device":torch.xpu.get_device_name(0) if ok else None,"vram_total":torch.xpu.get_device_properties(0).total_memory if ok else None})); torch.xpu.empty_cache() if ok else None'
    info=json.loads(subprocess.check_output([str(python),'-c',probe],env=environment,text=True))
    commit=subprocess.check_output([git,'-C',str(repo),'rev-parse','HEAD'],text=True).strip()
    info.update(tag=COMFY_TAG,commit=commit,origin=ORIGIN,created_at=datetime.now(timezone.utc).isoformat(),models_downloaded=False)
    (folder/'runtime.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    frozen=subprocess.check_output([str(python),'-m','pip','freeze'],env=environment,text=True)
    (folder/'environment.lock.txt').write_text(frozen,encoding='utf-8');print(json.dumps(info),flush=True)
    if not info['xpu_available'] or info['kernel_probe']!=64:raise SystemExit('Runtime installed, but Intel XPU is unavailable; no driver or system settings were changed')


if __name__=='__main__':main()
