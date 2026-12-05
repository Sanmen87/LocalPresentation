"""Project-owned fonts, normalized to WOFF2 and embedded without OS installation."""
from __future__ import annotations

import base64
import hashlib
import struct
from io import BytesIO
from uuid import UUID, uuid4

from fontTools.ttLib import TTFont
from fontTools.ttLib.woff2 import WOFF2DirectoryEntry
from sqlalchemy import func, select

from app.assets import AssetError
from app.core import atomic_write
from app.db import FontAsset, Store, font_data

MAX_FONT_UPLOAD = 5 * 1024 * 1024
MAX_FONT_DECODED = 20 * 1024 * 1024
FONT_MEDIA = {"font/ttf", "font/otf", "font/woff", "font/woff2", "application/octet-stream", "application/x-font-ttf", "application/x-font-opentype"}


def normalize_font(content: bytes, media_type: str) -> tuple[bytes, str]:
    if not content or len(content) > MAX_FONT_UPLOAD:
        raise AssetError("Шрифт должен быть не больше 5 МиБ")
    if media_type not in FONT_MEDIA:
        raise AssetError("Поддерживаются шрифты TTF, OTF, WOFF и WOFF2")
    signature = content[:4]
    if signature not in (b"\x00\x01\x00\x00", b"OTTO", b"wOFF", b"wOF2"):
        raise AssetError("Некорректный формат шрифта; коллекции TTC не поддерживаются")
    try:
        if signature in (b"wOFF", b"wOF2"):
            if len(content) < 48 or struct.unpack_from(">I", content, 16)[0] > MAX_FONT_DECODED:
                raise ValueError("Compressed font exceeds decoded limit")
            count = struct.unpack_from(">H", content, 12)[0]
            if count > 128:
                raise ValueError("Too many font tables")
            if signature == b"wOFF":
                lengths = [struct.unpack_from(">I", content, 44 + i * 20 + 12)[0] for i in range(count)]
            else:
                directory = BytesIO(content); directory.seek(48)
                lengths = []
                for _ in range(count):
                    entry = WOFF2DirectoryEntry(); entry.fromFile(directory)
                    lengths.append(max(entry.length, entry.origLength))
            metadata_size = struct.unpack_from(">I", content, 32 if signature == b"wOFF" else 36)[0]
            if sum(lengths) + metadata_size > MAX_FONT_DECODED:
                raise ValueError("Compressed table sizes exceed decoded limit")
        else:
            count = struct.unpack_from(">H", content, 4)[0]
            if count > 128 or len(content) < 12 + count * 16:
                raise ValueError("Invalid table directory")
            if sum(struct.unpack_from(">I", content, 12 + i * 16 + 12)[0] for i in range(count)) > MAX_FONT_DECODED:
                raise ValueError("Font tables exceed decoded limit")
        with TTFont(BytesIO(content), lazy=False, recalcTimestamp=False) as font:
            if len(font.keys()) > 128 or font["maxp"].numGlyphs > 20000:
                raise ValueError("Font complexity exceeds limit")
            if "OS/2" not in font or "name" not in font or not font.getBestCmap():
                raise ValueError("Missing text font tables")
            if font["OS/2"].fsType & (0x0002 | 0x0100 | 0x0200):
                raise AssetError("Ограничения шрифта не позволяют встроить его в экспорт; выберите другой файл")
            # Embedded SVG can contain external resources; use outline fonts.
            if "SVG " in font:
                raise AssetError("SVG-шрифты не поддерживаются; используйте обычный TTF/OTF")
            family = (font["name"].getDebugName(4) or font["name"].getDebugName(1) or "Custom font")[:200]
            font.ensureDecompiled()
            font.flavor = "woff2"
            output = BytesIO()
            font.save(output)
            normalized = output.getvalue()
            if len(normalized) > MAX_FONT_UPLOAD:
                raise ValueError("Normalized font exceeds limit")
            return normalized, family
    except AssetError:
        raise
    except Exception as error:
        raise AssetError("Не удалось прочитать шрифт: файл повреждён или слишком сложный") from error


def font_alias(asset_id: str) -> str:
    return f"lps-font-{UUID(str(asset_id)).hex}"


def referenced_fonts(deck):
    ids = {str(el.font_asset_id) for slide in deck.slides for el in slide.elements if el.font_asset_id}
    if deck.theme.font_asset_id:
        ids.add(str(deck.theme.font_asset_id))
    return ids


class FontStore:
    def __init__(self, store: Store):
        self.store = store

    def path(self, asset):
        return self.store.project_dir(asset.project_id) / "assets" / "fonts" / f"{UUID(asset.id)}.woff2"

    def create(self, session, project_id, name, normalized):
        count = session.scalar(select(func.count()).select_from(FontAsset).where(FontAsset.project_id == project_id))
        if count >= 32:
            raise AssetError("В проекте уже 32 шрифта — достигнут лимит хранения")
        content, family = normalized
        asset = FontAsset(id=str(uuid4()), project_id=project_id, name=name[:200], family=family,
                          byte_size=len(content), sha256=hashlib.sha256(content).hexdigest())
        atomic_write(self.path(asset), content)
        session.add(asset)
        session.flush()
        return font_data(asset)

    def get(self, project_id, asset_id):
        with self.store.session() as session:
            asset = session.get(FontAsset, str(UUID(str(asset_id))))
            if asset is None or asset.project_id != str(project_id):
                raise AssetError("Шрифт не найден в этом проекте")
            try:
                content = self.path(asset).read_bytes()
            except OSError as error:
                raise AssetError("Файл шрифта отсутствует; восстановите резервную копию") from error
            if hashlib.sha256(content).hexdigest() != asset.sha256:
                raise AssetError("Файл шрифта повреждён; восстановите резервную копию")
            return content

    def validate_references(self, session, deck):
        ids = referenced_fonts(deck)
        rows = list(session.scalars(select(FontAsset).where(FontAsset.project_id == str(deck.project_id), FontAsset.id.in_(ids)))) if ids else []
        if {row.id for row in rows} != ids:
            raise AssetError("Презентация ссылается на отсутствующий шрифт или шрифт другого проекта")
        if sum(row.byte_size for row in rows) > 20 * 1024 * 1024:
            raise AssetError("Шрифты презентации суммарно превышают 20 МиБ")

    def loader(self, project_id):
        return lambda asset_id: "data:font/woff2;base64," + base64.b64encode(self.get(project_id, asset_id)).decode("ascii")
