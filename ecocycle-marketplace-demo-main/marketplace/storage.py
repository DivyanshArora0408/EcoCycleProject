from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateDocumentStorage(FileSystemStorage):
    """Store recycler verification documents outside the public MEDIA_URL tree."""

    def __init__(self, location=None, base_url=None, *args, **kwargs):
        location = location or settings.PRIVATE_UPLOAD_ROOT
        super().__init__(location=str(location), base_url=base_url, *args, **kwargs)

    def url(self, name):
        raise ValueError("Private verification documents have no public URL.")
