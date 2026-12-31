import html
import io
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from aws_helpers import (
    generate_s3_presigned_url,
    get_boto_client,
    get_s3_bucket,
    get_sqs_queue_url,
)
from db import get_connection, is_db_configured

router = APIRouter(tags=["S3 Photos, Orders SQS & QR Traceability"])


class OrderCreate(BaseModel):
    product_id: int = Field(..., example=1)
    buyer_name: str = Field(..., example="Nguyen Van A")
    buyer_email: Optional[str] = Field(default="", example="buyer@example.com")
    quantity_kg: float = Field(..., gt=0, example=10.0)
    # Optional fallbacks when testing SQS flow before RDS is connected
    product_name: Optional[str] = Field(default=None, example="Xoai Cat Hoa Loc")
    unit_price: Optional[float] = Field(default=None, gt=0, example=50000.0)
    lot_id: Optional[str] = Field(default=None, example="LOT-2026-001")


def _safe_filename(filename: Optional[str]) -> str:
    base = os.path.basename(filename or "photo.jpg")
    cleaned = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in base)
    return cleaned or "photo.jpg"


@router.post("/photos/upload", status_code=201)
async def upload_product_photo(
    product_id: Optional[int] = Form(default=None),
    folder: str = Form(default="products"),
    file: UploadFile = File(...),
):
    """Upload a product image to S3 and return a temporary Presigned URL."""
    bucket = get_s3_bucket()
    if not bucket:
        raise HTTPException(status_code=503, detail="S3_BUCKET chưa được cấu hình.")

    safe_folder = "products" if folder not in ("products", "lots") else folder
    target = str(product_id) if product_id is not None else "samples"
    unique_name = f"{uuid.uuid4().hex[:8]}_{_safe_filename(file.filename)}"
    s3_key = f"{safe_folder}/{target}/{unique_name}"
    content = await file.read()

    s3 = get_boto_client("s3")
    s3.put_object(
        Bucket=bucket,
        Key=s3_key,
        Body=content,
        ContentType=file.content_type or "image/jpeg",
    )

    db_updated = False
    if product_id is not None and is_db_configured():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE products SET photo_s3_key = %s WHERE product_id = %s",
                    (s3_key, product_id),
                )
                db_updated = cur.rowcount > 0

    presigned_url = generate_s3_presigned_url(s3_key, expires_in=3600)
    return {
        "message": "Uploaded photo to S3",
        "s3_key": s3_key,
        "presigned_url": presigned_url,
        "db_updated": db_updated,
    }


@router.get("/photos/presigned")
def get_presigned_photo_url(
    s3_key: str = Query(..., description="S3 object key, e.g. products/1/mango.jpg"),
    expires_in: int = Query(default=3600, ge=60, le=86400),
):
    """Return a fresh Presigned URL for reading a private S3 object."""
    bucket = get_s3_bucket()
    if not bucket:
        raise HTTPException(status_code=503, detail="S3_BUCKET chưa được cấu hình.")
    url = generate_s3_presigned_url(s3_key, expires_in=expires_in)
    return {"s3_key": s3_key, "expires_in": expires_in, "presigned_url": url}


@router.get("/photos/list")
def list_s3_photos(prefix: str = Query(default="products/")):
    """List uploaded objects under an S3 prefix with Presigned URLs."""
    bucket = get_s3_bucket()
    if not bucket:
        raise HTTPException(status_code=503, detail="S3_BUCKET chưa được cấu hình.")
    s3 = get_boto_client("s3")
    resp = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=20)
    items = []
    for obj in resp.get("Contents", []):
        key = obj["Key"]
        if key.endswith("/"):
            continue
        items.append({
            "s3_key": key,
            "size": obj["Size"],
            "last_modified": obj["LastModified"].isoformat(),
            "presigned_url": generate_s3_presigned_url(key, expires_in=3600),
        })
    return {"bucket": bucket, "prefix": prefix, "items": items}


