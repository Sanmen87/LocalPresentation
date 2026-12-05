import json
import struct
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from fontTools.ttLib import TTFont
from pypdf import PdfReader

from app.assets import AssetError
from app.db import FontAsset, Project, Run
from app.fonts import MAX_FONT_UPLOAD, normalize_font
from app.main import create_app
from font_fixture import font_bytes


def upload_font(client, project, content=None):
    return client.post(f"/api/projects/{project['id']}/assets/fonts?revision={project['revision']}&name=Fixture.ttf",
                       content=content if content is not None else font_bytes(), headers={"Content-Type": "font/ttf"})


def test_trash_restore_preserves_deck_and_revision(client, app, generated):
    pid, revision = generated["id"], generated["revision"]
    assert client.delete(f"/api/projects/{pid}?revision={revision - 1}").status_code == 409
    removed = client.delete(f"/api/projects/{pid}?revision={revision}")
    assert removed.status_code == 200 and removed.json()["deleted_at"]
    assert all(p["id"] != pid for p in client.get("/api/projects").json())
    assert client.get("/api/projects?trashed=true").json()[0]["id"] == pid
    assert client.get(f"/api/projects/{pid}").status_code == 404
    assert client.get(f"/api/projects/{pid}/export/html").status_code == 404
    assert client.post(f"/api/projects/{pid}/generate").status_code == 404
    assert upload_font(client, generated).status_code == 404
    mirrored = json.loads((app.state.store.project_dir(pid) / "project.json").read_text(encoding="utf-8"))
    assert mirrored["deleted_at"] == removed.json()["deleted_at"]
    assert client.post(f"/api/projects/{pid}/restore?revision={revision}").status_code == 409
    restored = client.post(f"/api/projects/{pid}/restore?revision={removed.json()['revision']}").json()
    assert restored["deleted_at"] is None and restored["revision"] == revision + 2
    assert restored["presentation"] == generated["presentation"]
    assert not client.get("/api/projects?trashed=true").json()


def test_active_run_rejects_trash_and_font_upload(client, app, generated):
    with app.state.store.session.begin() as session:
        session.add(Run(project_id=generated["id"], status="queued", input=generated["brief"], provider="mock"))
    assert client.delete(f"/api/projects/{generated['id']}?revision={generated['revision']}").status_code == 409
    assert upload_font(client, generated).status_code == 409


@pytest.mark.parametrize("flavor", [None, "woff", "woff2"])
def test_font_normalization_and_names(flavor):
    content, name = normalize_font(font_bytes(flavor=flavor), "application/octet-stream")
    assert content[:4] == b"wOF2" and name == "Studio Fixture Regular"
    with TTFont(BytesIO(content)) as font:
        assert font.getBestCmap()[65] == "uni0041"


@pytest.mark.parametrize("content", [b"", b"not a font", b"ttcf" + b"\x00" * 100, b"wOF2" + b"\x00" * 60, b"x" * (MAX_FONT_UPLOAD + 1), font_bytes(fs_type=2), font_bytes(fs_type=0x100), font_bytes(fs_type=0x200)])
def test_reject_invalid_oversized_and_embedding_restricted_font(content):
    with pytest.raises(AssetError):
        normalize_font(content, "font/ttf")


def test_compressed_table_limit_checked_before_decompression():
    # A forged small totalSfntSize must not bypass the real table budget.
    content = bytearray(font_bytes(flavor="woff"))
    struct.pack_into(">I", content, 44 + 12, 21 * 1024 * 1024)
    with pytest.raises(AssetError):
        normalize_font(bytes(content), "font/woff")


def test_font_assets_embed_offline_and_survive_restart(client, app, generated, settings):
    uploaded = upload_font(client, generated)
    assert uploaded.status_code == 201, uploaded.text
    asset = uploaded.json(); pid = generated["id"]
    assert client.get(f"/api/projects/{pid}/assets/fonts").json() == [asset]
    assert client.get(f"/api/projects/{pid}/assets/fonts/{asset['id']}").content[:4] == b"wOF2"
    deck = json.loads(json.dumps(generated["presentation"]))
    title = next(el for el in deck["slides"][0]["elements"] if el["role"] == "title")
    title.update(text="AAA", font_asset_id=asset["id"], text_align="center", line_height=1.5)
    saved = client.put(f"/api/projects/{pid}/presentation", json={"revision": generated["revision"], "presentation": deck})
    assert saved.status_code == 200, saved.text
    html = client.get(f"/api/projects/{pid}/export/html").text
    assert "data:font/woff2;base64," in html and "lps-font-" in html
    assert "text-align:center" in html and "line-height:1.5" in html
    assert "font-src data:" in client.get(f"/api/projects/{pid}/preview").headers["content-security-policy"]
    if client.get("/api/health").json()["pdf_available"]:
        pdf = client.get(f"/api/projects/{pid}/export/pdf")
        assert pdf.status_code == 200, pdf.text[:200]
        fonts = PdfReader(BytesIO(pdf.content)).pages[0]["/Resources"]["/Font"]
        assert any("StudioFixture" in str(font.get_object().get("/BaseFont")) for font in fonts.values())
    with TestClient(create_app(settings)) as restarted:
        assert restarted.get(f"/api/projects/{pid}/assets/fonts/{asset['id']}").content[:4] == b"wOF2"
        assert restarted.get(f"/api/projects/{pid}").json()["presentation"] == saved.json()["presentation"]


def test_font_ownership_revision_auth_and_integrity(client, app, generated, brief, settings):
    asset = upload_font(client, generated).json()
    other = client.post("/api/projects", json=brief).json()
    assert client.get(f"/api/projects/{other['id']}/assets/fonts/{asset['id']}").status_code == 422
    deck = json.loads(json.dumps(generated["presentation"]))
    deck["project_id"] = other["id"]; deck["theme"]["font_asset_id"] = asset["id"]
    assert client.put(f"/api/projects/{other['id']}/presentation", json={"revision": other["revision"], "presentation": deck}).status_code == 422
    stale = {**generated, "revision": generated["revision"] - 1}
    assert upload_font(client, stale).status_code == 409
    secure = settings.model_copy(update={"api_token": "secret"})
    with TestClient(create_app(secure)) as secured:
        path = f"/api/projects/{generated['id']}/assets/fonts/{asset['id']}"
        assert secured.get(path).status_code == 401
        assert secured.get(path, headers={"Authorization": "Bearer secret"}).status_code == 200
    from app.fonts import FontStore
    with app.state.store.session() as session:
        row = session.get(FontAsset, asset["id"])
        FontStore(app.state.store).path(row).write_bytes(b"corrupt")
    assert client.get(f"/api/projects/{generated['id']}/assets/fonts/{asset['id']}").status_code == 422
