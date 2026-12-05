"""Original hand-authored geometric paths; local project license, no vendor assets."""
import json
from pathlib import Path
CATALOG=json.loads(Path(__file__).with_name('icon_catalog.json').read_text(encoding='utf-8'))
