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
          <h2>Thong tin lo hang: {esc_lot}</h2>
          <p><b>San pham:</b> {html.escape(str(lot['product_name']))}</p>
          <p><b>Nong trai / HTX:</b> {html.escape(str(lot['farm_name']))}</p>
          <p><b>Vung trong:</b> {html.escape(str(lot['origin_region']))}</p>
          <p><b>Ngay thu hoach (Harvest Date):</b> {html.escape(str(lot['harvest_date']))}</p>
          <p><b>San luong:</b> {html.escape(str(lot['quantity_kg']))} kg</p>
          <p><b>Trang thai hien tai:</b> <span class="badge">{html.escape(str(lot['current_stage']))}</span></p>
        </div>
        """
    else:
        status_note = (
            "Khong tim thay lo hang trong RDS."
            if db_ready
            else "RDS chua duoc cau hinh — dang hien thi du lieu audit log S3 (neu co)."
        )
        info_html = f"""
        <div class="card">
          <h2>Truy xuat lo hang: {esc_lot}</h2>
          <p class="muted">{html.escape(status_note)}</p>
        </div>
        """

    photo_html = (
        f'<div class="card"><h3>Anh nong san (S3 Presigned URL)</h3><img src="{html.escape(product_photo_url)}" style="max-width:100%;border-radius:8px"/></div>'
        if product_photo_url
        else ""
    )

    timeline_rows = []
    if events:
        prev = "0" * 64
        for ev in events:
            chain_ok = ev.get("prev_hash") == prev
            prev = ev.get("event_hash", "")
            badge = "CHAIN_OK" if chain_ok else "CHAIN_BROKEN"
            timeline_rows.append(
                f"<li><b>{html.escape(str(ev['stage']))}</b> — {html.escape(str(ev['location']))} "
                f"({html.escape(str(ev['actor']))}) [{badge}]<br>"
                f"<small>Hash: <code>{html.escape(str(ev['event_hash'])[:20])}...</code> | {html.escape(str(ev['recorded_at']))}</small></li>"
            )
    elif s3_audits:
        for au in s3_audits:
            timeline_rows.append(
                f"<li><b>{html.escape(str(au.get('stage', '')))}</b> — {html.escape(str(au.get('location', '')))} "
                f"({html.escape(str(au.get('actor', '')))}) [hash_valid={au.get('hash_valid')}]</li>"
            )

    events_html = (
        "<ul>" + "".join(timeline_rows) + "</ul>"
        if timeline_rows
        else "<p class='muted'>Chua co su kien van chuyen nao.</p>"
    )

    cert_links = []
    for c in certificates:
        url = generate_s3_presigned_url(c["s3_key"])
        if url:
            cert_links.append(
                f"<li><a href='{html.escape(url)}' target='_blank'>{html.escape(str(c['doc_type']))} ({html.escape(str(c['s3_key']))})</a></li>"
            )
    certs_html = "<ul>" + "".join(cert_links) + "</ul>" if cert_links else "<p class='muted'>Chua co chung tu.</p>"

    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Traceability {esc_lot}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 24px auto; padding: 0 16px; background: #f6f8fa; color: #1f2328; }}
    .card {{ background: #fff; border: 1px solid #d0d7de; border-radius: 10px; padding: 16px; margin-bottom: 16px; }}
    .badge {{ background: #dafbe1; color: #116329; padding: 2px 8px; border-radius: 12px; font-weight: 600; }}
    .muted {{ color: #656d76; }}
    code {{ background: #f0f3f6; padding: 2px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>AgriMarketplace — QR Traceability</h1>
  {info_html}
  {photo_html}
  <div class="card"><h3>Ma QR lo hang</h3><img src="/lots/{esc_lot}/qr" alt="QR {esc_lot}" width="180"/><br><small>Quet QR de mo trang truy xuat nay</small></div>
  <div class="card"><h3>Hanh trinh chuoi cung ung (SHA-256)</h3>{events_html}</div>
  <div class="card"><h3>Chung tu S3</h3>{certs_html}</div>
  <p><a href="/ui">← Quay lai trang Demo UI</a> | <a href="/docs">Swagger API Docs</a></p>
</body>
</html>"""


