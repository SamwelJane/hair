from fastapi import File, Form, HTTPException, UploadFile

from app.integrations.cloudinary_client import (
    InvalidImageError,
    InvalidVideoError,
    MAX_GUIDE_VIDEO_BYTES,
    upload_guide_video,
    upload_image,
)


async def upload_guide_asset(
    file: UploadFile = File(...),
    media_type: str = Form(...),
    duration_seconds: int | None = Form(default=None),
) -> dict:
    contents = await file.read(MAX_GUIDE_VIDEO_BYTES + 1)
    try:
        if media_type == "image":
            if len(contents) > 5 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Guide photos must be 5 MB or smaller.")
            url, public_id = upload_image(contents, folder="hiar-business/guides/images")
            return {"url": url, "public_id": public_id, "media_type": "image"}
        if media_type == "video":
            if duration_seconds is None:
                raise HTTPException(status_code=422, detail="Video duration is required.")
            url, public_id = upload_guide_video(contents, duration_seconds=duration_seconds)
            return {"url": url, "public_id": public_id, "media_type": "video", "duration_seconds": duration_seconds}
    except InvalidImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidVideoError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    raise HTTPException(status_code=422, detail="Media type must be image or video.")
