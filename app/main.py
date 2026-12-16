import json
import os
from datetime import date, datetime, timezone
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from routers.marketplace import router as marketplace_router
from routers.orders_qr import router as orders_qr_router

from aws_helpers import (
    compute_event_hash,
    generate_s3_presigned_url,
    get_aws_region,
    get_boto_client,
    get_s3_bucket,
    get_sqs_queue_url,
)
from db import get_connection, is_db_configured
from routers.orders_qr import router as orders_qr_router

load_dotenv()

app = FastAPI(
    title="AgriMarketplace Phase 1 API",
    description="Agricultural Produce Marketplace & QR Traceability on AWS Learner Lab",
    version="0.2.0",
)
app.include_router(orders_qr_router)
app.include_router(marketplace_router)


class LotCreate(BaseModel):
    lot_id: str = Field(..., example="LOT-2026-001")
    product_name: str = Field(..., example="Xoai Cat Hoa Loc")
    farm_name: str = Field(..., example="HTX Nong Nghiep Dong Thap")
    origin_region: str = Field(..., example="Dong Thap")
    harvest_date: date = Field(..., example="2026-12-09")
    quantity_kg: float = Field(..., gt=0, example=500.0)


class EventCreate(BaseModel):
    stage: str = Field(..., example="IN_TRANSIT")
    location: str = Field(..., example="Kho lanh Can Tho")
    actor: str = Field(..., example="Don vi van chuyen A")
    notes: Optional[str] = Field(default="", example="Nhiet do bao quan 12C")


@app.get("/")
def root():
    return {
        "service": "AgriMarketplace Phase 1",
        "ui": "/ui",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "region": get_aws_region(),
        "db_configured": is_db_configured(),
        "s3_configured": bool(get_s3_bucket()),
        "sqs_configured": bool(get_sqs_queue_url()),
    }


@app.post("/lots", status_code=201)
def create_lot(lot: LotCreate):
    if not is_db_configured():
        raise HTTPException(status_code=503, detail="RDS chưa được cấu hình (DB_HOST/DB_PASSWORD).")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lot_id FROM lots WHERE lot_id = %s", (lot.lot_id,))
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="lot_id đã tồn tại.")

            cur.execute(
                """
                INSERT INTO lots (lot_id, product_name, farm_name, origin_region, harvest_date, quantity_kg)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    lot.lot_id,
                    lot.product_name,
                    lot.farm_name,
                    lot.origin_region,
                    lot.harvest_date,
                    lot.quantity_kg,
                ),
            )
    return {"message": "Created lot", "lot_id": lot.lot_id}


@app.get("/lots/{lot_id}")
def get_lot(lot_id: str):
    if not is_db_configured():
        raise HTTPException(status_code=503, detail="RDS chưa được cấu hình.")

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM lots WHERE lot_id = %s", (lot_id,))
            lot = cur.fetchone()
            if not lot:
                raise HTTPException(status_code=404, detail="Không tìm thấy lô hàng.")

            cur.execute(
                "SELECT * FROM supply_chain_events WHERE lot_id = %s ORDER BY event_id ASC",
                (lot_id,),
            )
            events = cur.fetchall()

            cur.execute(
                "SELECT * FROM certificates WHERE lot_id = %s ORDER BY cert_id ASC",
                (lot_id,),
            )
            certificates = cur.fetchall()

    return {"lot": lot, "events": events, "certificates": certificates}


@app.post("/lots/{lot_id}/events", status_code=201)
def add_event(lot_id: str, event: EventCreate):
    if not is_db_configured():
        raise HTTPException(status_code=503, detail="RDS chưa được cấu hình.")

    timestamp = datetime.now(timezone.utc).isoformat()
    payload = {
        "lot_id": lot_id,
        "stage": event.stage,
        "location": event.location,
        "actor": event.actor,
        "notes": event.notes or "",
        "timestamp": timestamp,
    }

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT lot_id FROM lots WHERE lot_id = %s", (lot_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Không tìm thấy lô hàng.")

            cur.execute(
                "SELECT event_hash FROM supply_chain_events WHERE lot_id = %s ORDER BY event_id DESC LIMIT 1",
                (lot_id,),
            )
            last_row = cur.fetchone()
            prev_hash = last_row["event_hash"] if last_row else "0" * 64
            event_hash = compute_event_hash(payload, prev_hash)

            cur.execute(
                """
                INSERT INTO supply_chain_events (lot_id, stage, location, actor, notes, prev_hash, event_hash)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (lot_id, event.stage, event.location, event.actor, event.notes, prev_hash, event_hash),
            )
            cur.execute(
                "UPDATE lots SET current_stage = %s WHERE lot_id = %s",
                (event.stage, lot_id),
            )

    sqs_message_id = None
    queue_url = get_sqs_queue_url()
    if queue_url:
        sqs = get_boto_client("sqs")
        resp = sqs.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps({**payload, "prev_hash": prev_hash, "event_hash": event_hash}),
        )
        sqs_message_id = resp.get("MessageId")

    return {
        "message": "Event recorded",
        "lot_id": lot_id,
        "event_hash": event_hash,
        "sqs_message_id": sqs_message_id,
    }


@app.post("/lots/{lot_id}/certificates", status_code=201)
async def upload_certificate(
    lot_id: str,
    doc_type: str = Form(default="VietGAP"),
    file: UploadFile = File(...),
):
    bucket = get_s3_bucket()
    if not bucket:
        raise HTTPException(status_code=503, detail="S3_BUCKET chưa được cấu hình.")

    s3_key = f"lots/{lot_id}/{file.filename}"
    content = await file.read()

    s3 = get_boto_client("s3")
    s3.put_object(Bucket=bucket, Key=s3_key, Body=content, ContentType=file.content_type or "application/octet-stream")

    if is_db_configured():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO certificates (lot_id, s3_key, doc_type) VALUES (%s, %s, %s)",
                    (lot_id, s3_key, doc_type),
                )

    presigned_url = generate_s3_presigned_url(s3_key, expires_in=3600)
    return {"message": "Uploaded to S3", "s3_key": s3_key, "presigned_url": presigned_url}
