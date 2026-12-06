import io
import os
import warnings
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError


UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "./uploads")).expanduser().resolve()
MEDIA_URL_PREFIX = "/media"
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_UPLOAD_BYTES = 30 * 1024 * 1024
MAX_IMAGES_PER_UPLOAD = 10
MAX_IMAGE_PIXELS = 25_000_000
MAX_TOTAL_IMAGE_PIXELS = 50_000_000

_SUPPORTED_FORMATS = {
    "JPEG": "jpg",
    "PNG": "png",
    "WEBP": "webp",
}
SUPPORTED_IMAGE_EXTENSIONS = frozenset(_SUPPORTED_FORMATS.values())


class InvalidImageError(Exception):
    pass


def normalize_image(content: bytes) -> tuple[bytes, str, int]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(content)) as image:
                image_format = image.format
                if image_format is None or image_format not in _SUPPORTED_FORMATS:
                    raise InvalidImageError("Formato de imagem nao suportado")
                image_pixels = image.width * image.height
                if image_pixels > MAX_IMAGE_PIXELS:
                    raise InvalidImageError("A imagem excede a resolucao permitida")
                if getattr(image, "n_frames", 1) != 1:
                    raise InvalidImageError("Imagens animadas nao sao suportadas")

                image.load()
                normalized = ImageOps.exif_transpose(image)
                has_transparency = "A" in normalized.getbands() or "transparency" in normalized.info
                if image_format == "JPEG":
                    normalized = normalized.convert("RGB")
                else:
                    normalized = normalized.convert("RGBA" if has_transparency else "RGB")

                output = io.BytesIO()
                if image_format == "JPEG":
                    normalized.save(output, format="JPEG", quality=90, optimize=True)
                elif image_format == "PNG":
                    normalized.save(output, format="PNG", optimize=True)
                else:
                    normalized.save(output, format="WEBP", quality=90, method=4)
                extension = _SUPPORTED_FORMATS[image_format]
                return output.getvalue(), extension, image_pixels
    except InvalidImageError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        UnidentifiedImageError,
        ValueError,
    ) as error:
        raise InvalidImageError("Arquivo enviado nao e uma imagem valida") from error


def save_images(images: list[tuple[bytes, str]]) -> list[str]:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    image_urls: list[str] = []

    try:
        for content, extension in images:
            filename = f"{uuid4().hex}.{extension}"
            path = UPLOAD_DIR / filename
            with path.open("xb") as image_file:
                saved_paths.append(path)
                image_file.write(content)
            image_urls.append(f"{MEDIA_URL_PREFIX}/{filename}")
    except OSError:
        for path in saved_paths:
            path.unlink(missing_ok=True)
        raise

    return image_urls


def is_valid_uploaded_image_path(image_url: str) -> bool:
    prefix = f"{MEDIA_URL_PREFIX}/"
    if not image_url.startswith(prefix):
        return False

    filename = image_url[len(prefix):]
    if not filename or Path(filename).name != filename:
        return False
    if Path(filename).suffix.removeprefix(".").lower() not in SUPPORTED_IMAGE_EXTENSIONS:
        return False

    upload_dir = UPLOAD_DIR.resolve()
    image_path = (upload_dir / filename).resolve()
    try:
        image_path.relative_to(upload_dir)
    except ValueError:
        return False
    return image_path.is_file()