@router.post("/orders", status_code=201)
def create_order(order: OrderCreate):
    """Create a marketplace order and push ORDER_CREATED event to SQS."""
    order_id = f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()

    product_name = order.product_name or f"Product #{order.product_id}"
    lot_id = order.lot_id or ""
    unit_price = order.unit_price or 50000.0
    total_price = round(unit_price * order.quantity_kg, 2)
    db_persisted = False

    if is_db_configured():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT product_id, name, lot_id, price_per_kg, stock_kg FROM products WHERE product_id = %s",
                    (order.product_id,),
                )
                product = cur.fetchone()
                if not product:
                    raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm trong RDS.")

                stock_kg = float(product["stock_kg"])
                if stock_kg < order.quantity_kg:
                    raise HTTPException(status_code=400, detail=f"Tồn kho không đủ (còn {stock_kg} kg).")

                product_name = product["name"]
                lot_id = product.get("lot_id") or ""
                unit_price = float(product["price_per_kg"])
                total_price = round(unit_price * order.quantity_kg, 2)

                cur.execute(
                    """
                    INSERT INTO orders (order_id, product_id, buyer_name, buyer_email, quantity_kg, total_price, status)
                    VALUES (%s, %s, %s, %s, %s, %s, 'PENDING')
                    """,
                    (
                        order_id,
                        order.product_id,
                        order.buyer_name,
                        order.buyer_email or "",
                        order.quantity_kg,
                        total_price,
                    ),
                )
                cur.execute(
                    "UPDATE products SET stock_kg = stock_kg - %s WHERE product_id = %s",
                    (order.quantity_kg, order.product_id),
                )
                db_persisted = True

    sqs_message_id = None
    queue_url = get_sqs_queue_url()
    if queue_url:
        sqs = get_boto_client("sqs")
        event_payload = {
            "event_type": "ORDER_CREATED",
            "order_id": order_id,
            "product_id": order.product_id,
            "product_name": product_name,
            "lot_id": lot_id,
            "buyer_name": order.buyer_name,
            "buyer_email": order.buyer_email or "",
            "quantity_kg": order.quantity_kg,
            "total_price": total_price,
            "created_at": created_at,
        }
        resp = sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(event_payload))
        sqs_message_id = resp.get("MessageId")

        if db_persisted and sqs_message_id:
            with get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE orders SET sqs_message_id = %s WHERE order_id = %s",
                        (sqs_message_id, order_id),
                    )

    return {
        "message": "Order created and queued to SQS" if sqs_message_id else "Order created (SQS_QUEUE_URL chưa cấu hình)",
        "order_id": order_id,
        "product_id": order.product_id,
        "product_name": product_name,
        "lot_id": lot_id or None,
        "quantity_kg": order.quantity_kg,
        "total_price": total_price,
        "status": "PENDING",
        "sqs_message_id": sqs_message_id,
        "db_persisted": db_persisted,
    }


