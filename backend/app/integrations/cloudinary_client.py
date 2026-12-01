import logging
import uuid
from pathlib import Path

import cloudinary
import cloudinary.uploader

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Shared by every product-image upload path (admin and supplier) so the cap
# can never drift between the two surfaces.
MAX_PRODUCT_IMAGES = 8
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
LOCAL_UPLOADS_DIR = Path(__file__).resolve().parents[2] / "uploads"

_configured = False


class InvalidImageError(ValueError):
    """Raised when an uploaded image fails size or magic-byte validation."""


def detect_image_extension(file_bytes: bytes) -> str:
    """Validates image size and magic bytes (JPEG, PNG, WebP, GIF only)."""
    if not file_bytes:
        raise InvalidImageError("Empty image file.")
    if len(file_bytes) > MAX_IMAGE_BYTES:
        raise InvalidImageError("Image exceeds maximum size of 5 MB.")
    if file_bytes.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if file_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(file_bytes) >= 12 and file_bytes[:4] == b"RIFF" and file_bytes[8:12] == b"WEBP":
        return "webp"
    if file_bytes.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    raise InvalidImageError("Unsupported image format. Please upload a JPEG, PNG, WebP, or GIF image.")


def _ensure_configured() -> None:
    global _configured
    if _configured:
        return
    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
    )
    _configured = True


def upload_image(file_bytes: bytes, folder: str = "hiar-business/products") -> tuple[str, str]:
    """Returns (url, public_id). Validates file bytes, uploads to Cloudinary
    when configured, or stores locally under backend/uploads in development."""
    ext = detect_image_extension(file_bytes)

    if not settings.cloudinary_cloud_name:
        if settings.app_env == "production":
            raise RuntimeError("Cloudinary is not configured (CLOUDINARY_CLOUD_NAME unset).")
        safe_folder = folder.strip("/").replace("..", "")
        target_dir = LOCAL_UPLOADS_DIR / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.{ext}"
        (target_dir / filename).write_bytes(file_bytes)
        public_id = f"local:{safe_folder}/{filename}"
        return f"/uploads/{safe_folder}/{filename}", public_id

    _ensure_configured()
    result = cloudinary.uploader.upload(file_bytes, folder=folder)
    return result["secure_url"], result["public_id"]


def delete_image(public_id: str) -> None:
    """New vs. the old app: deleting a ProductImage row there never cleaned
    up the actual Cloudinary asset (orphaned blobs). Failures here are
    logged, not raised - a stuck-but-orphaned Cloudinary asset is a cleanup
    nuisance, not a reason to fail the delete-image request the admin made."""
    if public_id.startswith("local:"):
        rel = public_id.removeprefix("local:")
        candidate = (LOCAL_UPLOADS_DIR / rel).resolve()
        if candidate.is_relative_to(LOCAL_UPLOADS_DIR.resolve()) and candidate.exists():
            candidate.unlink()
        return
    if not settings.cloudinary_cloud_name:
        return
    _ensure_configured()
    try:
        cloudinary.uploader.destroy(public_id)
    except Exception:  # noqa: BLE001 - see docstring; failure here must not block the DB delete
        logger.warning("Failed to delete Cloudinary asset %s - continuing", public_id)
