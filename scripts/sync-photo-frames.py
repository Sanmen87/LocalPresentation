"""Copy the authored validated catalog into the standalone frontend build context."""
from pathlib import Path
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from app.photo_frames import catalog
target=ROOT/'frontend/src/features/photoFrameCatalog.json'
target.write_text(json.dumps(catalog(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Synchronized photo-frame catalog')
