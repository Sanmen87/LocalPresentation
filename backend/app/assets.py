"""Local, immutable raster assets. No caller path or external URL is accepted."""
from __future__ import annotations

import base64
import hashlib
import warnings
from io import BytesIO
from uuid import UUID, uuid4

from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import func, select

from app.core import atomic_write
from app.db import ImageAsset, Store, asset_data
from app.schemas import Presentation

MAX_UPLOAD = 10 * 1024 * 1024
MAX_NORMALIZED = 5 * 1024 * 1024
MAX_DECK_ASSETS = 20 * 1024 * 1024
MAX_PIXELS = 16_000_000
FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}


class AssetError(ValueError):
    pass


def normalize_image(content: bytes, media_type: str, *, lossless_png=False) -> tuple[bytes, str, int, int]:
    if not content or len(content) > MAX_UPLOAD:
        raise AssetError("Изображение должно быть не больше 10 МиБ")
    if media_type not in FORMATS:
        raise AssetError("Поддерживаются только PNG, JPEG и WebP")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as image:
                if image.format != FORMATS[media_type]:
                    raise AssetError("Содержимое изображения не соответствует его MIME-типу")
                if image.width * image.height > MAX_PIXELS or max(image.size) > 8192:
                    raise AssetError("Изображение слишком большое: максимум 16 Мп и 8192 пикселя по стороне")
                if getattr(image, "n_frames", 1) != 1:
                    raise AssetError("Используйте статичное изображение без анимации")
                image.load()
                original_alpha='A' in image.getbands() or 'transparency' in image.info
                if original_alpha and image.getexif().get(274,1)!=1:raise AssetError('Rotate the transparent source pixels explicitly before import; alpha bytes cannot be silently reordered by EXIF normalization')
                oriented = ImageOps.exif_transpose(image)
                alpha = "A" in oriented.getbands() or "transparency" in oriented.info
                resized = oriented.convert("RGBA" if alpha else "RGB")
                # Transparent PNG is lossless in both dimensions and alpha bytes.
                # Oversized outputs fail the existing byte budget rather than
                # silently resampling a user-owned mask.
                if not alpha:resized.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
                # Construct fresh pixels so EXIF, comments, profiles and metadata
                # never get copied to the persisted asset.
                clean = Image.frombytes(resized.mode, resized.size, resized.tobytes())
                output = BytesIO()
                png=alpha or lossless_png
                clean.save(output, format="PNG" if png else "JPEG", **({"optimize": True} if png else {"quality": 90, "optimize": True}))
                data = output.getvalue()
                if len(data) > MAX_NORMALIZED:
                    raise AssetError("После обработки изображение превышает 5 МиБ; уменьшите его размер")
                return data, "image/png" if png else "image/jpeg", clean.width, clean.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombWarning, Image.DecompressionBombError, SyntaxError) as error:
        raise AssetError("Не удалось прочитать изображение; проверьте формат и размер") from error


class AssetStore:
    def __init__(self, store: Store):
        self.store = store

    def path(self, asset: ImageAsset):
        extension = {"image/png": "png", "image/jpeg": "jpg"}[asset.media_type]
        return self.store.project_dir(asset.project_id) / "assets" / "images" / f"{UUID(asset.id)}.{extension}"

    def create(self, session, project_id: str, name: str, normalized: tuple[bytes, str, int, int]) -> dict:
        count = session.scalar(select(func.count()).select_from(ImageAsset).where(ImageAsset.project_id == project_id))
        if count >= 128:
            raise AssetError("В проекте уже 128 изображений — достигнут лимит хранения")
        data, media_type, width, height = normalized
        asset = ImageAsset(id=str(uuid4()), project_id=project_id, name=name[:200], media_type=media_type,
                           width=width, height=height, byte_size=len(data), sha256=hashlib.sha256(data).hexdigest())
        # Write bytes before committing metadata. A crash can leave an unused
        # file, but cannot leave a committed row pointing at a half-written file.
        atomic_write(self.path(asset), data)
        session.add(asset)
        session.flush()
        result=asset_data(asset)
        result['sha256']=asset.sha256
        if media_type=='image/png':
            from app.alpha_geometry import analyze
            result['alpha']=analyze(data)
        return result

    def get(self, project_id: str, asset_id: str) -> tuple[bytes, ImageAsset]:
        with self.store.session() as session:
            asset = session.get(ImageAsset, str(UUID(asset_id)))
            if asset is None or asset.project_id != str(project_id):
                raise AssetError("Изображение не найдено в этом проекте")
            try:
                content = self.path(asset).read_bytes()
            except OSError as error:
                raise AssetError("Файл изображения отсутствует; восстановите его из резервной копии проекта") from error
            if hashlib.sha256(content).hexdigest() != asset.sha256:
                raise AssetError("Файл изображения повреждён; восстановите резервную копию")
            return content, asset

    def validate_references(self, session, deck: Presentation):
        ids = {str(element.asset_id) for slide in deck.slides for element in slide.elements if element.kind == "image" and element.asset_id}
        if not ids:
            return
        assets = list(session.scalars(select(ImageAsset).where(ImageAsset.project_id == str(deck.project_id), ImageAsset.id.in_(ids))))
        if {asset.id for asset in assets} != ids:
            raise AssetError("Слайд ссылается на отсутствующее изображение или изображение другого проекта")
        if sum(asset.byte_size for asset in assets) > MAX_DECK_ASSETS:
            raise AssetError("Изображения презентации суммарно превышают 20 МиБ")

    def loader(self, project_id: str):
        cache: dict[str, str] = {}
        def load(asset_id: str) -> str:
            key = str(asset_id)
            if key not in cache:
                content, asset = self.get(str(project_id), key)
                cache[key] = f"data:{asset.media_type};base64,{base64.b64encode(content).decode('ascii')}"
            return cache[key]
        return load
