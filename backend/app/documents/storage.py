from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from app.config.settings import get_settings

LOCAL_UPLOAD_DIR = Path("./data/uploads")


def _s3_client():
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
    )


def store_bytes(storage_key: str, data: bytes, content_type: str) -> None:
    """Store document bytes in S3/MinIO, falling back to local disk in dev/test."""
    settings = get_settings()
    if settings.APP_ENV != "test":
        try:
            client = _s3_client()
            try:
                client.head_bucket(Bucket=settings.S3_BUCKET_NAME)
            except ClientError:
                client.create_bucket(Bucket=settings.S3_BUCKET_NAME)
            client.put_object(
                Bucket=settings.S3_BUCKET_NAME,
                Key=storage_key,
                Body=data,
                ContentType=content_type,
            )
            return
        except (BotoCoreError, ClientError, Exception):
            pass

    target = LOCAL_UPLOAD_DIR / storage_key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def load_bytes(storage_key: str) -> bytes | None:
    """Load document bytes from local disk or S3/MinIO."""
    local_target = LOCAL_UPLOAD_DIR / storage_key
    if local_target.exists():
        return local_target.read_bytes()

    settings = get_settings()
    try:
        client = _s3_client()
        resp = client.get_object(Bucket=settings.S3_BUCKET_NAME, Key=storage_key)
        return resp["Body"].read()
    except Exception:
        return None


def delete_stored_bytes(storage_key: str) -> None:
    local_target = LOCAL_UPLOAD_DIR / storage_key
    if local_target.exists():
        local_target.unlink()
    settings = get_settings()
    try:
        client = _s3_client()
        client.delete_object(Bucket=settings.S3_BUCKET_NAME, Key=storage_key)
    except Exception:
        pass
