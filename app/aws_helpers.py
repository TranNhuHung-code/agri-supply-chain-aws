import hashlib
import json
import os
from typing import Optional

import boto3


def get_aws_region() -> str:
    return os.getenv("AWS_REGION", "us-east-1")


def get_s3_bucket() -> str:
    return os.getenv("S3_BUCKET", "")


def get_sqs_queue_url() -> str:
    return os.getenv("SQS_QUEUE_URL", "")


def get_boto_client(service_name: str):
    return boto3.client(service_name, region_name=get_aws_region())


def generate_s3_presigned_url(s3_key: str, expires_in: int = 3600) -> Optional[str]:
    """Generate a temporary Presigned URL to read private objects from S3 safely."""
    bucket = get_s3_bucket()
    if not bucket or not s3_key:
        return None
    s3 = get_boto_client("s3")
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": s3_key},
        ExpiresIn=expires_in,
    )


def compute_event_hash(payload: dict, prev_hash: str) -> str:
    """Compute canonical SHA-256 hash chained with the previous event hash."""
    canonical = json.dumps({"prev_hash": prev_hash, "payload": payload}, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
