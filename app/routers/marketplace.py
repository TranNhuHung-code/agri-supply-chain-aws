from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from aws_helpers import generate_s3_presigned_url
from db import get_connection, is_db_configured

router = APIRouter(tags=["Marketplace: Sellers, Seasonal Products & Ratings"])


class SellerCreate(BaseModel):
    farm_name: str = Field(..., example="HTX Buoi Da Xanh Ben Tre")
    owner_name: str = Field(..., example="Tran Van B")
    region: str = Field(..., example="Ben Tre")
    phone: Optional[str] = Field(default="", example="0909123456")
    email: Optional[str] = Field(default="", example="htx.bentre@example.com")


class ProductCreate(BaseModel):
    seller_id: int = Field(..., example=1)
    lot_id: Optional[str] = Field(default=None, example="LOT-2026-001")
    name: str = Field(..., example="Buoi Da Xanh")
    season: str = Field(..., example="Summer-Autumn")
    category: str = Field(default="Fruit", example="Fruit")
    price_per_kg: float = Field(..., gt=0, example=45000.0)
    stock_kg: float = Field(..., ge=0, example=150.0)
    description: Optional[str] = Field(default="", example="Buoi huu co dat chuan VietGAP")


class RatingCreate(BaseModel):
    buyer_name: str = Field(..., example="Nguyen Van A")
    score: int = Field(..., ge=1, le=5, example=5)
    comment: Optional[str] = Field(default="", example="Nong san tuoi ngon, giao dung hen")


def _require_db():
    if not is_db_configured():
        raise HTTPException(status_code=503, detail="RDS chưa được cấu hình (DB_HOST/DB_PASSWORD).")


@router.post("/sellers", status_code=201)
def create_seller(seller: SellerCreate):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sellers (farm_name, owner_name, region, phone, email)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (seller.farm_name, seller.owner_name, seller.region, seller.phone, seller.email),
            )
            seller_id = cur.lastrowid
    return {"message": "Created seller", "seller_id": seller_id}


@router.get("/sellers")
def list_sellers(region: Optional[str] = Query(default=None)):
    _require_db()
    query = """
        SELECT s.*,
               COUNT(r.rating_id) AS rating_count,
               COALESCE(ROUND(AVG(r.score), 2), 0) AS avg_score
        FROM sellers s
        LEFT JOIN seller_ratings r ON s.seller_id = r.seller_id
    """
    params = []
    if region:
        query += " WHERE s.region = %s"
        params.append(region)
    query += " GROUP BY s.seller_id ORDER BY s.seller_id ASC"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            sellers = cur.fetchall()
    return {"sellers": sellers}


@router.get("/sellers/{seller_id}")
def get_seller(seller_id: int):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.*,
                       COUNT(r.rating_id) AS rating_count,
                       COALESCE(ROUND(AVG(r.score), 2), 0) AS avg_score
                FROM sellers s
                LEFT JOIN seller_ratings r ON s.seller_id = r.seller_id
                WHERE s.seller_id = %s
                GROUP BY s.seller_id
                """,
                (seller_id,),
            )
            seller = cur.fetchone()
            if not seller:
                raise HTTPException(status_code=404, detail="Không tìm thấy người bán.")

            cur.execute(
                "SELECT * FROM products WHERE seller_id = %s ORDER BY product_id DESC",
                (seller_id,),
            )
            products = cur.fetchall()
    return {"seller": seller, "products": products}


@router.post("/products", status_code=201)
def create_product(product: ProductCreate):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT seller_id FROM sellers WHERE seller_id = %s", (product.seller_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Không tìm thấy seller_id.")

            if product.lot_id:
                cur.execute("SELECT lot_id FROM lots WHERE lot_id = %s", (product.lot_id,))
                if not cur.fetchone():
                    raise HTTPException(status_code=404, detail="Không tìm thấy lot_id.")

            cur.execute(
                """
                INSERT INTO products (seller_id, lot_id, name, season, category, price_per_kg, stock_kg, description)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    product.seller_id,
                    product.lot_id,
                    product.name,
                    product.season,
                    product.category,
                    product.price_per_kg,
                    product.stock_kg,
                    product.description,
                ),
            )
            product_id = cur.lastrowid
    return {"message": "Created seasonal product", "product_id": product_id}


@router.get("/products")
def list_products(
    season: Optional[str] = Query(default=None, description="VD: Winter-Spring, Summer-Autumn"),
    category: Optional[str] = Query(default=None),
    seller_id: Optional[int] = Query(default=None),
    only_active: bool = Query(default=True),
):
    _require_db()
    conditions = []
    params = []
    if only_active:
        conditions.append("p.is_active = TRUE")
    if season:
        conditions.append("p.season = %s")
        params.append(season)
    if category:
        conditions.append("p.category = %s")
        params.append(category)
    if seller_id is not None:
        conditions.append("p.seller_id = %s")
        params.append(seller_id)

    where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    query = f"""
        SELECT p.*, s.farm_name, s.region AS seller_region
        FROM products p
        JOIN sellers s ON p.seller_id = s.seller_id
        {where_sql}
        ORDER BY p.product_id DESC
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

    for row in rows:
        row["photo_url"] = generate_s3_presigned_url(row["photo_s3_key"]) if row.get("photo_s3_key") else None
    return {"products": rows}


@router.get("/products/{product_id}")
def get_product(product_id: int):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.*, s.farm_name, s.owner_name, s.region AS seller_region
                FROM products p
                JOIN sellers s ON p.seller_id = s.seller_id
                WHERE p.product_id = %s
                """,
                (product_id,),
            )
            product = cur.fetchone()
    if not product:
        raise HTTPException(status_code=404, detail="Không tìm thấy sản phẩm.")
    product["photo_url"] = generate_s3_presigned_url(product["photo_s3_key"]) if product.get("photo_s3_key") else None
    return {"product": product}


@router.post("/sellers/{seller_id}/ratings", status_code=201)
def create_seller_rating(seller_id: int, rating: RatingCreate):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT seller_id FROM sellers WHERE seller_id = %s", (seller_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Không tìm thấy người bán.")

            cur.execute(
                """
                INSERT INTO seller_ratings (seller_id, buyer_name, score, comment)
                VALUES (%s, %s, %s, %s)
                """,
                (seller_id, rating.buyer_name, rating.score, rating.comment),
            )
            rating_id = cur.lastrowid
    return {"message": "Rating submitted", "rating_id": rating_id, "seller_id": seller_id}


@router.get("/sellers/{seller_id}/ratings")
def get_seller_ratings(seller_id: int):
    _require_db()
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT seller_id, farm_name FROM sellers WHERE seller_id = %s", (seller_id,))
            seller = cur.fetchone()
            if not seller:
                raise HTTPException(status_code=404, detail="Không tìm thấy người bán.")

            cur.execute(
                "SELECT * FROM seller_ratings WHERE seller_id = %s ORDER BY rating_id DESC",
                (seller_id,),
            )
            ratings = cur.fetchall()
            avg_score = round(sum(r["score"] for r in ratings) / len(ratings), 2) if ratings else 0
    return {
        "seller": seller,
        "total_ratings": len(ratings),
        "avg_score": avg_score,
        "ratings": ratings,
    }