@router.get("/ui", response_class=HTMLResponse)
def marketplace_demo_ui():
    """Interactive Web UI covering all 5 Marketplace features for E2E testing & demo."""
    return """<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>AgriMarketplace — Phase 1 Demo UI</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 1120px; margin: 24px auto; padding: 0 16px; background: #f6f8fa; color: #1f2328; }
    .topbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; margin-bottom: 16px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 16px; }
    .card { background: #fff; border: 1px solid #d0d7de; border-radius: 10px; padding: 16px; }
    .card.wide { grid-column: 1 / -1; }
    input, select, button { width: 100%; box-sizing: border-box; padding: 8px; margin: 5px 0; border-radius: 6px; border: 1px solid #d0d7de; }
    button { background: #1f6feb; color: #fff; border: none; cursor: pointer; font-weight: 600; }
    button.secondary { background: #2da44e; }
    button.outline { background: #fff; color: #1f6feb; border: 1px solid #1f6feb; }
    .row { display: flex; gap: 8px; align-items: center; }
    .row > * { flex: 1; }
    .prod-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; margin-top: 12px; }
    .prod-item { border: 1px solid #d8dee4; border-radius: 8px; padding: 10px; background: #fafbfc; font-size: 13px; }
    .prod-item img { width: 100%; height: 120px; object-fit: cover; border-radius: 6px; margin-bottom: 6px; }
    .badge { display: inline-block; background: #ddf4ff; color: #0969da; padding: 2px 7px; border-radius: 10px; font-size: 11px; font-weight: 600; }
    pre { background: #0d1117; color: #c9d1d9; padding: 10px; border-radius: 6px; overflow-x: auto; font-size: 12px; max-height: 220px; }
  </style>
</head>
<body>
  <div class="topbar">
    <h1>AgriMarketplace — Phase 1 Web UI</h1>
    <div><a href="/docs">Swagger UI (/docs)</a> | <a href="/health">Health (/health)</a></div>
  </div>

  <div class="grid">
    <div class="card wide">
      <h3>1. Nong San Theo Mua (Seasonal Product Listings — RDS + S3 Presigned URL)</h3>
      <div class="row">
        <input id="seasonFilter" placeholder="Loc theo mua vu (vd: Winter-Spring, Summer-Autumn — de trong de xem tat ca)"/>
        <button style="max-width: 180px" onclick="loadProducts()">Tai danh sach</button>
      </div>
      <div id="prodList" class="prod-grid"><small>Bam "Tai danh sach" de lay nong san tu RDS...</small></div>
    </div>

    <div class="card">
      <h3>2. Upload Anh Nong San (S3 + Presigned URL)</h3>
      <input id="pidPhoto" type="number" value="1" placeholder="Product ID"/>
      <input id="photoFile" type="file" accept="image/*"/>
      <button onclick="uploadPhoto()">Upload len S3</button>
      <img id="previewImg" style="max-width:100%;margin-top:8px;display:none;border-radius:6px"/>
      <pre id="photoOut">Chua upload...</pre>
    </div>

    <div class="card">
      <h3>3. Dat Hang (Orders via SQS -> Lambda -> SNS)</h3>
      <input id="ordPid" type="number" value="1" placeholder="Product ID"/>
      <input id="ordBuyer" value="Tran Nhu Hung" placeholder="Ten nguoi mua"/>
      <input id="ordEmail" value="buyer@example.com" placeholder="Email nguoi mua"/>
      <input id="ordQty" type="number" value="5" placeholder="So luong (kg)"/>
      <button onclick="placeOrder()">Dat hang qua SQS</button>
      <button class="outline" onclick="checkLastOrder()">Kiem tra bien nhan S3 (Lambda)</button>
      <pre id="orderOut">Chua dat hang...</pre>
    </div>

    <div class="card">
      <h3>4. Truy Xuat Nguon Goc (QR-Code Traceability)</h3>
      <input id="qrLot" value="LOT-2026-001" placeholder="Lot ID"/>
      <button onclick="loadQr()">Tao ma QR & Mo trang Trace</button>
      <div id="qrBox" style="margin-top:8px"></div>
    </div>

    <div class="card">
      <h3>5. Danh Gia Nguoi Ban (Seller Ratings — RDS)</h3>
      <input id="rateSid" type="number" value="1" placeholder="Seller ID"/>
      <input id="rateBuyer" value="Tran Nhu Hung" placeholder="Ten nguoi mua"/>
      <select id="rateScore">
        <option value="5">5 sao — Rat hai long</option>
        <option value="4">4 sao — Tot</option>
        <option value="3">3 sao — Binh thuong</option>
        <option value="2">2 sao — Can cai thien</option>
        <option value="1">1 sao — Kem</option>
      </select>
      <input id="rateComment" value="Nong san tuoi ngon, truy xuat QR ro rang" placeholder="Nhan xet"/>
      <div class="row">
        <button class="secondary" onclick="submitRating()">Gui danh gia</button>
        <button class="outline" onclick="loadRatings()">Xem diem TB</button>
      </div>
      <pre id="ratingOut">Chua tai danh gia...</pre>
    </div>
  </div>

  <script>
    let lastOrderId = '';
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

    async function loadProducts() {
      const season = document.getElementById('seasonFilter').value.trim();
      const url = season ? `/products?season=${encodeURIComponent(season)}` : '/products';
      const box = document.getElementById('prodList');
      box.innerHTML = '<small>Dang tai...</small>';
      try {
        const res = await fetch(url);
        const data = await res.json();
        if (!res.ok) {
          box.innerHTML = `<small>${esc(data.detail || 'Loi tai san pham')}</small>`;
          return;
        }
        const items = data.products || [];
        if (!items.length) {
          box.innerHTML = '<small>Khong co san pham nao phu hop.</small>';
          return;
        }
        box.innerHTML = items.map((p) => `
          <div class="prod-item">
            ${p.photo_url ? `<img src="${esc(p.photo_url)}" alt="${esc(p.name)}"/>` : ''}
            <div><b>#${esc(p.product_id)} ${esc(p.name)}</b></div>
            <div><span class="badge">${esc(p.season)}</span> ${esc(p.farm_name)} (${esc(p.seller_region)})</div>
            <div>Gia: <b>${Number(p.price_per_kg).toLocaleString()} VND/kg</b> | Ton: ${esc(p.stock_kg)} kg</div>
            <div style="margin-top:6px">
              ${p.lot_id ? `<a href="/trace/${encodeURIComponent(p.lot_id)}" target="_blank">QR ${esc(p.lot_id)}</a> | ` : ''}
              <a href="#" onclick="pickProduct(${Number(p.product_id)}, '${esc(p.lot_id || '')}'); return false;">Chon dat hang</a>
            </div>
          </div>
        `).join('');
      } catch (e) {
        box.innerHTML = `<small>Loi ket noi: ${esc(e.message)}</small>`;
      }
    }

    function pickProduct(pid, lotId) {
      document.getElementById('ordPid').value = pid;
      document.getElementById('pidPhoto').value = pid;
      if (lotId) document.getElementById('qrLot').value = lotId;
    }

    async function uploadPhoto() {
      const f = document.getElementById('photoFile').files[0];
      if (!f) return alert('Chon anh truoc!');
      const fd = new FormData();
      fd.append('product_id', document.getElementById('pidPhoto').value);
      fd.append('file', f);
      const res = await fetch('/photos/upload', { method: 'POST', body: fd });
      const data = await res.json();
      document.getElementById('photoOut').textContent = JSON.stringify(data, null, 2);
      if (data.presigned_url) {
        const img = document.getElementById('previewImg');
        img.src = data.presigned_url;
        img.style.display = 'block';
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
      const res = await fetch('/orders', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
      const data = await res.json();
      if (data.order_id) lastOrderId = data.order_id;
      document.getElementById('orderOut').textContent = JSON.stringify(data, null, 2);
    }

    async function checkLastOrder() {
      if (!lastOrderId) return alert('Hay dat 1 don hang truoc!');
      const res = await fetch(`/orders/${encodeURIComponent(lastOrderId)}`);
      const data = await res.json();
      document.getElementById('orderOut').textContent = JSON.stringify(data, null, 2);
    }

    function loadQr() {
      const lot = encodeURIComponent(document.getElementById('qrLot').value);
      document.getElementById('qrBox').innerHTML =
        `<img src="/lots/${lot}/qr" width="160"/><br><a href="/trace/${lot}" target="_blank">Mo trang /trace/${lot}</a>`;
    }

    async function submitRating() {
      const sid = Number(document.getElementById('rateSid').value);
      const payload = {
        buyer_name: document.getElementById('rateBuyer').value,
        score: Number(document.getElementById('rateScore').value),
        comment: document.getElementById('rateComment').value
      };
      const res = await fetch(`/sellers/${sid}/ratings`, { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
      const data = await res.json();
      document.getElementById('ratingOut').textContent = JSON.stringify(data, null, 2);
    }

    async function loadRatings() {
      const sid = Number(document.getElementById('rateSid').value);
      const res = await fetch(`/sellers/${sid}/ratings`);
      const data = await res.json();
      document.getElementById('ratingOut').textContent = JSON.stringify(data, null, 2);
    }

    loadProducts();
  </script>
</body>
</html>"""
