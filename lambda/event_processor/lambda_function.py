import hashlib
import json
import os
import boto3

SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
S3_BUCKET = os.getenv("S3_BUCKET", "")
sns_client = boto3.client("sns")
s3_client = boto3.client("s3")


def verify_event_hash(body: dict) -> bool:
    expected = body.get("event_hash")
    prev_hash = body.get("prev_hash", "")
    if not expected:
        return False

    payload = {
        "lot_id": body.get("lot_id"),
        "stage": body.get("stage"),
        "location": body.get("location"),
        "actor": body.get("actor"),
        "notes": body.get("notes", ""),
        "timestamp": body.get("timestamp"),
    }
    canonical = json.dumps({"prev_hash": prev_hash, "payload": payload}, sort_keys=True)
    recomputed = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return recomputed == expected


def lambda_handler(event, context):
    processed = 0
    for record in event.get("Records", []):
        body = json.loads(record["body"])
        lot_id = body.get("lot_id", "UNKNOWN")
        stage = body.get("stage", "UNKNOWN")
        hash_valid = verify_event_hash(body)

        print(json.dumps({
            "message": "Processed supply chain event",
            "lot_id": lot_id,
            "stage": stage,
            "hash_valid": hash_valid,
            "event_hash": body.get("event_hash"),
        }))

        if S3_BUCKET:
            audit_key = f"audit-logs/{lot_id}/{record['messageId']}.json"
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=audit_key,
                Body=json.dumps({**body, "hash_valid": hash_valid}, indent=2),
                ContentType="application/json",
            )

        if SNS_TOPIC_ARN:
            status_label = "VALID" if hash_valid else "HASH_MISMATCH_ALERT"
            sns_client.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=f"[AgriTrace] Lot {lot_id} -> {stage} ({status_label})",
                Message=(
                    f"Lot ID: {lot_id}\n"
                    f"Stage: {stage}\n"
                    f"Location: {body.get('location')}\n"
                    f"Actor: {body.get('actor')}\n"
                    f"Hash Status: {status_label}\n"
                    f"Event Hash: {body.get('event_hash')}\n"
                ),
            )
        processed += 1

    return {"statusCode": 200, "processed": processed}
