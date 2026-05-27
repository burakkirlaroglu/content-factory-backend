# apps/media/storage/s3.py

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import boto3
from botocore.exceptions import ClientError
from django.conf import settings

from apps.media.storage.base import BaseGeneratedMediaStorage, ObjectNotFoundError


class S3GeneratedMediaStorage(BaseGeneratedMediaStorage):
    def __init__(self):
        self.bucket_name = settings.S3_BUCKET_NAME
        self.public_endpoint_url = (settings.S3_PUBLIC_ENDPOINT_URL or "").rstrip("/")

        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL or None,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY or None,
            region_name=settings.S3_REGION_NAME,
            use_ssl=settings.S3_USE_SSL,
        )

    def upload_file(
        self,
        *,
        local_path: str | Path,
        key: str,
        content_type: str | None = None,
    ) -> str:
        path = Path(local_path)

        if not path.exists() or not path.is_file():
            raise ObjectNotFoundError(f"Local source file does not exist: {path}")

        extra_args = {}

        if content_type:
            extra_args["ContentType"] = content_type

        self.client.upload_file(
            Filename=str(path),
            Bucket=self.bucket_name,
            Key=key,
            ExtraArgs=extra_args or None,
        )

        return key

    def exists(self, *, key: str) -> bool:
        try:
            self.client.head_object(
                Bucket=self.bucket_name,
                Key=key,
            )
            return True
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")

            if error_code in {"404", "NoSuchKey", "NotFound"}:
                return False

            raise

    def get_url(self, *, key: str) -> str:
        if self.public_endpoint_url:
            return (
                f"{self.public_endpoint_url}/"
                f"{self.bucket_name}/"
                f"{quote(key.lstrip('/'))}"
            )

        return f"s3://{self.bucket_name}/{key}"

    def generate_presigned_url(
        self,
        *,
        key: str,
        expires_seconds: int | None = None,
    ) -> str:
        expires = expires_seconds or settings.S3_PRESIGNED_URL_EXPIRES_SECONDS

        return self.client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": self.bucket_name,
                "Key": key,
            },
            ExpiresIn=expires,
        )

    def download_file(
        self,
        *,
        key: str,
        destination_path: str | Path,
    ) -> Path:
        destination = Path(destination_path)
        destination.parent.mkdir(parents=True, exist_ok=True)

        try:
            self.client.download_file(
                Bucket=self.bucket_name,
                Key=key,
                Filename=str(destination),
            )
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")

            if error_code in {"404", "NoSuchKey", "NotFound"}:
                raise ObjectNotFoundError(f"S3 object does not exist: {key}") from exc

            raise

        return destination