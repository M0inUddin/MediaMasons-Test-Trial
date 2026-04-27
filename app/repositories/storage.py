import logging
import mimetypes
from pathlib import Path

from supabase import Client

from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class StorageRepository:
    def __init__(self, client: Client, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    def upload_file(self, *, local_path: Path, storage_path: str) -> str:
        content_type = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"
        try:
            logger.info(
                "Uploading file to Supabase Storage bucket=%s storage_path=%s local_path=%s",
                self.bucket,
                storage_path,
                local_path,
            )
            self.client.storage.from_(self.bucket).upload(
                storage_path,
                local_path,
                {
                    "content-type": content_type,
                    "x-upsert": "true",
                },
            )
            return storage_path
        except Exception as exc:
            logger.exception(
                "Failed to upload file to Supabase Storage bucket=%s storage_path=%s",
                self.bucket,
                storage_path,
            )
            raise ExternalServiceError(
                "Could not upload generated file to Supabase Storage.",
                details={"bucket": self.bucket, "storage_path": storage_path},
            ) from exc
