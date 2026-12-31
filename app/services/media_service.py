import os
import cloudinary
import cloudinary.uploader


def is_cloudinary_configured() -> bool:
    return all([
        os.getenv("CLOUDINARY_CLOUD_NAME"),
        os.getenv("CLOUDINARY_API_KEY"),
        os.getenv("CLOUDINARY_API_SECRET"),
    ])


def upload_media(file_storage, folder: str = "royalvivah/venues", resource_type: str = "image") -> dict:
    """Upload an image or video to Cloudinary if configured."""
    if not is_cloudinary_configured():
        return {
            "url": None,
            "public_id": None,
            "warning": "Cloudinary API keys are not configured in .env yet.",
        }

    cloudinary.config(
        cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
        api_key=os.getenv("CLOUDINARY_API_KEY"),
        api_secret=os.getenv("CLOUDINARY_API_SECRET"),
        secure=True,
    )
    result = cloudinary.uploader.upload(
        file_storage,
        folder=folder,
        resource_type=resource_type,
    )
    return {
        "url": result.get("secure_url"),
        "public_id": result.get("public_id"),
    }