import io
import logging
import os

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


def optimize_uploaded_image(field_file, max_dimension=1600, quality=82, force=False):
    """Resize and convert an uploaded ImageField file to optimized WebP.

    By default only runs when ``field_file`` has uncommitted changes (a new
    upload) so unrelated model saves do not re-fetch remote storage files.
    Returns True if the field was updated, False otherwise.
    """
    if not field_file:
        return False

    if not force and getattr(field_file, '_committed', True):
        return False

    try:
        field_file.seek(0)
        with Image.open(field_file) as raw_img:
            img = ImageOps.exif_transpose(raw_img)

            if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
                img = img.convert('RGBA')
            elif img.mode != 'RGB':
                img = img.convert('RGB')

            if max(img.size) > max_dimension:
                img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            img.save(buf, format='WEBP', quality=quality, method=6)

        base_name = os.path.basename(field_file.name or 'image')
        stem, _ = os.path.splitext(base_name)
        new_name = f"{stem}.webp"

        new_file = ContentFile(buf.getvalue(), name=new_name)
        field_file.file = new_file
        field_file.name = new_name
        field_file._committed = False
        return True
    except Exception as exc:
        logger.warning("Image optimization skipped for %s: %s", getattr(field_file, 'name', ''), exc)
        return False
