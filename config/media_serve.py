"""Development media view with HTTP Range (206 Partial Content) support for video seeking."""

import mimetypes
import os
import re

from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.utils._os import safe_join
from django.views.static import serve as django_static_serve

RANGE_RE = re.compile(r'^bytes=(\d*)-(\d*)$')


def _file_chunk_iterator(file_path, offset, length, chunk_size=65536):
    remaining = length
    with open(file_path, 'rb') as f:
        f.seek(offset)
        while remaining > 0:
            chunk = f.read(min(chunk_size, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def serve_media_with_range(request, path, document_root=None):
    """Serve local media files in DEBUG mode with HTTP Range support so HTML5 video seeking works."""
    if document_root is None:
        raise Http404("Document root not configured.")

    full_path = safe_join(document_root, path)
    if not os.path.isfile(full_path):
        raise Http404("Media file not found.")

    range_header = request.META.get('HTTP_RANGE', '').strip()
    match = RANGE_RE.match(range_header) if range_header else None
    if not match:
        response = django_static_serve(request, path, document_root=document_root)
        response['Accept-Ranges'] = 'bytes'
        return response

    file_size = os.path.getsize(full_path)
    start_str, end_str = match.groups()

    if start_str == '' and end_str == '':
        return HttpResponse(status=416, headers={'Content-Range': f'bytes */{file_size}'})

    if start_str == '':
        # Suffix byte range: bytes=-N
        suffix_length = int(end_str)
        if suffix_length <= 0:
            return HttpResponse(status=416, headers={'Content-Range': f'bytes */{file_size}'})
        start = max(file_size - suffix_length, 0)
        end = file_size - 1
    else:
        start = int(start_str)
        end = int(end_str) if end_str else file_size - 1

    if start >= file_size or end < start:
        return HttpResponse(status=416, headers={'Content-Range': f'bytes */{file_size}'})

    end = min(end, file_size - 1)
    length = end - start + 1
    content_type, _ = mimetypes.guess_type(full_path)

    response = StreamingHttpResponse(
        _file_chunk_iterator(full_path, start, length),
        status=206,
        content_type=content_type or 'application/octet-stream',
    )
    response['Content-Length'] = str(length)
    response['Content-Range'] = f'bytes {start}-{end}/{file_size}'
    response['Accept-Ranges'] = 'bytes'
    return response