@router.get("/orders/{order_id}")
def get_order_status(order_id: str):
    """Fetch order details from RDS (if configured) and Lambda S3 receipts."""
    db_order = None
    if is_db_configured():
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT o.*, p.name AS product_name, p.lot_id
                    FROM orders o
                    JOIN products p ON o.product_id = p.product_id
                    WHERE o.order_id = %s
                    """,
                    (order_id,),
                )
                db_order = cur.fetchone()

    s3_receipts = []
    bucket = get_s3_bucket()
    if bucket:
        s3 = get_boto_client("s3")
        listed = s3.list_objects_v2(Bucket=bucket, Prefix=f"orders/{order_id}/")
        for obj in listed.get("Contents", []):
            key = obj["Key"]
            raw = s3.get_object(Bucket=bucket, Key=key)["Body"].read().decode("utf-8")
            s3_receipts.append({"s3_key": key, "receipt": json.loads(raw)})

    if not db_order and not s3_receipts:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng.")

    return {
        "order_id": order_id,
        "db_order": db_order,
        "lambda_processed": len(s3_receipts) > 0,
        "s3_receipts": s3_receipts,
    }


@router.get("/lots/{lot_id}/qr")
def generate_lot_qr(
    lot_id: str,
    request: Request,
    fmt: str = Query(default="svg", pattern="^(svg|png)$"),
):
    """Generate a scannable QR code pointing to /trace/{lot_id}."""
    trace_url = f"{str(request.base_url).rstrip('/')}/trace/{lot_id}"
    try:
        import segno
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Thư viện 'segno' chưa được cài đặt. Chạy 'pip install segno' và thêm 'segno' vào app/requirements.txt.",
        ) from exc

    qr = segno.make(trace_url, error="m")
    buf = io.BytesIO()
    if fmt == "png":
        qr.save(buf, kind="png", scale=8, border=2)
        return Response(content=buf.getvalue(), media_type="image/png")

    qr.save(buf, kind="svg", scale=6, border=2, xmldecl=False)
    return Response(content=buf.getvalue(), media_type="image/svg+xml")


def _load_s3_lot_audits(lot_id: str) -> list:
    bucket = get_s3_bucket()
    if not bucket:
        return []
    s3 = get_boto_client("s3")
    listed = s3.list_objects_v2(Bucket=bucket, Prefix=f"audit-logs/{lot_id}/", MaxKeys=20)
    audits = []
    for obj in listed.get("Contents", []):
        raw = s3.get_object(Bucket=bucket, Key=obj["Key"])["Body"].read().decode("utf-8")
        audits.append(json.loads(raw))
    return audits


@router.get("/trace/{lot_id}", response_class=HTMLResponse)
def trace_lot_page(lot_id: str):
    """Render mobile-friendly QR traceability page (lot info, harvest date, events, S3 photo)."""
    lot = None
    events = []
    certificates = []
    product_photo_url = None
    db_ready = is_db_configured()

    if db_ready:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM lots WHERE lot_id = %s", (lot_id,))
                lot = cur.fetchone()
                if lot:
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
                    cur.execute(
                        "SELECT photo_s3_key FROM products WHERE lot_id = %s AND photo_s3_key IS NOT NULL LIMIT 1",
                        (lot_id,),
                    )
                    prod = cur.fetchone()
                    if prod and prod.get("photo_s3_key"):
                        product_photo_url = generate_s3_presigned_url(prod["photo_s3_key"])

    s3_audits = _load_s3_lot_audits(lot_id) if not lot else []

    esc_lot = html.escape(lot_id)
    if lot:
        info_html = f"""
        <div class="card">
          <div class="card-head">
            <h2>Thông tin lô hàng: <span class="lot-code">{esc_lot}</span></h2>
            <span class="status-pill">{html.escape(str(lot['current_stage']))}</span>
          </div>
          <div class="info-grid">
            <div class="info-item"><span class="label">Sản phẩm</span><strong>{html.escape(str(lot['product_name']))}</strong></div>
            <div class="info-item"><span class="label">Nông trại / HTX</span><strong>{html.escape(str(lot['farm_name']))}</strong></div>
            <div class="info-item"><span class="label">Vùng trồng</span><strong>{html.escape(str(lot['origin_region']))}</strong></div>
            <div class="info-item"><span class="label">Ngày thu hoạch</span><strong>{html.escape(str(lot['harvest_date']))}</strong></div>
            <div class="info-item"><span class="label">Sản lượng lô</span><strong>{html.escape(str(lot['quantity_kg']))} kg</strong></div>
            <div class="info-item"><span class="label">Mã định danh lô</span><strong>{esc_lot}</strong></div>
          </div>
        </div>
        """
    else:
        status_note = (
            "Không tìm thấy thông tin lô hàng này trong cơ sở dữ liệu."
            if db_ready
            else "Cơ sở dữ liệu RDS chưa được kết nối — đang hiển thị nhật ký kiểm toán từ S3 (nếu có)."
        )
        info_html = f"""
        <div class="card">
          <h2>Truy xuất lô hàng: <span class="lot-code">{esc_lot}</span></h2>
          <p class="muted">{html.escape(status_note)}</p>
        </div>
        """

    photo_html = (
        f'<div class="card"><h3>Hình ảnh nông sản thực tế</h3><img class="lot-photo" src="{html.escape(product_photo_url)}" alt="Ảnh lô hàng {esc_lot}"/></div>'
        if product_photo_url
        else ""
    )

    timeline_rows = []
    if events:
        prev = "0" * 64
        for ev in events:
            chain_ok = ev.get("prev_hash") == prev
            prev = ev.get("event_hash", "")
            badge_cls = "ok" if chain_ok else "warn"
            badge_txt = "Toàn vẹn · CHAIN_OK" if chain_ok else "Cảnh báo · CHAIN_BROKEN"
            timeline_rows.append(
                f"<li class='tl-item'>"
                f"<div class='tl-dot {badge_cls}'></div>"
                f"<div class='tl-body'>"
                f"<div class='tl-top'><strong>{html.escape(str(ev['stage']))}</strong> <span class='chain-pill {badge_cls}'>{badge_txt}</span></div>"
                f"<div class='tl-meta'>{html.escape(str(ev['location']))} · {html.escape(str(ev['actor']))}</div>"
                f"<div class='tl-hash'>SHA-256: <code>{html.escape(str(ev['event_hash'])[:24])}...</code> · {html.escape(str(ev['recorded_at']))}</div>"
                f"</div></li>"
            )
    elif s3_audits:
        for au in s3_audits:
            ok = bool(au.get("hash_valid"))
            badge_cls = "ok" if ok else "warn"
            badge_txt = "Hợp lệ" if ok else "Cần kiểm tra"
            timeline_rows.append(
                f"<li class='tl-item'>"
                f"<div class='tl-dot {badge_cls}'></div>"
                f"<div class='tl-body'>"
                f"<div class='tl-top'><strong>{html.escape(str(au.get('stage', '')))}</strong> <span class='chain-pill {badge_cls}'>{badge_txt}</span></div>"
                f"<div class='tl-meta'>{html.escape(str(au.get('location', '')))} · {html.escape(str(au.get('actor', '')))}</div>"
                f"</div></li>"
            )

    events_html = (
        "<ul class='timeline'>" + "".join(timeline_rows) + "</ul>"
        if timeline_rows
        else "<p class='muted'>Chưa có sự kiện vận chuyển nào được ghi nhận cho lô hàng này.</p>"
    )

    cert_links = []
    for c in certificates:
        url = generate_s3_presigned_url(c["s3_key"])
        if url:
            cert_links.append(
                f"<li><a class='cert-link' href='{html.escape(url)}' target='_blank'>📄 {html.escape(str(c['doc_type']))} — {html.escape(str(c['s3_key']))}</a></li>"
            )
    certs_html = "<ul class='cert-list'>" + "".join(cert_links) + "</ul>" if cert_links else "<p class='muted'>Chưa có chứng từ kiểm định đính kèm.</p>"

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Truy xuất nguồn gốc — {esc_lot}</title>
  <style>
    :root {{ --green-900: #14532d; --green-700: #15803d; --green-100: #dcfce7; --bg: #f3f7f4; --text: #1e293b; --muted: #64748b; --border: #e2e8f0; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; margin: 0; background: var(--bg); color: var(--text); line-height: 1.5; }}
    .hero {{ background: linear-gradient(135deg, #14532d 0%, #166534 55%, #15803d 100%); color: #fff; padding: 28px 20px; }}
    .hero-inner {{ max-width: 820px; margin: 0 auto; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; }}
    .hero h1 {{ margin: 0; font-size: 24px; letter-spacing: -0.02em; }}
    .hero p {{ margin: 4px 0 0; opacity: 0.9; font-size: 14px; }}
    .nav-btn {{ display: inline-block; padding: 8px 14px; border-radius: 999px; background: rgba(255,255,255,0.16); color: #fff; text-decoration: none; font-size: 13px; font-weight: 600; backdrop-filter: blur(4px); }}
    .nav-btn:hover {{ background: rgba(255,255,255,0.28); }}
    .wrap {{ max-width: 820px; margin: 22px auto 40px; padding: 0 16px; }}
    .card {{ background: #fff; border: 1px solid var(--border); border-radius: 14px; padding: 20px; margin-bottom: 16px; box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05); }}
    .card h2, .card h3 {{ margin: 0 0 14px; font-size: 18px; color: var(--green-900); }}
    .card-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 14px; }}
    .card-head h2 {{ margin: 0; }}
    .lot-code {{ color: var(--green-700); }}
    .status-pill {{ background: var(--green-100); color: var(--green-900); padding: 4px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; }}
    .info-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; }}
    .info-item {{ background: #f8fafc; border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; }}
    .info-item .label {{ display: block; font-size: 12px; color: var(--muted); margin-bottom: 2px; }}
    .lot-photo {{ width: 100%; max-height: 360px; object-fit: cover; border-radius: 10px; display: block; }}
    .qr-wrap {{ display: flex; flex-wrap: wrap; align-items: center; gap: 20px; }}
    .qr-wrap img {{ border: 1px solid var(--border); border-radius: 12px; padding: 8px; background: #fff; }}
    .timeline {{ list-style: none; padding: 0; margin: 0; border-left: 2px solid #bbf7d0; margin-left: 8px; }}
    .tl-item {{ position: relative; padding: 0 0 16px 20px; }}
    .tl-item:last-child {{ padding-bottom: 0; }}
    .tl-dot {{ position: absolute; left: -7px; top: 5px; width: 12px; height: 12px; border-radius: 50%; background: #16a34a; border: 2px solid #fff; box-shadow: 0 0 0 2px #bbf7d0; }}
    .tl-dot.warn {{ background: #dc2626; box-shadow: 0 0 0 2px #fecaca; }}
    .tl-top {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
    .tl-meta {{ font-size: 14px; color: var(--text); margin-top: 2px; }}
    .tl-hash {{ font-size: 12px; color: var(--muted); margin-top: 4px; }}
    .chain-pill {{ font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 999px; }}
    .chain-pill.ok {{ background: #dcfce7; color: #166534; }}
    .chain-pill.warn {{ background: #fee2e2; color: #991b1b; }}
    .cert-list {{ list-style: none; padding: 0; margin: 0; }}
    .cert-link {{ display: inline-block; padding: 6px 0; color: var(--green-700); font-weight: 600; text-decoration: none; }}
    .cert-link:hover {{ text-decoration: underline; }}
    .muted {{ color: var(--muted); margin: 0; font-size: 14px; }}
    code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-size: 12px; }}
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-inner">
      <div>
        <h1>🌱 Truy Xuất Nguồn Gốc Nông Sản</h1>
      </div>
      <div>
        <a class="nav-btn" href="/ui">← Sàn giao dịch</a>
        <a class="nav-btn" href="/docs">API Docs</a>
      </div>
    </div>
  </header>
  <main class="wrap">
    {info_html}
    {photo_html}
    <div class="card">
      <h3>Mã QR truy xuất lô hàng</h3>
      <div class="qr-wrap">
        <img src="/lots/{esc_lot}/qr" alt="Mã QR {esc_lot}" width="168"/>
        <div>
          <p style="margin:0 0 6px;font-weight:600">Quét mã QR bằng điện thoại để kiểm tra nguồn gốc lô hàng.</p>
          <p class="muted">Đường dẫn truy xuất công khai: <code>/trace/{esc_lot}</code></p>
        </div>
      </div>
    </div>
    <div class="card">
      <h3>Hành trình chuỗi cung ứng</h3>
      {events_html}
    </div>
    <div class="card">
      <h3>Chứng từ &amp; Giấy chứng nhận (VietGAP / GlobalGAP)</h3>
      {certs_html}
    </div>
  </main>
</body>
</html>"""


