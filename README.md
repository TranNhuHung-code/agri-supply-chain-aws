# Agricultural Produce Marketplace Connecting Farmers and Buyers — Phase 1

**Đồ án môn học:** Điện toán Đám mây (Đợt 2 — HK1 2026–2027)  
**Nhóm đề tài:** Domain Apps | **Định hướng chuyên đề lớn:** Transparent Agricultural Supply Chain  
**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Thành viên thực hiện:**
- **Võ Văn Thịnh** (`24110341`) — Hạ tầng RDS MySQL, Elastic Beanstalk, Core Marketplace API, Security Audit & Automation Scripts
- **Trần Như Hưng** (`24110231`) — Serverless (S3, SQS, Lambda, SNS), CloudWatch Monitoring IaC, QR Traceability, Demo UI & Báo cáo

**Môi trường triển khai:** AWS Learner Lab — Region `us-east-1` (Account ID `2124-0435-8176`)

---

## 1. Tài liệu & Sản phẩm bàn giao Phase 1

| Hạng mục | Đường dẫn / Liên kết |
| :--- | :--- |
| **Báo cáo tổng kết Phase 1** | [`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md) |
| **Sơ đồ kiến trúc hệ thống** | [`docs/architecture.png`](docs/architecture.png) / [`docs/architecture.drawio`](docs/architecture.drawio) |
| **Kịch bản quay Video Demo (<= 10 phút)** | [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md) |
| **Video Demo (<= 10 phút)** | [Xem Video Demo trên Google Drive (`VideoDemo.mp4`)](https://drive.google.com/file/d/17kU9JmSZCmfmeMDvyeh5XUyJ1nSEknjv/view?usp=sharing) |
| **Nhật ký công việc hàng tuần (Worklogs)** | [Tuần 1](docs/WORKLOG.md) · [Tuần 2](docs/WORKLOG_WEEK2.md) · [Tuần 3](docs/WORKLOG_WEEK3.md) · [Tuần 4](docs/WORKLOG_WEEK4.md) |
| **Ảnh minh chứng Console / CLI** | `evidence/week1/` · `evidence/week2/` · `evidence/week-3/` · `evidence/week-4/` |

---

## 2. Tính năng cốt lõi & 6 Dịch vụ AWS

Hệ thống triển khai đầy đủ 5 tính năng Marketplace trên 6 dịch vụ AWS bắt buộc + CloudWatch Monitoring:

1. **AWS Elastic Beanstalk (`agritrace-api` / `agritrace-api-env`, `LabInstanceProfile`):** Chạy ứng dụng Python FastAPI gồm giao diện Web Demo (`/ui`), Swagger UI (`/docs`), `/health`, API Marketplace (`app/routers/marketplace.py`) và API S3/SQS/QR (`app/routers/orders_qr.py`).
2. **Amazon RDS MySQL (`agritrace-db`, `db.t3.micro`):** Lưu trữ 7 bảng dữ liệu quan hệ (`sellers`, `products`, `orders`, `seller_ratings`, `lots`, `supply_chain_events`, `certificates`) nằm sau `agritrace-db-sg` (chỉ mở cổng `3306` từ `agritrace-app-sg`).
3. **Amazon S3 (`agritrace-docs-24110341-24110231-us-east-1`):** Lưu ảnh nông sản (`products/`), chứng từ (`lots/`), biên nhận đơn hàng (`orders/`), audit log SHA-256 (`audit-logs/`) và gói deploy (`deployments/`). Bật `Block Public Access` + `Versioning`, hiển thị ảnh an toàn bằng **Presigned URL**.
4. **Amazon SQS (`agritrace-events-queue` + DLQ `agritrace-events-dlq`):** Hàng đợi tách rời luồng đặt hàng (`ORDER_CREATED`) và sự kiện chuỗi cung ứng (`LOT_EVENT`), cấu hình `maxReceiveCount = 3`.
5. **AWS Lambda (`agritrace-event-processor`, `python3.12`, `LabRole`):** Đọc tin nhắn từ SQS, ghi biên nhận đơn hàng hoặc xác thực chuỗi băm **SHA-256** (`verify_event_hash`) lưu lên S3 và kích hoạt thông báo.
6. **Amazon SNS (`agritrace-alerts-topic`):** Gửi email thông báo đơn hàng mới, cảnh báo giả mạo hash (`HASH_MISMATCH_ALERT`) và cảnh báo CloudWatch Alarms.
7. **Amazon CloudWatch (`AgriMarketplace-Monitoring`):** Dashboard 4 biểu đồ (Lambda, SQS/DLQ, RDS, Elastic Beanstalk) và 3 Alarms (`agritrace-lambda-errors-alarm`, `agritrace-dlq-messages-alarm`, `agritrace-rds-cpu-alarm`) dựng bằng CloudFormation.

---

## 3. Cấu trúc Repository

```text
agri-supply-chain-aws/
├── app/
│   ├── main.py                      # Entrypoint FastAPI (/health, /docs, /lots, mount routers)
│   ├── db.py                        # Kết nối PyMySQL tới Amazon RDS
│   ├── aws_helpers.py               # Boto3 clients, S3 Presigned URL & SHA-256 hash helper
│   ├── routers/
│   │   ├── marketplace.py           # /sellers, /products (lọc theo mùa), /sellers/{id}/ratings
│   │   └── orders_qr.py             # /photos/upload, /orders (SQS), /lots/{id}/qr, /trace/{id}, /ui
│   ├── requirements.txt             # FastAPI, PyMySQL, boto3, segno, ...
│   └── Procfile                     # Gunicorn + Uvicorn cho Elastic Beanstalk
├── lambda/
│   └── event_processor/
│       └── lambda_function.py       # Xử lý ORDER_CREATED & LOT_EVENT (verify_event_hash)
├── iac/
│   ├── foundation.yaml              # CloudFormation: S3, SQS, DLQ, SNS, Lambda, Lambda Alarm
│   └── monitoring.yaml              # CloudFormation: CloudWatch Dashboard & DLQ/RDS CPU Alarms
├── scripts/
│   ├── deploy_eb.ps1                # Tự động đóng gói chuẩn Linux & deploy Elastic Beanstalk
│   └── e2e_test.py                  # Kiểm thử tự động 11 bước End-to-End trên URL EB
├── sql/
│   └── schema.sql                   # Khởi tạo 7 bảng MySQL + dữ liệu mẫu
├── docs/
│   ├── FINAL_REPORT.md              # Báo cáo tổng kết Phase 1
│   ├── DEMO_SCRIPT.md               # Kịch bản quay Video Demo (<= 10 phút)
│   ├── WORKLOG.md                   # Worklog Tuần 1
│   ├── WORKLOG_WEEK2.md             # Worklog Tuần 2
│   ├── WORKLOG_WEEK3.md             # Worklog Tuần 3
│   ├── WORKLOG_WEEK4.md             # Worklog Tuần 4
│   ├── architecture.drawio          # File nguồn sơ đồ kiến trúc Draw.io
│   └── architecture.png             # Ảnh sơ đồ kiến trúc
├── evidence/
│   ├── week1/                       # 10 ảnh minh chứng Tuần 1
│   ├── week2/                       # 15 ảnh minh chứng Tuần 2
│   ├── week-3/                      # 15 ảnh minh chứng Tuần 3
│   └── week-4/                      # Ảnh minh chứng kiểm thử cuối, Chi phí & Cleanup Tuần 4
├── .env.example
└── .gitignore
```

---

## 4. Hướng dẫn triển khai & Kiểm thử

### 4.1. Triển khai hạ tầng bằng CloudFormation (IaC)
1. Deploy [`iac/foundation.yaml`](iac/foundation.yaml) (stack `agritrace-foundation`, `us-east-1`, không chọn IAM Role ở bước Permissions, nhập `NotificationEmail` và `BucketSuffix`), sau đó xác nhận Email SNS.
2. Tạo RDS MySQL `agritrace-db` (`db.t3.micro`, gắn `agritrace-db-sg`) và nạp [`sql/schema.sql`](sql/schema.sql).
3. Triển khai `app/` lên Elastic Beanstalk (`agritrace-api-env`, `LabInstanceProfile`, `agritrace-app-sg`) bằng [`scripts/deploy_eb.ps1`](scripts/deploy_eb.ps1).
4. Deploy [`iac/monitoring.yaml`](iac/monitoring.yaml) (stack `agritrace-monitoring`) để tạo CloudWatch Dashboard và Alarms.

### 4.2. Chạy thử Local & Chạy E2E Test
```powershell
# Chạy FastAPI ở local
cd app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Chạy kiểm thử tự động 11 bước End-to-End vào URL Elastic Beanstalk
python scripts/e2e_test.py --base-url http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com
```

---

## 5. Ràng buộc AWS Learner Lab & Tối ưu chi phí
- **Region:** Duy nhất `us-east-1`.
- **IAM:** Chỉ sử dụng `LabRole` và `LabInstanceProfile` có sẵn, tuyệt đối không tạo IAM User/Role mới.
- **Compute & Storage:** EC2 `t3.micro`, RDS `db.t3.micro`, EBS `gp2`/`gp3` (<= 100 GB).
- **Tagging:** Toàn bộ tài nguyên gắn `Project=AgriSupplyChain-Phase1` và `Owner=VoVanThinh-TranNhuHung`.
- **Cost Control:** Đặt Lambda ngoài VPC (tránh chi phí NAT Gateway), tận dụng Serverless pay-per-use (S3/SQS/Lambda/SNS), Stop RDS sau mỗi buổi và Cleanup toàn bộ tài nguyên tốn phí cuối đợt (**tổng chi phí cuối đợt: `$14.90 / $50.00` — 29.8% ngân sách**).

---

## 6. Lộ trình mở rộng (Phases 2–3 & Research)
- **Phase 2 (IoT Farming Data):** Gắn dữ liệu cảm biến IoT nông trại (nhiệt độ, độ ẩm, vị trí kho lạnh) vào từng `lot_id` thông qua cùng hàng đợi SQS (`event_type = "IOT_TELEMETRY"`), tái sử dụng Lambda & lược đồ RDS của Phase 1.
- **Phase 3 (Seasonal Price & Demand Forecasting):** Xuất dữ liệu đơn hàng và sản lượng theo mùa từ RDS sang S3 Data Lake để xây dựng mô hình dự báo giá và nhu cầu nông sản theo mùa vụ.
- **Research (Tamper-Proof Traceability Models):** Nghiên cứu so sánh mô hình chuỗi băm **SHA-256 trên RDS + S3 Audit Log** (Phase 1) với mô hình lưu trữ sổ cái bất biến (Merkle Tree / Blockchain / Append-only Ledger) về độ trễ ghi nhận, chi phí vận hành trên AWS và khả năng phát hiện sửa đổi dữ liệu.
