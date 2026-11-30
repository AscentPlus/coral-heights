"""Lightweight pure-Python video orientation detector for MP4 and WebM uploads."""

import struct


def _iter_mp4_boxes(stream, end_pos):
    """Yield (box_type, payload_start, box_end) for MP4 boxes within [pos, end_pos)."""
    while stream.tell() + 8 <= end_pos:
        pos = stream.tell()
        header = stream.read(8)
        if len(header) < 8:
            break
        size, box_type = struct.unpack('>I4s', header)
        if size == 1:
            ext = stream.read(8)
            if len(ext) < 8:
                break
            size = struct.unpack('>Q', ext)[0]
            payload_start = pos + 16
        elif size == 0:
            size = end_pos - pos
            payload_start = pos + 8
        else:
            payload_start = pos + 8

        if size < 8 or pos + size > end_pos:
            break
        yield box_type, payload_start, pos + size
        stream.seek(pos + size)


def _detect_mp4_orientation(stream, file_size):
    """Parse MP4 moov -> trak -> tkhd to determine 'portrait' or 'landscape'."""
    container_boxes = {b'moov', b'trak'}

    def walk(start, end):
        stream.seek(start)
        for box_type, payload_start, box_end in _iter_mp4_boxes(stream, end):
            if box_type == b'tkhd':
                stream.seek(payload_start)
                version_bytes = stream.read(1)
                if not version_bytes:
                    continue
                version = version_bytes[0]
                stream.read(3)  # flags
                # Skip timestamps/track_id/reserved to reach matrix (36 bytes) + width (4) + height (4)
                if version == 1:
                    skip = 8 + 8 + 4 + 4 + 8 + 8 + 2 + 2 + 2 + 2
                else:
                    skip = 4 + 4 + 4 + 4 + 4 + 8 + 2 + 2 + 2 + 2
                stream.seek(payload_start + 4 + skip)
                matrix_and_dims = stream.read(36 + 8)
                if len(matrix_and_dims) < 44:
                    continue
                a, b, _u, c, d, _v = struct.unpack('>6i', matrix_and_dims[:24])
                width_fixed, height_fixed = struct.unpack('>II', matrix_and_dims[36:44])
                width = width_fixed >> 16
                height = height_fixed >> 16
                if width == 0 or height == 0:
                    continue
                # Account for 90 / 270 degree rotation in tkhd matrix (a=0, d=0, b!=0, c!=0)
                if a == 0 and d == 0 and (b != 0 or c != 0):
                    width, height = height, width
                return 'portrait' if height > width else 'landscape'
            elif box_type in container_boxes:
                result = walk(payload_start, box_end)
                if result:
                    return result
        return None

    return walk(0, file_size)


def detect_video_orientation(file_obj):
    """Return 'portrait' or 'landscape' from video metadata, or None if undetectable."""
    if not file_obj:
        return None

    name = getattr(file_obj, 'name', '') or ''
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if ext not in ('mp4', 'm4v', 'mov'):
        return None

    try:
        pos = file_obj.tell()
    except Exception:
        pos = None

    try:
        file_obj.seek(0, 2)
        file_size = file_obj.tell()
        file_obj.seek(0)
        return _detect_mp4_orientation(file_obj, file_size)
    except Exception:
        return None
    finally:
        if pos is not None:
            try:
                file_obj.seek(pos)
            except Exception:
                pass

