import json
from io import BytesIO
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image, PngImagePlugin
from pypdf import PdfReader

from app.assets import AssetError, AssetStore, normalize_image
from app.db import ImageAsset, Project, Store
from app.main import create_app
from app.schemas import Presentation


def image_bytes(color="red", format="PNG", size=(240, 160), mode="RGB"):
    output = BytesIO()
    image = Image.new(mode, size, color)
    image.save(output, format=format)
    return output.getvalue()


def upload(client, project, content=None, media="image/png"):
    response = client.post(f"/api/projects/{project['id']}/assets/images?revision={project['revision']}&name=sample.png",
                           content=content or image_bytes(), headers={"Content-Type": media})
    assert response.status_code == 201, response.text
    return response.json()


def add_image(project, asset):
    deck = json.loads(json.dumps(project["presentation"]))
    deck["slides"][0]["elements"].append({"id": str(uuid4()), "kind": "image", "asset_id": asset["id"],
        "x": 800, "y": 300, "width": 300, "height": 200, "z_index": 20, "alt": 'Sample <image>', "object_fit": "contain"})
    return deck


def test_image_saved_embedded_exported_and_rendered(client, generated):
    asset = upload(client, generated)
    assert asset["width"] == 240 and asset["height"] == 160
    assert asset["media_type"] == "image/jpeg"
    deck = add_image(generated, asset)
    saved = client.put(f"/api/projects/{generated['id']}/presentation", json={"revision": generated["revision"], "presentation": deck})
    assert saved.status_code == 200
    assert saved.json()["presentation"]["slides"][0]["elements"][-1]["asset_id"] == asset["id"]
    html = client.get(f"/api/projects/{generated['id']}/export/html").text
    assert 'src="data:image/jpeg;base64,' in html
    assert 'Sample &lt;image&gt;' in html
    if client.get("/api/health").json()["pdf_available"]:
        pdf = client.get(f"/api/projects/{generated['id']}/export/pdf")
        assert pdf.status_code == 200
        assert len(PdfReader(BytesIO(pdf.content)).pages[0].images) >= 1
        slide_id = deck["slides"][0]["id"]
        png = client.get(f"/api/projects/{generated['id']}/slides/{slide_id}/preview.png")
        pixel = Image.open(BytesIO(png.content)).convert("RGB").getpixel((900, 400))
        assert pixel[0] > 230 and pixel[1] < 30 and pixel[2] < 30


def test_assets_are_scoped_to_the_project(client, generated, brief):
    asset = upload(client, generated)
    other = client.post("/api/projects", json=brief).json()
    assert client.get(f"/api/projects/{other['id']}/assets/images/{asset['id']}").status_code == 422
    deck = add_image(generated, asset)
    deck["project_id"] = other["id"]
    response = client.put(f"/api/projects/{other['id']}/presentation", json={"revision": other["revision"], "presentation": deck})
    assert response.status_code == 422


@pytest.mark.parametrize("content,media", [(b"<svg><script>alert(1)</script></svg>", "image/svg+xml"), (b"not an image", "image/png"), (image_bytes(), "image/jpeg")])
def test_invalid_or_mismatched_images_rejected(client, generated, content, media):
    response = client.post(f"/api/projects/{generated['id']}/assets/images?revision={generated['revision']}", content=content, headers={"Content-Type": media})
    assert response.status_code == 422


def test_upload_limits_and_revision(client, generated):
    url = f"/api/projects/{generated['id']}/assets/images?revision={generated['revision']}"
    assert client.post(url, content=b"x" * (10 * 1024 * 1024 + 1), headers={"Content-Type": "image/png"}).status_code == 413
    assert client.post(url + "0", content=image_bytes(), headers={"Content-Type": "image/png"}).status_code == 409
    # A valid image larger than the generic JSON-body limit is accepted and
    # reencoded, dropping non-image trailing bytes from the stored result.
    asset = upload(client, generated, image_bytes() + b"x" * (1024 * 1024 + 1))
    assert asset["byte_size"] < 1024 * 1024


