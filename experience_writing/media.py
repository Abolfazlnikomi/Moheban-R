import os
import re
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.db.models.fields.files import FieldFile
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.utils.deconstruct import deconstructible


IMAGE_TYPES = {'.jpg': ('image/jpeg', 'JPEG'), '.jpeg': ('image/jpeg', 'JPEG'),
               '.png': ('image/png', 'PNG'), '.webp': ('image/webp', 'WEBP')}
VIDEO_TYPES = {'.mp4': 'video/mp4', '.webm': 'video/webm'}


@deconstructible
class PrivateExperienceStorage(FileSystemStorage):
    @property
    def base_location(self):
        return settings.EXPERIENCE_MEDIA_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError('Experience media is served only by an authorized view.')


def private_upload_name(instance, filename):
    return f'{uuid4().hex}{Path(filename).suffix.lower()}'


def validate_photo_size(upload):
    if isinstance(upload, FieldFile) and upload._committed:
        return
    if upload.size > 10 * 1024 * 1024:
        raise ValidationError('حجم تصویر نباید بیشتر از ۱۰ مگابایت باشد.')


def validate_video(upload):
    if isinstance(upload, FieldFile) and upload._committed:
        return
    if upload.size > 100 * 1024 * 1024:
        raise ValidationError('حجم ویدیو نباید بیشتر از ۱۰۰ مگابایت باشد.')
    stream = upload.file if isinstance(upload, FieldFile) else upload
    position = stream.tell()
    try:
        stream.seek(0)
        header = stream.read(512)
    finally:
        stream.seek(position)
    extension = Path(upload.name).suffix.lower()
    is_mp4 = len(header) >= 16 and header[4:8] == b'ftyp'
    is_webm = header.startswith(b'\x1a\x45\xdf\xa3') and b'\x42\x82\x84webm' in header
    if not ((extension == '.mp4' and is_mp4) or (extension == '.webm' and is_webm)):
        raise ValidationError('یک فایل ویدیویی معتبر MP4 یا WebM انتخاب کنید.')


def byte_range(header, size):
    match = re.fullmatch(r'bytes=([0-9]{0,19})-([0-9]{0,19})', header)
    if not match or not any(match.groups()):
        return None
    first, last = match.groups()
    if not first:
        return max(0, size - int(last)), size - 1
    return int(first), min(int(last), size - 1) if last else size - 1


class BoundedReader:
    def __init__(self, stream, start, length):
        self.stream = stream
        self.remaining = length
        stream.seek(start)

    def __iter__(self):
        while self.remaining:
            chunk = self.stream.read(min(64 * 1024, self.remaining))
            if not chunk:
                break
            self.remaining -= len(chunk)
            yield chunk

    def close(self):
        self.stream.close()


def experience_file_response(request, file, kind):
    extension = Path(file.name).suffix
    content_type = (IMAGE_TYPES.get(extension, (None,))[0] if kind == 'photo'
                    else VIDEO_TYPES.get(extension))
    if content_type is None:
        raise Http404
    try:
        stream = file.storage.open(file.name, 'rb')
    except FileNotFoundError as error:
        raise Http404 from error

    window = None
    if kind == 'video' and request.method == 'GET' and not request.headers.get('If-Range'):
        window = byte_range(request.headers.get('Range', ''), stream.size)
    if window is None:
        response = FileResponse(stream, content_type=content_type)
    else:
        first, last = window
        size = stream.size
        if first > last:
            stream.close()
            response = HttpResponse(status=416, headers={'Content-Range': f'bytes */{size}'})
        else:
            length = last - first + 1
            response = StreamingHttpResponse(BoundedReader(stream, first, length), status=206,
                                             content_type=content_type, headers={
                                                 'Content-Length': str(length),
                                                 'Content-Range': f'bytes {first}-{last}/{size}',
                                             })
    if kind == 'video':
        response['Accept-Ranges'] = 'bytes'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Content-Security-Policy'] = "default-src 'none'; sandbox"
    return response