@router.get("/ui", response_class=HTMLResponse)
def marketplace_demo_ui():
    """Interactive Web UI covering all 5 Marketplace features in clean Vietnamese."""
    return """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>AgriMarketplace — Sàn Giao Dịch Nông Sản Minh Bạch</title>
  <style>
    :root {
      --green-900: #14532d;
      --green-700: #15803d;
      --green-600: #16a34a;
      --green-100: #dcfce7;
      --amber-600: #d97706;
      --amber-100: #fef3c7;
      --bg: #f3f7f4;
      --card: #ffffff;
      --text: #1e293b;
      --muted: #64748b;
      --border: #e2e8f0;
    }
    * { box-sizing: border-box; }
    body {
      font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
      margin: 0;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    .hero {
      background: linear-gradient(135deg, #14532d 0%, #166534 55%, #15803d 100%);
      color: #fff;
      padding: 26px 20px 30px;
      box-shadow: 0 6px 24px rgba(20, 83, 45, 0.18);
    }
    .hero-inner {
      max-width: 1180px;
      margin: 0 auto;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
    }
    .brand h1 { margin: 0; font-size: 26px; letter-spacing: -0.02em; }
    .brand p { margin: 5px 0 0; font-size: 14px; opacity: 0.92; }
    .hero-actions { display: flex; flex-wrap: wrap; gap: 8px; }
    .pill-link {
      display: inline-flex; align-items: center; gap: 6px;
      padding: 8px 14px; border-radius: 999px;
      background: rgba(255,255,255,0.16); color: #fff;
      text-decoration: none; font-size: 13px; font-weight: 600;
      transition: background 0.15s ease;
    }
    .pill-link:hover { background: rgba(255,255,255,0.28); }
    .container { max-width: 1180px; margin: 24px auto 48px; padding: 0 18px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 18px; }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
      display: flex;
      flex-direction: column;
    }
    .card.wide { grid-column: 1 / -1; }
    .card-title {
      display: flex; align-items: center; gap: 10px;
      margin: 0 0 14px; font-size: 18px; color: var(--green-900);
    }
    .step-badge {
      width: 28px; height: 28px; border-radius: 8px;
      background: var(--green-100); color: var(--green-900);
      display: inline-flex; align-items: center; justify-content: center;
      font-size: 13px; font-weight: 800; flex-shrink: 0;
    }
    label.field-lbl {
      display: block; font-size: 12.5px; font-weight: 600;
      color: var(--muted); margin: 8px 0 3px;
    }
    input, select, button {
      width: 100%; padding: 9px 12px; border-radius: 8px;
      font-size: 14px; font-family: inherit;
    }
    input, select {
      border: 1px solid #cbd5e1; background: #fff; color: var(--text);
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    input:focus, select:focus {
      outline: none; border-color: var(--green-600);
      box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.15);
    }
    button {
      border: none; cursor: pointer; font-weight: 600;
      margin-top: 8px; transition: transform 0.08s ease, background 0.15s ease;
    }
    button:active { transform: scale(0.99); }
    .btn-primary { background: var(--green-700); color: #fff; }
    .btn-primary:hover { background: var(--green-900); }
    .btn-accent { background: var(--amber-600); color: #fff; }
    .btn-accent:hover { background: #b45309; }
    .btn-outline { background: #fff; color: var(--green-700); border: 1.5px solid var(--green-700); }
    .btn-outline:hover { background: var(--green-100); }
    .row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
    .row > * { flex: 1; min-width: 140px; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
    .chip {
      width: auto; margin: 0; padding: 5px 12px; border-radius: 999px;
      font-size: 12.5px; font-weight: 600;
      background: #f1f5f9; color: #334155; border: 1px solid #e2e8f0;
    }
    .chip:hover, .chip.active { background: var(--green-100); color: var(--green-900); border-color: #86efac; }
    .prod-grid {
      display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
      gap: 14px; margin-top: 16px;
    }
    .prod-item {
      border: 1px solid var(--border); border-radius: 12px; overflow: hidden;
      background: #fff; display: flex; flex-direction: column;
      transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .prod-item:hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08); }
    .prod-img-wrap { height: 152px; background: linear-gradient(135deg, #dcfce7, #fef3c7); display: flex; align-items: center; justify-content: center; overflow: hidden; }
    .prod-img-wrap img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .prod-img-placeholder { font-size: 38px; opacity: 0.7; }
    .prod-body { padding: 12px 14px; flex: 1; display: flex; flex-direction: column; gap: 6px; }
    .prod-name { font-size: 15.5px; font-weight: 700; color: var(--text); }
    .prod-meta { font-size: 12.5px; color: var(--muted); }
    .season-pill {
      display: inline-block; background: var(--amber-100); color: #92400e;
      padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700;
    }
    .price-row { display: flex; justify-content: space-between; align-items: baseline; margin-top: 2px; }
    .price { font-size: 16px; font-weight: 800; color: var(--green-700); }
    .stock { font-size: 12px; color: var(--muted); background: #f1f5f9; padding: 2px 8px; border-radius: 6px; }
    .prod-actions { display: flex; gap: 8px; margin-top: auto; padding-top: 8px; }
    .prod-actions a, .prod-actions button {
      flex: 1; text-align: center; text-decoration: none;
      padding: 7px 8px; border-radius: 7px; font-size: 12.5px; font-weight: 600; margin: 0;
    }
    .btn-qr-sm { background: #f1f5f9; color: #0f172a; border: 1px solid #cbd5e1; }
    .btn-qr-sm:hover { background: #e2e8f0; }
    .btn-buy-sm { background: var(--green-700); color: #fff; }
    .btn-buy-sm:hover { background: var(--green-900); }
    .notice {
      margin-top: 10px; padding: 9px 12px; border-radius: 8px;
      font-size: 13px; font-weight: 600; display: none;
    }
    .notice.ok { display: block; background: #dcfce7; color: #166534; border: 1px solid #86efac; }
    .notice.err { display: block; background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
    .qr-panel {
      margin-top: 14px; padding: 14px; border: 1px dashed #cbd5e1;
      border-radius: 10px; text-align: center; background: #f8fafc;
    }
    .qr-panel img { background: #fff; padding: 8px; border-radius: 10px; border: 1px solid var(--border); }
    .qr-link {
      display: inline-block; margin-top: 10px; padding: 8px 14px;
      border-radius: 8px; background: var(--green-700); color: #fff;
      text-decoration: none; font-size: 13px; font-weight: 600;
    }
    .rating-summary {
      margin-top: 10px; padding: 10px 12px; border-radius: 10px;
      background: #fffbeb; border: 1px solid #fde68a; font-size: 13.5px; display: none;
    }
    details { margin-top: 10px; }
    summary { font-size: 12px; color: var(--muted); cursor: pointer; user-select: none; }
    pre {
      background: #0f172a; color: #e2e8f0; padding: 10px 12px;
      border-radius: 8px; overflow-x: auto; font-size: 12px;
      max-height: 190px; margin: 6px 0 0;
    }
    .preview-img {
      width: 100%; max-height: 180px; object-fit: cover;
      border-radius: 10px; margin-top: 10px; display: none;
      border: 1px solid var(--border);
    }
  </style>
</head>
<body>
  <header class="hero">
    <div class="hero-inner">
      <div class="brand">
        <h1>🌿 AgriMarketplace — Sàn Giao Dịch Nông Sản</h1>
        <p>Kết nối Nông dân &amp; Người mua · Đặt hàng bất đồng bộ · Truy xuất nguồn gốc mã QR</p>
      </div>
      <div class="hero-actions">
        <a class="pill-link" href="/docs">📘 Tài liệu API (/docs)</a>
        <a class="pill-link" href="/health">💚 Trạng thái (/health)</a>
      </div>
    </div>
  </header>

  <main class="container">
    <div class="grid">
      <section class="card wide">
        <h2 class="card-title"><span class="step-badge">1</span> Nông sản theo mùa</h2>
        <div class="row">
          <input id="seasonFilter" placeholder="Nhập mùa vụ cần lọc (VD: Winter-Spring, Summer-Autumn — để trống để xem tất cả)"/>
          <button class="btn-primary" style="max-width: 190px; margin-top: 0" onclick="loadProducts()">🔍 Tải danh sách</button>
        </div>
        <div class="chips">
          <button class="chip active" onclick="quickSeason('', this)">Tất cả mùa vụ</button>
          <button class="chip" onclick="quickSeason('Winter-Spring', this)">🌱 Đông – Xuân (Winter-Spring)</button>
          <button class="chip" onclick="quickSeason('Summer-Autumn', this)">☀️ Hè – Thu (Summer-Autumn)</button>
        </div>
        <div id="prodList" class="prod-grid"><small style="color:#64748b">Đang tải danh sách nông sản...</small></div>
      </section>

      <section class="card">
        <h2 class="card-title"><span class="step-badge">2</span> Tải ảnh nông sản</h2>
        <label class="field-lbl" for="pidPhoto">Mã sản phẩm (Product ID)</label>
        <input id="pidPhoto" type="number" value="1" placeholder="VD: 1"/>
        <label class="field-lbl" for="photoFile">Chọn tệp hình ảnh</label>
        <input id="photoFile" type="file" accept="image/*"/>
        <button class="btn-primary" onclick="uploadPhoto()">☁️ Tải ảnh lên S3</button>
        <div id="photoNotice" class="notice"></div>
        <img id="previewImg" class="preview-img" alt="Ảnh xem trước"/>
        <details>
          <summary>Xem chi tiết phản hồi JSON</summary>
          <pre id="photoOut">Chưa có ảnh nào được tải lên...</pre>
        </details>
      </section>

      <section class="card">
        <h2 class="card-title"><span class="step-badge">3</span> Đặt hàng nông sản</h2>
        <label class="field-lbl" for="ordPid">Mã sản phẩm (Product ID)</label>
        <input id="ordPid" type="number" value="1"/>
        <label class="field-lbl" for="ordBuyer">Họ và tên người mua</label>
        <input id="ordBuyer" value="Trần Như Hưng" placeholder="Nhập họ tên người mua"/>
        <label class="field-lbl" for="ordEmail">Email người mua</label>
        <input id="ordEmail" value="buyer@example.com" placeholder="email@example.com"/>
        <label class="field-lbl" for="ordQty">Số lượng đặt mua (kg)</label>
        <input id="ordQty" type="number" value="5" min="1"/>
        <button class="btn-primary" onclick="placeOrder()">🛒 Đặt hàng ngay</button>
        <button class="btn-outline" onclick="checkLastOrder()">📦 Kiểm tra biên nhận xử lý (S3)</button>
        <div id="orderNotice" class="notice"></div>
        <details open>
          <summary>Chi tiết đơn hàng (JSON)</summary>
          <pre id="orderOut">Chưa có đơn hàng nào được tạo...</pre>
        </details>
      </section>

      <section class="card">
        <h2 class="card-title"><span class="step-badge">4</span> Truy xuất nguồn gốc QR</h2>
        <label class="field-lbl" for="qrLot">Mã lô nông sản (Lot ID)</label>
        <input id="qrLot" value="LOT-2026-001" placeholder="VD: LOT-2026-001"/>
        <button class="btn-primary" onclick="loadQr()">📱 Tạo mã QR &amp; Mở trang truy xuất</button>
        <div id="qrBox" class="qr-panel">
          <span style="font-size:13px;color:#64748b">Nhập mã lô và nhấn nút trên để tạo mã QR truy xuất nguồn gốc.</span>
        </div>
      </section>

      <section class="card">
        <h2 class="card-title"><span class="step-badge">5</span> Đánh giá người bán</h2>
        <label class="field-lbl" for="rateSid">Mã người bán / HTX (Seller ID)</label>
        <input id="rateSid" type="number" value="1"/>
        <label class="field-lbl" for="rateBuyer">Tên người đánh giá</label>
        <input id="rateBuyer" value="Trần Như Hưng"/>
        <label class="field-lbl" for="rateScore">Mức độ hài lòng</label>
        <select id="rateScore">
          <option value="5">⭐⭐⭐⭐⭐ 5 sao — Rất hài lòng</option>
          <option value="4">⭐⭐⭐⭐ 4 sao — Tốt</option>
          <option value="3">⭐⭐⭐ 3 sao — Bình thường</option>
          <option value="2">⭐⭐ 2 sao — Cần cải thiện</option>
          <option value="1">⭐ 1 sao — Kém</option>
        </select>
        <label class="field-lbl" for="rateComment">Nhận xét chi tiết</label>
        <input id="rateComment" value="Nông sản tươi ngon, truy xuất QR rõ ràng"/>
        <div class="row">
          <button class="btn-accent" onclick="submitRating()">⭐ Gửi đánh giá</button>
          <button class="btn-outline" onclick="loadRatings()">📊 Xem điểm trung bình</button>
        </div>
        <div id="ratingSummary" class="rating-summary"></div>
        <details>
          <summary>Xem chi tiết phản hồi JSON</summary>
          <pre id="ratingOut">Chưa tải dữ liệu đánh giá...</pre>
        </details>
      </section>
    </div>
  </main>

  <script>
    let lastOrderId = '';
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

    function quickSeason(val, btn) {
      document.querySelectorAll('.chip').forEach((el) => el.classList.remove('active'));
      if (btn) btn.classList.add('active');
      document.getElementById('seasonFilter').value = val;
      loadProducts();
    }

    async function loadProducts() {
      const season = document.getElementById('seasonFilter').value.trim();
      const url = season ? `/products?season=${encodeURIComponent(season)}` : '/products';
      const box = document.getElementById('prodList');
      box.innerHTML = '<small style="color:#64748b">Đang tải danh sách nông sản...</small>';
      try {
        const res = await fetch(url);
        const data = await res.json();
        if (!res.ok) {
          box.innerHTML = `<small style="color:#b91c1c">${esc(data.detail || 'Không thể tải danh sách sản phẩm')}</small>`;
          return;
        }
        const items = data.products || [];
        if (!items.length) {
          box.innerHTML = '<small style="color:#64748b">Không tìm thấy nông sản nào thuộc mùa vụ này.</small>';
          return;
        }
        box.innerHTML = items.map((p) => `
          <article class="prod-item">
            <div class="prod-img-wrap">
              ${p.photo_url
                ? `<img src="${esc(p.photo_url)}" alt="${esc(p.name)}" onerror="this.style.display='none'"/>`
                : `<span class="prod-img-placeholder">🥭</span>`}
            </div>
            <div class="prod-body">
              <div><span class="season-pill">${esc(p.season)}</span></div>
              <div class="prod-name">#${esc(p.product_id)} · ${esc(p.name)}</div>
              <div class="prod-meta">🏡 ${esc(p.farm_name)} (${esc(p.seller_region)})</div>
              <div class="price-row">
                <span class="price">${Number(p.price_per_kg).toLocaleString('vi-VN')} ₫/kg</span>
                <span class="stock">Tồn: ${esc(p.stock_kg)} kg</span>
              </div>
              <div class="prod-actions">
                ${p.lot_id ? `<a class="btn-qr-sm" href="/trace/${encodeURIComponent(p.lot_id)}" target="_blank">📱 QR ${esc(p.lot_id)}</a>` : ''}
                <button class="btn-buy-sm" onclick="pickProduct(${Number(p.product_id)}, '${esc(p.lot_id || '')}', ${Number(p.seller_id || 1)})">Chọn mua</button>
              </div>
            </div>
          </article>
        `).join('');
      } catch (e) {
        box.innerHTML = `<small style="color:#b91c1c">Lỗi kết nối máy chủ: ${esc(e.message)}</small>`;
      }
    }

    function pickProduct(pid, lotId, sellerId) {
      document.getElementById('ordPid').value = pid;
      document.getElementById('pidPhoto').value = pid;
      if (lotId) document.getElementById('qrLot').value = lotId;
      if (sellerId) document.getElementById('rateSid').value = sellerId;
      document.getElementById('ordQty').focus();
    }

    function showNotice(id, ok, msg) {
      const el = document.getElementById(id);
      el.className = 'notice ' + (ok ? 'ok' : 'err');
      el.textContent = msg;
    }

    async function uploadPhoto() {
      const f = document.getElementById('photoFile').files[0];
      if (!f) return showNotice('photoNotice', false, 'Vui lòng chọn một tệp ảnh trước khi tải lên.');
      const fd = new FormData();
      fd.append('product_id', document.getElementById('pidPhoto').value);
      fd.append('file', f);
      try {
        const res = await fetch('/photos/upload', { method: 'POST', body: fd });
        const data = await res.json();
        document.getElementById('photoOut').textContent = JSON.stringify(data, null, 2);
        if (!res.ok) return showNotice('photoNotice', false, data.detail || 'Tải ảnh thất bại.');
        showNotice('photoNotice', true, `Đã tải ảnh lên S3 thành công (${data.s3_key})`);
        if (data.presigned_url) {
          const img = document.getElementById('previewImg');
          img.src = data.presigned_url;
          img.style.display = 'block';
        }
        loadProducts();
      } catch (e) {
        showNotice('photoNotice', false, 'Lỗi kết nối: ' + e.message);
      }
    }

    async function placeOrder() {
      const payload = {
        product_id: Number(document.getElementById('ordPid').value),
        buyer_name: document.getElementById('ordBuyer').value,
        buyer_email: document.getElementById('ordEmail').value,
        quantity_kg: Number(document.getElementById('ordQty').value),
        lot_id: document.getElementById('qrLot').value
      };
      try {
        const res = await fetch('/orders', {
          method: 'POST',
          headers: {'Content-Type':'application/json'},
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        document.getElementById('orderOut').textContent = JSON.stringify(data, null, 2);
        if (!res.ok) return showNotice('orderNotice', false, data.detail || 'Đặt hàng thất bại.');
        if (data.order_id) lastOrderId = data.order_id;
        showNotice('orderNotice', true, `Đã tạo đơn ${data.order_id} (${Number(data.total_price).toLocaleString('vi-VN')} ₫) và đẩy vào SQS!`);
        loadProducts();
      } catch (e) {
        showNotice('orderNotice', false, 'Lỗi kết nối: ' + e.message);
      }
    }

    async function checkLastOrder() {
      if (!lastOrderId) return showNotice('orderNotice', false, 'Hãy tạo một đơn hàng trước khi kiểm tra biên nhận.');
      try {
        const res = await fetch(`/orders/${encodeURIComponent(lastOrderId)}`);
        const data = await res.json();
        document.getElementById('orderOut').textContent = JSON.stringify(data, null, 2);
        if (data.lambda_processed) {
          showNotice('orderNotice', true, `Lambda đã xử lý đơn ${lastOrderId} và lưu biên nhận lên S3!`);
        } else {
          showNotice('orderNotice', false, `Đơn ${lastOrderId} đang chờ Lambda xử lý (thử bấm lại sau vài giây).`);
        }
      } catch (e) {
        showNotice('orderNotice', false, 'Lỗi kiểm tra biên nhận: ' + e.message);
      }
    }

    function loadQr() {
      const raw = document.getElementById('qrLot').value.trim();
      if (!raw) return;
      const lot = encodeURIComponent(raw);
      document.getElementById('qrBox').innerHTML =
        `<img src="/lots/${lot}/qr" width="168" alt="Mã QR ${esc(raw)}"/><br>` +
        `<a class="qr-link" href="/trace/${lot}" target="_blank">🔗 Mở trang truy xuất /trace/${esc(raw)}</a>`;
    }

    async function submitRating() {
      const sid = Number(document.getElementById('rateSid').value);
      const payload = {
        buyer_name: document.getElementById('rateBuyer').value,
        score: Number(document.getElementById('rateScore').value),
        comment: document.getElementById('rateComment').value
      };
      try {
        const res = await fetch(`/sellers/${sid}/ratings`, {
          method: 'POST',
          headers: {'Content-Type':'application/json'},
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        document.getElementById('ratingOut').textContent = JSON.stringify(data, null, 2);
        if (res.ok) loadRatings();
      } catch (e) {
        document.getElementById('ratingOut').textContent = 'Lỗi kết nối: ' + e.message;
      }
    }

    async function loadRatings() {
      const sid = Number(document.getElementById('rateSid').value);
      try {
        const res = await fetch(`/sellers/${sid}/ratings`);
        const data = await res.json();
        document.getElementById('ratingOut').textContent = JSON.stringify(data, null, 2);
        const box = document.getElementById('ratingSummary');
        if (res.ok && data.seller) {
          box.style.display = 'block';
          box.innerHTML = `<strong>🏡 ${esc(data.seller.farm_name)}</strong><br>Điểm trung bình: <strong>⭐ ${esc(data.avg_score)} / 5</strong> (${esc(data.total_ratings)} lượt đánh giá)`;
        }
      } catch (e) {
        document.getElementById('ratingOut').textContent = 'Lỗi kết nối: ' + e.message;
      }
    }

    loadProducts();
  </script>
</body>
</html>"""