def test_alpha_metadata_orientation_and_dimensions_are_normalized():
    original = Image.new("RGBA", (80, 40), (0, 100, 0, 100))
    metadata = PngImagePlugin.PngInfo(); metadata.add_text("private", "do not retain")
    raw = BytesIO(); original.save(raw, format="PNG", pnginfo=metadata)
    content, media, width, height = normalize_image(raw.getvalue(), "image/png")
    result = Image.open(BytesIO(content))
    assert media == "image/png" and (width, height) == (80, 40)
    assert result.getpixel((10, 10))[3] == 100
    assert "private" not in result.info
    original = Image.new("RGB", (80, 40), "red")
    exif = Image.Exif(); exif[274] = 6
    raw = BytesIO(); original.save(raw, format="JPEG", exif=exif)
    content, _, width, height = normalize_image(raw.getvalue(), "image/jpeg")
    assert (width, height) == (40, 80)
    assert not Image.open(BytesIO(content)).getexif()


def test_pixel_limit_and_animation_rejected():
    with pytest.raises(AssetError, match="16 Мп"):
        normalize_image(image_bytes(size=(4001, 4000)), "image/png")
    frames = [Image.new("RGBA", (10, 10), color) for color in ("red", "blue")]
    output = BytesIO(); frames[0].save(output, format="PNG", save_all=True, append_images=frames[1:])
    with pytest.raises(AssetError, match="анимации"):
        normalize_image(output.getvalue(), "image/png")


def test_restart_preserves_assets_and_detects_missing_bytes(settings, brief):
    with TestClient(create_app(settings)) as client:
        project = client.post("/api/projects", json=brief).json()
        asset = upload(client, project)
        expected = client.get(f"/api/projects/{project['id']}/assets/images/{asset['id']}").content
    app = create_app(settings)
    with TestClient(app) as client:
        assert client.get(f"/api/projects/{project['id']}/assets/images/{asset['id']}").content == expected
        with app.state.store.session() as session:
            path = AssetStore(app.state.store).path(session.get(ImageAsset, asset["id"]))
        path.write_bytes(b"corrupt")
        assert client.get(f"/api/projects/{project['id']}/assets/images/{asset['id']}").status_code == 422


def test_ir_10_migrates_without_losing_text(generated):
    old = generated["presentation"]
    old["schema_version"] = "1.0"
    upgraded = Presentation.model_validate(old)
    assert upgraded.schema_version == "1.15"
    assert upgraded.slides[0].title == old["slides"][0]["title"]


def test_image_upload_and_fetch_require_configured_api_token(settings, brief):
    app = create_app(settings.model_copy(update={"api_token": "image-test-token"}))
    headers = {"Authorization": "Bearer image-test-token"}
    with TestClient(app) as client:
        project = client.post("/api/projects", json=brief, headers=headers).json()
        url = f"/api/projects/{project['id']}/assets/images?revision={project['revision']}"
        assert client.post(url, content=image_bytes(), headers={"Content-Type": "image/png"}).status_code == 401
        response = client.post(url, content=image_bytes(), headers={**headers, "Content-Type": "image/png"})
        assert response.status_code == 201
        image_url = f"/api/projects/{project['id']}/assets/images/{response.json()['id']}"
        assert client.get(image_url).status_code == 401
        assert client.get(image_url, headers=headers).status_code == 200


def test_alembic_upgrades_existing_project_ir(tmp_path, generated):
    from alembic import command
    from alembic.config import Config
    from pathlib import Path
    store = Store(tmp_path / "legacy")
    config = Config(); config.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "app/migrations"))
    with store.engine.begin() as connection:
        config.attributes["connection"] = connection; command.upgrade(config, "0001")
    legacy = {**generated["presentation"], "schema_version": "1.0"}
    # Insert through the legacy table, not today's ORM (which has new columns).
    import sqlalchemy as sa
    with store.engine.begin() as connection:
        table = sa.Table("projects", sa.MetaData(), autoload_with=connection)
        connection.execute(table.insert().values(id=generated["id"], brief=generated["brief"], presentation=legacy,
                           revision=1, created_at="2026-01-01", updated_at="2026-01-01"))
    store.migrate()
    with store.session() as session:
        saved = session.get(Project, generated["id"])
        assert saved.presentation["schema_version"] == "1.15"
        assert saved.presentation["slides"] == legacy["slides"]
    store.engine.dispose()
