import logging
import subprocess
import tempfile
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
MAX_SUPPLIER_PRODUCT_IMAGES = 4
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PRODUCT_VIDEO_BYTES = 100 * 1024 * 1024  # 100 MB
MAX_PRODUCT_VIDEO_SECONDS = 6
MAX_GUIDE_VIDEO_BYTES = 100 * 1024 * 1024  # 100 MB
MAX_GUIDE_VIDEO_SECONDS = 90
LOCAL_UPLOADS_DIR = Path(__file__).resolve().parents[2] / "uploads"

_configured = False


class InvalidImageError(ValueError):
    """Raised when an uploaded image fails size or magic-byte validation."""


class InvalidVideoError(ValueError):
    """Raised when an uploaded video fails type, size, or processing validation."""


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
    raise InvalidImageError(
        "Unsupported image format. Please upload a JPEG, PNG, WebP, or GIF image."
    )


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


def _trim_product_video(file_bytes: bytes) -> bytes:
    """Trim an MP4/WebM clip to its first six seconds and normalize it to MP4."""
    is_mp4 = len(file_bytes) > 12 and file_bytes[4:8] == b"ftyp"
    is_webm = file_bytes.startswith(b"\x1a\x45\xdf\xa3")
    if not (is_mp4 or is_webm):
        raise InvalidVideoError("Upload an MP4 or WebM video.")
    if not file_bytes or len(file_bytes) > MAX_PRODUCT_VIDEO_BYTES:
        raise InvalidVideoError("Product videos must be between 1 byte and 100 MB.")

    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError(
            "Video processing is unavailable. Install the backend dependencies and retry."
        ) from exc

    with tempfile.TemporaryDirectory(prefix="hiar-product-video-") as temp_dir:
        input_path = Path(temp_dir) / ("source.mp4" if is_mp4 else "source.webm")
        output_path = Path(temp_dir) / "product-video.mp4"
        input_path.write_bytes(file_bytes)
        try:
            subprocess.run(
                [
                    ffmpeg_exe,
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(input_path),
                    "-t",
                    str(MAX_PRODUCT_VIDEO_SECONDS),
                    "-map",
                    "0:v:0",
                    "-map",
                    "0:a:0?",
                    "-sn",
                    "-dn",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "23",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-movflags",
                    "+faststart",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise InvalidVideoError(
                "The video could not be processed. Please upload a valid MP4 or WebM clip."
            ) from exc
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise InvalidVideoError(
                "The video could not be processed. Please upload a valid MP4 or WebM clip."
            )
        return output_path.read_bytes()


def upload_product_video(
    file_bytes: bytes, folder: str = "hiar-business/products/videos"
) -> tuple[str, str]:
    """Trim a product clip before storing it; returns (url, public_id)."""
    trimmed_video = _trim_product_video(file_bytes)
    if not settings.cloudinary_cloud_name:
        if settings.app_env == "production":
            raise RuntimeError("Cloudinary is not configured (CLOUDINARY_CLOUD_NAME unset).")
        safe_folder = folder.strip("/").replace("..", "")
        target_dir = LOCAL_UPLOADS_DIR / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.mp4"
        (target_dir / filename).write_bytes(trimmed_video)
        public_id = f"local:{safe_folder}/{filename}"
        return f"/uploads/{safe_folder}/{filename}", public_id

    _ensure_configured()
    result = cloudinary.uploader.upload(
        trimmed_video,
        folder=folder,
        resource_type="video",
        format="mp4",
    )
    return result["secure_url"], result["public_id"]


def upload_guide_video(
    file_bytes: bytes,
    *,
    duration_seconds: int,
    folder: str = "hiar-business/guides",
) -> tuple[str, str]:
    if not file_bytes or len(file_bytes) > MAX_GUIDE_VIDEO_BYTES:
        raise InvalidVideoError("Guide videos must be between 1 byte and 100 MB.")
    is_mp4 = len(file_bytes) > 12 and file_bytes[4:8] == b"ftyp"
    is_webm = file_bytes.startswith(b"\x1a\x45\xdf\xa3")
    if not (is_mp4 or is_webm):
        raise InvalidVideoError("Upload an MP4 or WebM video.")
    if duration_seconds < 1 or duration_seconds > MAX_GUIDE_VIDEO_SECONDS:
        raise InvalidVideoError("Guide demonstrations must be 90 seconds or shorter.")

    if not settings.cloudinary_cloud_name:
        if settings.app_env == "production":
            raise RuntimeError("Cloudinary is not configured (CLOUDINARY_CLOUD_NAME unset).")
        extension = "mp4" if is_mp4 else "webm"
        safe_folder = folder.strip("/").replace("..", "")
        target_dir = LOCAL_UPLOADS_DIR / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}.{extension}"
        (target_dir / filename).write_bytes(file_bytes)
        public_id = f"local:{safe_folder}/{filename}"
        return f"/uploads/{safe_folder}/{filename}", public_id

    _ensure_configured()
    result = cloudinary.uploader.upload(file_bytes, folder=folder, resource_type="video")
    actual_duration = result.get("duration")
    if actual_duration is not None and actual_duration > MAX_GUIDE_VIDEO_SECONDS:
        cloudinary.uploader.destroy(result["public_id"], resource_type="video")
        raise InvalidVideoError("Guide demonstrations must be 90 seconds or shorter.")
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


def delete_video(public_id: str) -> None:
    """Clean up an uploaded product video after its database reference is removed."""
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
        cloudinary.uploader.destroy(public_id, resource_type="video")
    except Exception:  # noqa: BLE001 - a dangling video must not block product edits
        logger.warning("Failed to delete Cloudinary video %s - continuing", public_id)
