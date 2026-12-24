import argparse
import json
import os
import sys
import time
import uuid
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE_URL = os.getenv(
    "EB_BASE_URL",
    "http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com",
)

# Valid 1x1 transparent PNG bytes for S3 upload testing
SAMPLE_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00"
    b"\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def http_request(method: str, url: str, json_body: dict = None, raw_body: bytes = None, headers: dict = None, timeout: int = 20):
    req_headers = dict(headers or {})
    data = raw_body
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            return resp.status, ctype, body
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers.get("Content-Type", ""), exc.read()


def build_multipart(fields: dict, file_field: str, filename: str, file_bytes: bytes, content_type: str):
    boundary = f"----AgriTraceBoundary{uuid.uuid4().hex}"
    chunks = []
    for k, v in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n".encode("utf-8")
    )
    chunks.append(file_bytes)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def main():
    parser = argparse.ArgumentParser(description="AgriMarketplace Phase 1 E2E Test")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="Elastic Beanstalk base URL")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    suffix = uuid.uuid4().hex[:6].upper()
    lot_id = f"LOT-E2E-{suffix}"
    season = "Winter-Spring"
    passed = 0
    total = 11

    def check(step: str, ok: bool, detail: str = ""):
        nonlocal passed
        tag = "PASS" if ok else "FAIL"
        print(f"[{tag}] {step}" + (f" -> {detail}" if detail else ""))
        if not ok:
            raise RuntimeError(f"E2E failed at: {step} ({detail})")
        passed += 1

    print(f"Running E2E against: {base}")
    print("-" * 60)

    # 1. /health
    code, _, body = http_request("GET", f"{base}/health")
    health = json.loads(body.decode("utf-8"))
    check(
        "1. GET /health",
        code == 200 and health.get("db_configured") and health.get("s3_configured") and health.get("sqs_configured"),
        json.dumps(health),
    )

    # 2. POST /sellers
    code, _, body = http_request(
        "POST",
        f"{base}/sellers",
        json_body={
            "farm_name": f"HTX E2E {suffix}",
            "owner_name": "Vo Van Thinh",
            "region": "Dong Thap",
            "phone": "0909000111",
            "email": "e2e@example.com",
        },
    )
    seller_resp = json.loads(body.decode("utf-8"))
    seller_id = seller_resp.get("seller_id")
    check("2. POST /sellers", code == 201 and bool(seller_id), f"seller_id={seller_id}")

    # 3. POST /lots
    code, _, body = http_request(
        "POST",
        f"{base}/lots",
        json_body={
            "lot_id": lot_id,
            "product_name": "Xoai Cat Hoa Loc E2E",
            "farm_name": f"HTX E2E {suffix}",
            "origin_region": "Dong Thap",
            "harvest_date": "2026-12-24",
            "quantity_kg": 100.0,
        },
    )
    check("3. POST /lots", code == 201, f"lot_id={lot_id}")

    # 4. POST /products
    code, _, body = http_request(
        "POST",
        f"{base}/products",
        json_body={
            "seller_id": seller_id,
            "lot_id": lot_id,
            "name": f"Xoai E2E {suffix}",
            "season": season,
            "category": "Fruit",
            "price_per_kg": 45000.0,
            "stock_kg": 50.0,
            "description": "Automated E2E test product",
        },
    )
    prod_resp = json.loads(body.decode("utf-8"))
    product_id = prod_resp.get("product_id")
    check("4. POST /products", code == 201 and bool(product_id), f"product_id={product_id}")

    # 5. GET /products?season=...
    code, _, body = http_request("GET", f"{base}/products?season={urllib.parse.quote(season)}")
    prods = json.loads(body.decode("utf-8")).get("products", [])
    found = any(p.get("product_id") == product_id for p in prods)
    check("5. GET /products?season=Winter-Spring", code == 200 and found, f"count={len(prods)}")

    # 6. POST /photos/upload + verify Presigned URL
    mp_body, mp_ctype = build_multipart(
        {"product_id": str(product_id), "folder": "products"},
        "file",
        f"e2e_{suffix}.png",
        SAMPLE_PNG_BYTES,
        "image/png",
    )
    code, _, body = http_request("POST", f"{base}/photos/upload", raw_body=mp_body, headers={"Content-Type": mp_ctype})
    photo_resp = json.loads(body.decode("utf-8"))
    presigned_url = photo_resp.get("presigned_url")
    p_code, _, _ = http_request("GET", presigned_url) if presigned_url else (0, "", b"")
    check(
        "6. POST /photos/upload + Presigned URL",
        code == 201 and photo_resp.get("db_updated") is True and p_code == 200,
        f"s3_key={photo_resp.get('s3_key')}, presigned_http={p_code}",
    )

    # 7. POST /lots/{lot_id}/events (2 events for SHA-256 chain)
    ev_hashes = []
    for stg, loc in [("HARVESTED", "Vuon Dong Thap"), ("IN_TRANSIT", "Kho lanh Can Tho")]:
        code, _, body = http_request(
            "POST",
            f"{base}/lots/{lot_id}/events",
            json_body={"stage": stg, "location": loc, "actor": "E2E Runner", "notes": "Automated check"},
        )
        ev_resp = json.loads(body.decode("utf-8"))
        if code != 201 or not ev_resp.get("event_hash"):
            check("7. POST /lots/{lot_id}/events", False, body.decode("utf-8", errors="ignore"))
        ev_hashes.append(ev_resp["event_hash"])
    check("7. POST /lots/{lot_id}/events (SHA-256 + SQS)", True, f"2 events, last_hash={ev_hashes[-1][:16]}...")

    # 8. POST /orders + verify stock_kg decreased
    code, _, body = http_request(
        "POST",
        f"{base}/orders",
        json_body={
            "product_id": product_id,
            "buyer_name": "E2E Buyer",
            "buyer_email": "e2e-buyer@example.com",
            "quantity_kg": 5.0,
            "lot_id": lot_id,
        },
    )
    ord_resp = json.loads(body.decode("utf-8"))
    order_id = ord_resp.get("order_id")
    _, _, p_body = http_request("GET", f"{base}/products/{product_id}")
    new_stock = float(json.loads(p_body.decode("utf-8"))["product"]["stock_kg"])
    check(
        "8. POST /orders + RDS stock deduction",
        code == 201 and ord_resp.get("db_persisted") is True and bool(ord_resp.get("sqs_message_id")) and new_stock == 45.0,
        f"order_id={order_id}, new_stock={new_stock}kg",
    )

    # 9. Poll GET /orders/{order_id} for Lambda S3 receipt
    lambda_ok = False
    receipt_count = 0
    for _ in range(6):
        time.sleep(3)
        o_code, _, o_body = http_request("GET", f"{base}/orders/{order_id}")
        if o_code == 200:
            o_data = json.loads(o_body.decode("utf-8"))
            if o_data.get("lambda_processed"):
                lambda_ok = True
                receipt_count = len(o_data.get("s3_receipts", []))
                break
    check("9. GET /orders/{order_id} (Lambda -> S3 receipt)", lambda_ok, f"s3_receipts={receipt_count}")

    # 10. QR SVG & /trace/{lot_id}
    qr_code, qr_ctype, _ = http_request("GET", f"{base}/lots/{lot_id}/qr?fmt=svg")
    tr_code, _, tr_body = http_request("GET", f"{base}/trace/{lot_id}")
    tr_html = tr_body.decode("utf-8", errors="ignore")
    check(
        "10. GET /lots/{lot_id}/qr & /trace/{lot_id}",
        qr_code == 200 and "svg" in qr_ctype and tr_code == 200 and "CHAIN_OK" in tr_html,
        f"qr={qr_code}, trace={tr_code}, CHAIN_OK={'CHAIN_OK' in tr_html}",
    )

    # 11. Seller Ratings
    r_code, _, _ = http_request(
        "POST",
        f"{base}/sellers/{seller_id}/ratings",
        json_body={"buyer_name": "E2E Buyer", "score": 5, "comment": "E2E test rating"},
    )
    g_code, _, g_body = http_request("GET", f"{base}/sellers/{seller_id}/ratings")
    g_data = json.loads(g_body.decode("utf-8"))
    check(
        "11. POST & GET /sellers/{seller_id}/ratings",
        r_code == 201 and g_code == 200 and g_data.get("avg_score") == 5.0,
        f"avg_score={g_data.get('avg_score')}, total={g_data.get('total_ratings')}",
    )

    print("-" * 60)
    print(f"ALL {passed}/{total} E2E CHECKS PASSED! (lot_id={lot_id}, order_id={order_id})")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"\nERROR: {err}", file=sys.stderr)
        sys.exit(1)
