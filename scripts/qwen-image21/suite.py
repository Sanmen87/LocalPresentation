"""Run bounded Qwen cases sequentially, checkpointing each through run.py."""
import json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def run(*args):subprocess.run([sys.executable,str(HERE/'run.py'),*map(str,args),*(['--maintenance'] if '--maintenance' in sys.argv else [])],check=True)
def main():
 cases=json.loads((HERE/'prompts.json').read_text(encoding='utf-8'))
 # Cold control first, unmodified. Later distinct seeds exclude graph-cache hits.
 run('--case',cases[0]['id'])
 run('--case',cases[0]['id'],'--seed',2026121600,'--label','vault-warm-repeat-768')
 run('--case',cases[0]['id'],'--seed',2026121601,'--label','vault-warm-repeat2-768')
 run('--case',cases[0]['id'],'--width',1024,'--height',1024,'--label','vault-1024')
 run('--case',cases[1]['id'],'--width',768,'--height',1024,'--label','vault-portrait')
 run('--case',cases[1]['id'],'--width',1024,'--height',768,'--label','vault-landscape')
 for case in cases[1:]:run('--case',case['id'])
 run('--case',cases[1]['id'],'--label','vault-native-alpha','--seed',2026122600,'--prompt','A single heavy brushed-metal safe with a circular vault door, visible hinges and locking bolts. One glowing teal circular check-mark seal attached to its door. Isolated complete object with a transparent background and clean alpha edges. Product photography. No floor, shadow, text, letters, labels, UI, checkerboard pattern or painted backdrop.')
 reference=HERE.parents[1]/'test-results/qwen-image21-xpu/qwen/01-vault-original-768x768-s2026120600/image.png'
 run('--case',cases[0]['id'],'--label','vault-reference-edit','--seed',2026123600,'--reference',reference,'--prompt','Keep the same vault, camera angle, circular door, geometry and composition from the reference image. Change the glowing accents to warm amber and place a small gold key beside the vault. Preserve all other objects. No text or UI elements.','--release')
 print('Qwen sequential suite finished; visual review still required',flush=True)
if __name__=='__main__':main()
