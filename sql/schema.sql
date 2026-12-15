CREATE DATABASE IF NOT EXISTS agritrace;
USE agritrace;

CREATE TABLE IF NOT EXISTS lots (
    lot_id VARCHAR(64) PRIMARY KEY,
    product_name VARCHAR(120) NOT NULL,
    farm_name VARCHAR(120) NOT NULL,
    origin_region VARCHAR(120) NOT NULL,
    harvest_date DATE NOT NULL,
    quantity_kg DECIMAL(10, 2) NOT NULL,
    current_stage VARCHAR(40) NOT NULL DEFAULT 'HARVESTED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS supply_chain_events (
    event_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    lot_id VARCHAR(64) NOT NULL,
    stage VARCHAR(40) NOT NULL,
    location VARCHAR(120) NOT NULL,
    actor VARCHAR(120) NOT NULL,
    notes TEXT,
    prev_hash CHAR(64) NOT NULL,
    event_hash CHAR(64) NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS certificates (
    cert_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    lot_id VARCHAR(64) NOT NULL,
    s3_key VARCHAR(255) NOT NULL,
    doc_type VARCHAR(60) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sellers (
    seller_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    farm_name VARCHAR(120) NOT NULL,
    owner_name VARCHAR(120) NOT NULL,
    region VARCHAR(120) NOT NULL,
    phone VARCHAR(30),
    email VARCHAR(120),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS products (
    product_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    seller_id BIGINT NOT NULL,
    lot_id VARCHAR(64) NULL,
    name VARCHAR(150) NOT NULL,
    season VARCHAR(60) NOT NULL,
    category VARCHAR(60) NOT NULL DEFAULT 'Fruit',
    price_per_kg DECIMAL(12, 2) NOT NULL,
    stock_kg DECIMAL(10, 2) NOT NULL DEFAULT 0,
    photo_s3_key VARCHAR(255) NULL,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (seller_id) REFERENCES sellers(seller_id) ON DELETE CASCADE,
    FOREIGN KEY (lot_id) REFERENCES lots(lot_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(64) PRIMARY KEY,
    product_id BIGINT NOT NULL,
    buyer_name VARCHAR(120) NOT NULL,
    buyer_email VARCHAR(120),
    quantity_kg DECIMAL(10, 2) NOT NULL,
    total_price DECIMAL(14, 2) NOT NULL,
    status VARCHAR(40) NOT NULL DEFAULT 'PENDING',
    sqs_message_id VARCHAR(128) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS seller_ratings (
    rating_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    seller_id BIGINT NOT NULL,
    buyer_name VARCHAR(120) NOT NULL,
    score TINYINT NOT NULL CHECK (score BETWEEN 1 AND 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (seller_id) REFERENCES sellers(seller_id) ON DELETE CASCADE
);

-- Seed sample records for quick verification
INSERT IGNORE INTO lots (lot_id, product_name, farm_name, origin_region, harvest_date, quantity_kg, current_stage)
VALUES ('LOT-2026-001', 'Xoai Cat Hoa Loc', 'HTX Nong Nghiep Dong Thap', 'Dong Thap', '2026-12-09', 500.00, 'HARVESTED');

INSERT IGNORE INTO sellers (seller_id, farm_name, owner_name, region, phone, email)
VALUES (1, 'HTX Nong Nghiep Dong Thap', 'Nguyen Van Nong', 'Dong Thap', '0901234567', 'htx.dongthap@example.com');

INSERT IGNORE INTO products (product_id, seller_id, lot_id, name, season, category, price_per_kg, stock_kg, description)
VALUES (1, 1, 'LOT-2026-001', 'Xoai Cat Hoa Loc', 'Winter-Spring', 'Fruit', 50000.00, 200.00, 'Xoai chin cay dat chuan VietGAP, truy xuat nguon goc bang QR');
