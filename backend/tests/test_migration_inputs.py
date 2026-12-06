"""A clean clone must contain the immutable authored migration seeds."""
import hashlib,json
from pathlib import Path

def test_authored_migration_inputs_match_manifest_without_private_assets():
    directory=Path(__file__).resolve().parents[1]/'app/migrations/data'
    manifest=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    def public(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in ('asset_id','font_asset_id','source_project_id','image_generation','ai'):assert not item
                public(item)
        elif isinstance(value,list):
            for item in value:public(item)
    for filename,expected in manifest['files'].items():
        raw=(directory/filename).read_bytes()
        assert len(raw)==expected['bytes']
        assert hashlib.sha256(raw).hexdigest()==expected['sha256']
        public(json.loads(raw))
