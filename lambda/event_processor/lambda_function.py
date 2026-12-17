    from datetime import datetime, timezone
    import hashlib
    import json
    import os
    import boto3

    SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
    S3_BUCKET = os.getenv("S3_BUCKET", "")
    sns_client = boto3.client("sns")
    s3_client = boto3.client("s3")


    def verify_event_hash(body: dict) -> bool:
        """Recompute SHA-256 hash of a supply-chain lot event to detect tampering."""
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


    def process_order_event(body: dict, message_id: str) -> None:
        """Process a marketplace ORDER_CREATED SQS message: log, store S3 receipt, notify SNS."""
        order_id = body.get("order_id", "UNKNOWN")
        product_name = body.get("product_name", "Nong san")
        buyer_name = body.get("buyer_name", "Khach hang")
        buyer_email = body.get("buyer_email", "")
        quantity_kg = body.get("quantity_kg", 0)
        total_price = body.get("total_price", 0)
        lot_id = body.get("lot_id", "")
        processed_at = datetime.now(timezone.utc).isoformat()

        print(json.dumps({
            "message": "Processed marketplace order",
            "event_type": "ORDER_CREATED",
            "order_id": order_id,
            "product_name": product_name,
            "buyer_name": buyer_name,
            "quantity_kg": quantity_kg,
            "total_price": total_price,
            "lot_id": lot_id,
        }, ensure_ascii=False))

        receipt_key = f"orders/{order_id}/{message_id}.json"
        if S3_BUCKET:
            receipt = {
                **body,
                "message_id": message_id,
                "order_status": "PROCESSED",
                "processed_at": processed_at,
            }
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=receipt_key,
                Body=json.dumps(receipt, indent=2, ensure_ascii=False),
                ContentType="application/json",
            )

        if SNS_TOPIC_ARN:
            subject = f"[AgriMarketplace] New Order #{order_id}"[:100]
            sns_client.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=subject,
                Message=(
                    f"Don hang moi da duoc xu ly qua SQS -> Lambda\n"
                    f"Order ID: {order_id}\n"
                    f"Product: {product_name}\n"
                    f"Lot ID: {lot_id or 'N/A'}\n"
                    f"Buyer: {buyer_name} ({buyer_email or 'N/A'})\n"
                    f"Quantity (kg): {quantity_kg}\n"
                    f"Total Price: {total_price}\n"
                    f"S3 Receipt: s3://{S3_BUCKET}/{receipt_key}\n"
                    f"Processed At: {processed_at}\n"
                ),
            )


    def process_lot_event(body: dict, message_id: str) -> None:
        """Process a supply-chain traceability event: verify SHA-256 hash, audit to S3, notify SNS."""
        lot_id = body.get("lot_id", "UNKNOWN")
        stage = body.get("stage", "UNKNOWN")
        hash_valid = verify_event_hash(body)

        print(json.dumps({
            "message": "Processed supply chain event",
            "event_type": body.get("event_type", "LOT_EVENT"),
            "lot_id": lot_id,
            "stage": stage,
            "hash_valid": hash_valid,
            "event_hash": body.get("event_hash"),
        }, ensure_ascii=False))

        if S3_BUCKET:
            audit_key = f"audit-logs/{lot_id}/{message_id}.json"
            s3_client.put_object(
                Bucket=S3_BUCKET,
                Key=audit_key,
                Body=json.dumps({**body, "hash_valid": hash_valid}, indent=2, ensure_ascii=False),
                ContentType="application/json",
            )

        if SNS_TOPIC_ARN:
            status_label = "VALID" if hash_valid else "HASH_MISMATCH_ALERT"
            subject = f"[AgriTrace] Lot {lot_id} -> {stage} ({status_label})"[:100]
            sns_client.publish(
                TopicArn=SNS_TOPIC_ARN,
                Subject=subject,
                Message=(
                    f"Lot ID: {lot_id}\n"
                    f"Stage: {stage}\n"
                    f"Location: {body.get('location')}\n"
                    f"Actor: {body.get('actor')}\n"
                    f"Hash Status: {status_label}\n"
                    f"Event Hash: {body.get('event_hash')}\n"
                ),
            )


    def lambda_handler(event, context):
        processed = 0
        for record in event.get("Records", []):
            body = json.loads(record["body"])
            message_id = record.get("messageId", "manual-test")

            if body.get("event_type") == "ORDER_CREATED":
                process_order_event(body, message_id)
            else:
                process_lot_event(body, message_id)

            processed += 1

        return {"statusCode": 200, "processed": processed}
