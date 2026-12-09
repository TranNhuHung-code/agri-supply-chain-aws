# Transparent Agricultural Supply Chain — Phase 1 (AWS Learner Lab)

Hệ thống truy xuất nguồn gốc nông sản minh bạch (Phase 1) triển khai trên **AWS Learner Lab** (`us-east-1` / `us-west-2`), sử dụng kiến trúc hướng sự kiện kết hợp xử lý bất đồng bộ.

## 1. Kiến trúc & 6 Dịch vụ AWS

1. **AWS Elastic Beanstalk (Python FastAPI):** Chạy Web API & giao diện Swagger (`/docs`) quản lý lô nông sản (`Lots`) và sự kiện chuỗi cung ứng (`Events`).
2. **Amazon RDS (MySQL `db.t3.micro`):** Lưu trữ dữ liệu quan hệ (`lots`, `supply_chain_events`, `certificates`).
3. **Amazon S3:** Lưu ảnh nông sản và chứng từ kiểm định (VietGAP/GlobalGAP) qua Presigned URL.
4. **Amazon SQS:** Hàng đợi tin nhắn tách rời (decouple) giữa bước ghi nhận sự kiện trên Web và bước xử lý hậu kỳ.
5. **AWS Lambda (dùng `LabRole`):** Đọc sự kiện từ SQS, tính toán/xác thực mã băm **SHA-256** (nền tảng chống giả mạo cho hướng Research), ghi log CloudWatch và kích hoạt thông báo.
6. **Amazon SNS:** Gửi Email thông báo/cảnh báo khi có lô hàng hoàn tất chặng hoặc phát hiện sự cố.

## 2. Cấu trúc thư mục

```text
agritrace-aws-phase1/
├── app/                     # Source code FastAPI deploy lên Elastic Beanstalk
│   ├── main.py              # API endpoints (/health, /lots, /lots/{id}/events, S3 upload)
│   ├── db.py                # Kết nối RDS MySQL
│   ├── requirements.txt     # Thư viện Python
│   └── Procfile             # Lệnh khởi chạy Gunicorn + Uvicorn cho Elastic Beanstalk
├── lambda/
│   └── event_processor/
│       └── lambda_function.py  # Lambda xử lý SQS -> SHA-256 hash -> SNS
├── iac/
│   └── foundation.yaml      # CloudFormation template (S3, SQS, SNS, Lambda, CloudWatch Alarm)
├── sql/
│   └── schema.sql           # Script tạo bảng MySQL cho Phase 1
├── docs/
│   ├── WORKLOG.md           # Nhật ký giờ làm hàng tuần (2 thành viên, >= 8h/tuần)
│   ├── AI_USAGE.md          # Khai báo các phần có AI hỗ trợ & ghi chú để vấn đáp
│   └── ARCHITECTURE_NOTES.md # Ghi chú vẽ sơ đồ & câu hỏi vấn đáp thường gặp
├── evidence/                # Ảnh chụp Console/CLI theo từng tuần (có Account ID, Region, Time)
│   ├── week1/
│   ├── week2/
│   ├── week3/
│   └── week4/
├── .env.example             # Mẫu biến môi trường (không điền mật khẩu thật vào Git)
└── .gitignore
```

## 3. Ràng buộc AWS Learner Lab (Bắt buộc tuân thủ)

- **Region:** Chỉ dùng `us-east-1` hoặc `us-west-2`.
- **IAM:** Chỉ dùng **`LabRole`** và **`LabInstanceProfile`** có sẵn. Tuyệt đối **không tạo IAM User/Role mới**.
- **Giới hạn Compute/EBS:** EC2 từ `nano` đến `large` (khuyên dùng `t3.micro`/`t3.small`), EBS tối đa 100 GB (`gp2`/`gp3`).
- **Tagging:** Mọi tài nguyên phải gắn tag `Project` và `Owner`.
- **Chi phí:** Tắt/xóa RDS và Elastic Beanstalk sau mỗi buổi làm; kiểm tra chi phí trước khi End Lab.

## 4. Chạy thử Local (Tuần 2)

```bash
cd app
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Mở trình duyệt tại `http://localhost:8000/docs` để test API bằng Swagger UI.

## 5. Lộ trình mở rộng (Phases 2–3 & Research)

- **Phase 2 (IoT):** Thiết bị IoT gửi nhiệt độ/độ ẩm của lô hàng vào cùng SQS Queue (`source = "iot"`) và tái sử dụng Lambda/RDS schema.
- **Phase 3 (Forecasting):** Xuất dữ liệu lịch sử từ RDS sang S3 để huấn luyện mô hình dự báo giá/nhu cầu theo mùa.
- **Research (Tamper-proof Traceability):** So sánh mô hình **hash-chain trên RDS + S3** của Phase 1 với kiến trúc sổ cái bất biến (Blockchain / Amazon QLDB-style append-only log) về độ trễ, thông lượng và chi phí trên AWS.
