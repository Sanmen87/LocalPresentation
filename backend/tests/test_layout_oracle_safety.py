"""Safety contract for the isolated static HTML design oracle."""
import importlib.util
from pathlib import Path
import sys
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'backend/tests'))


def oracle_module():
    spec=importlib.util.spec_from_file_location('layout_oracle',ROOT/'scripts/check-layout-oracle.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_oracle_html_has_no_script_network_or_local_file_access():
    from canvas_acceptance_fixture import source
    brief,deck=source('a4-cover',str(uuid4()));module=oracle_module();slide=deck.slides[0]
    document=module.oracle_html(deck,slide,lambda identity:'data:image/png;base64,AA==',lambda identity:'data:font/woff2;base64,AA==')
    lowered=document.lower()
    assert '<script' not in lowered and 'http://' not in lowered and 'https://' not in lowered and 'file://' not in lowered
    assert "default-src 'none'" in document and 'data:' in document


def test_oracle_browser_is_offline_without_js_and_not_referenced_by_production():
    source=(ROOT/'scripts/check-layout-oracle.py').read_text(encoding='utf-8')
    assert 'java_script_enabled=False' in source and 'offline=True' in source
    for root in (ROOT/'backend/app',ROOT/'frontend/src'):
        for path in root.rglob('*'):
            if path.is_file() and path.suffix in ('.py','.ts','.tsx','.j2'):
                content=path.read_text(encoding='utf-8')
                assert 'check-layout-oracle' not in content and 'oracle_html' not in content
