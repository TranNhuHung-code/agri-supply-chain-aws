<div align="center">

# BÁO CÁO TIẾN ĐỘ TUẦN 1

**ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY**  
**SÀN GIAO DỊCH NÔNG SẢN KẾT NỐI NÔNG DÂN VÀ NGƯỜI MUA**  
*(Agricultural Produce Marketplace Connecting Farmers and Buyers)*

**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Nhóm đề tài:** Domain Apps  
**Môi trường triển khai:** AWS Learner Lab — `us-east-1`  
**Giai đoạn báo cáo:** Tuần 1 — Thiết kế kiến trúc, Dựng nền tảng AWS & Tagging  
*TP. Hồ Chí Minh, tháng 12 năm 2026*

</div>

| Mã số sinh viên | Họ và tên | Phụ trách chính |
| :--- | :--- | :--- |
| `24110341` | **Võ Văn Thịnh** | Hạ tầng (VPC/SG), Elastic Beanstalk, RDS MySQL, Backend API & IaC |
| `24110231` | **Trần Như Hưng** | Lưu trữ & Sự kiện (S3, SQS, Lambda, SNS), CloudWatch, Sơ đồ & Báo cáo |

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 1

### 1.1. Mục tiêu hệ thống
Xây dựng nền tảng cho **Sàn giao dịch nông sản kết nối Nông dân và Người mua — Agricultural Produce Marketplace (Phase 1)** trên AWS Learner Lab (`us-east-1`), phục vụ đăng bán nông sản theo mùa (lưu ảnh trên S3), đặt hàng bất đồng bộ qua SQS (xử lý bằng Lambda và thông báo qua SNS), truy xuất nguồn gốc qua mã QR (`lot info`, `harvest date`) và đánh giá người bán trên nền Web App (Elastic Beanstalk + RDS MySQL) kết hợp giám sát CloudWatch. Hệ thống làm cơ sở tái sử dụng IaC và mã nguồn cho định hướng mở rộng dữ liệu IoT nông trại (Phase 2), dự báo giá và nhu cầu mùa vụ (Phase 3), và nghiên cứu mô hình truy xuất chống giả mạo bằng chuỗi băm SHA-256 (Research).

### 1.2. Công việc trọng tâm trong tuần
- **Võ Văn Thịnh (`24110341`):** Nghiên cứu Elastic Beanstalk, RDS, VPC/Security Group và `LabRole`; rà soát bộ khung `app/`, `sql/schema.sql`, `iac/foundation.yaml` và chuẩn hóa `.gitignore`, `.env.example`; chạy thử FastAPI ở local (`/health`, `/docs`); thực hiện test luồng `SQS -> Lambda -> S3/SNS` qua AWS CLI và tổng hợp báo cáo tiến độ Tuần 1 (`docs/WORKLOG.md`).
- **Trần Như Hưng (`24110231`):** Nghiên cứu S3, SQS, Lambda, SNS, CloudWatch; khởi tạo repo GitHub; thiết kế sơ đồ kiến trúc Draw.io (`docs/architecture.drawio`, `docs/architecture.png`); kiểm tra `LabRole`, triển khai CloudFormation `iac/foundation.yaml` (S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm), xác nhận Email SNS, kiểm tra Default VPC và tạo 2 Security Groups (`agritrace-app-sg`, `agritrace-db-sg`) kèm đầy đủ Tags `Project`/`Owner`.
- **Phạm vi tuần 1:** Nhóm hoàn thành thiết kế kiến trúc, chuẩn bị bộ khung mã nguồn, lược đồ SQL và template CloudFormation, đồng thời dựng xong lớp hạ tầng nền (S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm, Security Groups) trên AWS Learner Lab làm cơ sở cho đề tài *Agricultural Produce Marketplace Connecting Farmers and Buyers*. Các phần RDS MySQL, triển khai Elastic Beanstalk và tích hợp toàn luồng End-to-End sẽ được thực hiện ở Tuần 2 và Tuần 3 theo đúng kế hoạch 4 tuần.

---

## 2. KẾT QUẢ THỰC HIỆN — VÕ VĂN THỊNH
**Vai trò:** Hạ tầng (VPC/SG), Elastic Beanstalk, RDS MySQL, Backend API & IaC.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 2.1. Nhiệm vụ 1 — Nghiên cứu dịch vụ AWS nền tảng (2.5 giờ)
- Tìm hiểu cơ chế hoạt động và các giới hạn bắt buộc trong AWS Learner Lab đối với Elastic Beanstalk (`LabInstanceProfile`), Amazon RDS MySQL (`db.t3.micro`), Default VPC / Security Groups và IAM `LabRole`.
- Nắm rõ các ràng buộc áp dụng xuyên suốt dự án: chỉ sử dụng Region `us-east-1` hoặc `us-west-2`, không tạo IAM User hoặc IAM Role mới, gắn đầy đủ tags `Project` và `Owner` cho mọi tài nguyên, dừng hoặc xóa tài nguyên tốn phí sau mỗi buổi thực hành.

### 2.2. Nhiệm vụ 2 — Rà soát bộ khung Backend, SQL và chuẩn hóa Git (2.5 giờ)
- **Sản phẩm:** `app/main.py`, `app/db.py`, `app/Procfile`, `app/requirements.txt`, `sql/schema.sql`, `.gitignore`, `.env.example`.
- Rà soát 3 bảng dữ liệu trong `sql/schema.sql` gồm `lots`, `supply_chain_events` (chứa cặp `prev_hash` và `event_hash` độ dài `CHAR(64)` phục vụ chuỗi băm SHA-256) và `certificates`.
- Kiểm tra cấu trúc FastAPI (các endpoint `POST /lots`, `GET /lots/{lot_id}`, `POST /lots/{lot_id}/events`, `POST /lots/{lot_id}/certificates`), cấu hình Gunicorn kết hợp Uvicorn trong `app/Procfile`, đồng thời rà soát `.gitignore` và `.env.example` để tránh lộ mật khẩu cơ sở dữ liệu lên GitHub.

### 2.3. Nhiệm vụ 3 — Test nóng `SQS -> Lambda -> S3/SNS` và lập Worklog (2 giờ)
- Sử dụng Temporary AWS CLI Credentials trên Account chính (`2124-0435-8176`) để gửi tin nhắn test vào SQS, kiểm tra log trên S3 và CloudWatch Logs, đồng thời tổng hợp `docs/WORKLOG.md`.
- **Minh chứng GitHub:** `evidence/week1/07-sqs-send-message.png`, `evidence/week1/08-s3-audit-log.png`, `evidence/week1/09-cloudwatch-log.png`, `evidence/week1/10-sns-email.png`

### 2.4. Nhiệm vụ 4 — Chạy thử FastAPI ở local và rà soát `iac/foundation.yaml` (2 giờ)
- Thiết lập môi trường Python local trong thư mục `app/`, chạy lệnh `uvicorn main:app --reload --port 8000` để kiểm tra endpoint `/health` và giao diện Swagger UI tại `/docs`.
- Rà soát template `iac/foundation.yaml` và ghi nhận điểm cần cập nhật ở Tuần 2–3: đồng bộ hàm kiểm tra băm `verify_event_hash` từ `lambda/event_processor/lambda_function.py` vào code Lambda triển khai thực tế trên AWS.
- **Minh chứng GitHub:** `evidence/week1/06-fastapi-local-docs.png`

---

## 3. KẾT QUẢ THỰC HIỆN — TRẦN NHƯ HƯNG
**Vai trò:** S3, SQS, Lambda, SNS, CloudWatch, Sơ đồ kiến trúc, Worklog & Báo cáo/Demo.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 3.1. Nhiệm vụ 1 — Nghiên cứu dịch vụ Serverless và khởi tạo GitHub repository (2.5 giờ)
- Tìm hiểu Amazon S3 (Block Public Access, Versioning, Presigned URL), Amazon SQS (Queue và Dead-Letter Queue), AWS Lambda (`LabRole`), Amazon SNS (Email Subscription) và CloudWatch Logs/Alarms.
- Khởi tạo repository `TranNhuHung-code/agri-supply-chain-aws` (commit `58d474a` và `22bc356`), tổ chức cấu trúc thư mục `app/`, `lambda/`, `iac/`, `sql/`, `docs/` và `evidence/week1-4/`.

### 3.2. Nhiệm vụ 2 — Thiết kế và vẽ sơ đồ kiến trúc trên Draw.io (2.5 giờ)
- **Sản phẩm:** `docs/architecture.drawio`, `docs/architecture.png`, `docs/ARCHITECTURE_NOTES.md`.
- Thiết kế sơ đồ luồng dữ liệu trên nền `us-east-1`, thể hiện rõ ranh giới Default VPC (Elastic Beanstalk và RDS MySQL), các dịch vụ managed/serverless (S3, SQS, Lambda, SNS, CloudWatch), cùng bộ Tags và `LabRole`/`LabInstanceProfile`.

### 3.3. Nhiệm vụ 3 — Triển khai `iac/foundation.yaml` trên AWS Learner Lab (2.5 giờ)
- **Sản phẩm:** Stack CloudFormation `agritrace-foundation` đạt trạng thái `CREATE_COMPLETE` lúc `09:51:33 UTC+0700` ngày `10/12/2026` tại Region `us-east-1`.

| Tài nguyên | Tên / Output thực tế trên AWS | Ghi chú kiểm chứng |
| :--- | :--- | :--- |
| IAM Role | `LabRole` và `LabInstanceProfile` | Sử dụng role có sẵn của Learner Lab (`212404358176`) |
| S3 Bucket | `agritrace-docs-24110341-24110231-us-east-1` | Block Public Access ON, Versioning Enabled, đủ Tags |
| SQS Queue và DLQ | `agritrace-events-queue` và `agritrace-events-dlq` | `maxReceiveCount = 3`, gắn trigger tới Lambda |
| SNS Topic | `agritrace-alerts-topic` | Đã tạo và xác nhận (`Confirmed`) Email `24110231@student.hcmute.edu.vn` |
| AWS Lambda | `agritrace-event-processor` | Runtime `python3.12`, gắn `LabRole` |
| CloudWatch Alarm | `agritrace-lambda-errors-alarm` | Theo dõi `Errors >= 1`, cảnh báo qua SNS |

- **Minh chứng GitHub:** `evidence/week1/01-iam-labrole.png`, `evidence/week1/02-cloudformation-outputs.png`, `evidence/week1/04-s3-bucket-tags.png`, `evidence/week1/05-sns-confirmed.png`

### 3.4. Nhiệm vụ 4 — Kiểm tra Default VPC, tạo 2 Security Groups và gắn Tags (2 giờ)
Kiểm tra Default VPC trên `us-east-1` (Account ID `2124-0435-8176`) và cấu hình 2 Security Groups để tách biệt tầng ứng dụng và tầng cơ sở dữ liệu.

| Thành phần | ID / Tên tài nguyên | Cấu hình / Vai trò |
| :--- | :--- | :--- |
| Default VPC | `vpc-06026408b78336e74` | CIDR `172.31.0.0/16` tại `us-east-1` |
| App Security Group | `agritrace-app-sg` (`sg-0e79a40637607e2b4`) | Cho phép truy cập HTTP cho ứng dụng Elastic Beanstalk |
| DB Security Group | `agritrace-db-sg` (`sg-01097cbfb11983563`) | Chỉ mở cổng MySQL `3306` từ nguồn `agritrace-app-sg` |
| Tags | `Project` / `Owner` | `AgriSupplyChain-Phase1` / `VoVanThinh-TranNhuHung` |

- **Minh chứng GitHub:** `evidence/week1/03-vpc-security-groups.png`

---

## 4. HỌP NHÓM VÀ THỐNG NHẤT KIẾN TRÚC / TÍCH HỢP
- **Thành viên tham gia:** Võ Văn Thịnh, Trần Như Hưng.
- **Nội dung:** Thảo luận phân công Backend/Infra và Serverless/Docs, rà soát luồng dữ liệu Phase 1 và giải pháp phối hợp khi hai thành viên sử dụng hai tài khoản AWS Learner Lab khác nhau.

### 4.1. Khó khăn nhóm gặp phải
Hai thành viên sở hữu hai tài khoản AWS Academy Learner Lab độc lập, trong khi quy định môn học không cho phép tạo IAM User hay IAM Role mới (chỉ dùng `LabRole` và `LabInstanceProfile`). Nếu dựng Elastic Beanstalk và RDS ở tài khoản này còn S3, SQS, Lambda ở tài khoản khác sẽ gặp vướng mắc phân quyền Cross-Account và làm phân tán Account ID trong ảnh minh chứng, video demo và báo cáo Billing.

### 4.2. Nhóm đã xử lý như thế nào
Nhóm thống nhất chọn 1 tài khoản AWS chính (Account ID `2124-0435-8176`) làm môi trường triển khai tích hợp chung của cả nhóm (thao tác chung qua chia sẻ màn hình hoặc cấp Temporary AWS CLI Credentials từ mục `AWS Details -> Show` khi chạy CLI/SDK). Tài khoản AWS còn lại được dùng làm môi trường thử nghiệm cá nhân để cả hai thành viên đều tự tay chạy thử `iac/foundation.yaml` và nắm rõ từng dịch vụ khi vấn đáp.

| Nội dung | Kết quả thống nhất |
| :--- | :--- |
| Tài khoản AWS chính | Account ID `2124-0435-8176`, Region duy nhất `us-east-1` |
| Phân công | Thịnh phụ trách RDS, Beanstalk, Backend API, IaC; Hưng phụ trách VPC/SG, S3, SQS, Lambda, SNS, CloudWatch, Diagram & Demo |
| Quy ước Tagging | `Project=AgriSupplyChain-Phase1`, `Owner=VoVanThinh-TranNhuHung` |
| Bảo mật mạng | RDS chỉ mở cổng `3306` từ `agritrace-app-sg`; S3 bật Block Public Access |
| Quản lý Git | Không commit `.env`, `.venv`, `__pycache__`; mỗi thành viên tự commit phần việc bằng tài khoản Git cá nhân |

### 4.3. Kết quả sau khi thống nhất
Stack `agritrace-foundation` và 2 Security Groups đã được dựng đồng bộ trên cùng Account `2124-0435-8176`, sẵn sàng cho bước kết nối RDS và Elastic Beanstalk ở Tuần 2.

---

## 5. TỔNG HỢP CÔNG VIỆC VÀ MỨC HOÀN THÀNH TUẦN 1

### 5.1. Đối chiếu công việc với kế hoạch

**Võ Văn Thịnh (`24110341`)**

| STT | Nhiệm vụ | Giờ theo kế hoạch | Kết quả đầu ra | Mức hoàn thành nhiệm vụ |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Đọc tài liệu Elastic Beanstalk, RDS, VPC/SG, `LabRole` | 2.5 | Nắm rõ giới hạn Learner Lab và kiến trúc dịch vụ | Hoàn thành |
| 2 | Rà soát Git repo, `app/` và `sql/schema.sql`, kiểm tra `.gitignore` và `.env.example` | 2.5 | Bộ khung code, SQL và cấu hình Git chuẩn | Hoàn thành |
| 3 | Test `SQS -> Lambda -> S3/SNS`, chụp ảnh và lập `WORKLOG.md` | 2 | `docs/WORKLOG.md` và ảnh test CLI/Console (`07–10`) | Hoàn thành |
| 4 | Chạy thử FastAPI ở local (`/docs`), rà soát `iac/foundation.yaml` | 2 | Test Swagger UI `/docs` (`06`) và ghi chú nâng cấp Lambda | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **9** | | **Hoàn thành 100%** |

**Trần Như Hưng (`24110231`)**

| STT | Nhiệm vụ | Giờ theo kế hoạch | Kết quả đầu ra | Mức hoàn thành nhiệm vụ |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Đọc tài liệu S3, SQS, Lambda, SNS, CloudWatch | 2.5 | Nắm rõ luồng xử lý sự kiện bất đồng bộ | Hoàn thành |
| 2 | Vẽ sơ đồ kiến trúc chi tiết trên Draw.io | 2.5 | `docs/architecture.drawio` và `docs/architecture.png` | Hoàn thành |
| 3 | Chạy `iac/foundation.yaml` tạo S3, SQS, SNS, Lambda, CloudWatch Alarm | 2.5 | Stack `agritrace-foundation` `CREATE_COMPLETE`, Confirm SNS & Tags (`01, 02, 04, 05`) | Hoàn thành |
| 4 | Kiểm tra Default VPC (`us-east-1`), tạo 2 Security Groups và Tags | 2 | `agritrace-app-sg`, `agritrace-db-sg` (`03-vpc-security-groups.png`) | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **9.5** | | **Hoàn thành 100%** |

### 5.2. Thời lượng làm việc

| Thành viên | Nhiệm vụ chuyên môn | Giờ công tuần 1 | Hoàn thành nhiệm vụ trong tuần |
| :--- | :--- | :---: | :--- |
| **Võ Văn Thịnh** (`24110341`) | 04 nhiệm vụ chuyên môn | **9 giờ/tuần** | Hoàn thành 100% |
| **Trần Như Hưng** (`24110231`) | 04 nhiệm vụ chuyên môn | **9.5 giờ/tuần** | Hoàn thành 100% |

### 5.3. Danh mục file và minh chứng trên GitHub

| Sinh viên phụ trách | Sản phẩm / Minh chứng | Liên kết trực tiếp |
| :--- | :--- | :--- |
| Cả nhóm | Tài liệu tổng quan và hướng dẫn chạy | `README.md` |
| `24110341` – Võ Văn Thịnh | Mã nguồn Backend FastAPI và DB | `app/main.py`, `app/db.py`, `app/Procfile`, `app/requirements.txt` |
| `24110341` – Võ Văn Thịnh | Lược đồ cơ sở dữ liệu MySQL | `sql/schema.sql` |
| `24110341` – Võ Văn Thịnh | Cấu hình Git và biến môi trường mẫu | `.gitignore`, `.env.example` |
| `24110231` – Trần Như Hưng | Template CloudFormation nền tảng | `iac/foundation.yaml` |
| `24110231` – Trần Như Hưng | Hàm Lambda xác thực SHA-256 | `lambda/event_processor/lambda_function.py` |
| `24110231` – Trần Như Hưng | Sơ đồ kiến trúc | `docs/architecture.drawio`, `docs/architecture.png` |
| Cả nhóm | Nhật ký công việc và khai báo AI | `docs/WORKLOG.md` |
| `24110231` – Trần Như Hưng | Minh chứng LabRole, Stack, VPC/SG, S3 Tags, SNS Confirmed | `evidence/week1/01-iam-labrole.png`, `02-cloudformation-outputs.png`, `03-vpc-security-groups.png`, `04-s3-bucket-tags.png`, `05-sns-confirmed.png` |
| `24110341` – Võ Văn Thịnh | Minh chứng FastAPI local (`/docs`) và test `SQS -> Lambda -> S3/SNS` | `evidence/week1/06-fastapi-local-docs.png`, `07-sqs-send-message.png`, `08-s3-audit-log.png`, `09-cloudwatch-log.png`, `10-sns-email.png` |

---

## 6. KẾ HOẠCH TRIỂN KHAI TUẦN 2

| Võ Văn Thịnh — RDS, Elastic Beanstalk & Marketplace Core API | Trần Như Hưng — S3 Photos, Orders via SQS, QR & Lambda |
| :--- | :--- |
| Tạo **RDS MySQL** (`db.t3.micro`, gắn `agritrace-db-sg`), cập nhật & chạy `sql/schema.sql` cho các bảng `sellers`, `products`, `orders`, `seller_ratings` (**2.5 giờ**). | Hoàn thiện upload ảnh nông sản lên **S3** (Photos on S3 + Presigned URL) (**2 giờ**). |
| Hoàn thiện API đăng bán/tra cứu nông sản theo mùa (**Seasonal product listings**) và đánh giá người bán (**Seller ratings**) kết nối RDS (**3 giờ**). | Hoàn thiện API đặt hàng đẩy qua **SQS** (**Orders via SQS**) và tính năng truy xuất mã QR (**QR-code traceability**: `lot info`, `harvest date`) (**2.5 giờ**). |
| Tạo **Elastic Beanstalk** (`LabInstanceProfile`, gắn `agritrace-app-sg`), cấu hình Env Properties và deploy `app/` (**2.5 giờ**). | Cập nhật & test **Lambda** thật (`lambda_function.py`) xử lý đơn hàng từ SQS, xác thực hash SHA-256, lưu biên nhận S3 và gửi mail xác nhận **SNS** (**2.5 giờ**). |
| Stop RDS sau mỗi buổi thực hành để tối ưu chi phí. | Chụp ảnh minh chứng từng dịch vụ (`evidence/week2/`) và cập nhật báo cáo Tuần 2 (**1 giờ**). |

**Mục tiêu tuần 2:** Đưa Web App Sàn giao dịch nông sản chạy thật trên Elastic Beanstalk kết nối RDS MySQL với đủ 5 tính năng (*Seasonal listings, Photos on S3, Orders via SQS, QR traceability, Seller ratings*).

---

## 7. KHAI BÁO SỬ DỤNG AI TRONG TUẦN 1
**Công cụ:** Google Antigravity. **Model khai báo:** Gemini.  
Nhóm sử dụng AI để tham khảo cấu trúc repo, gợi ý template CloudFormation tuân thủ `LabRole`, khung code FastAPI/Lambda và rà soát checklist công việc. Nội dung đưa vào sản phẩm được đối chiếu với mã nguồn, kết quả AWS và minh chứng GitHub.

### 7.1. Trần Như Hưng (`24110231`) — Hỗ trợ khởi tạo khung repo, FastAPI và SQL Schema
- **Prompt đã dùng:** Tóm tắt yêu cầu đề tài AWS Learner Lab 4 tuần (Elastic Beanstalk, RDS, S3, SQS, Lambda, SNS) và tạo khung thư mục Git, mã nguồn FastAPI (`app/main.py`, `app/db.py`), lược đồ MySQL (`sql/schema.sql`) cùng tài liệu `README.md`.
- **Nội dung AI tạo ra:** Khung thư mục dự án, `app/main.py`, `app/db.py`, `sql/schema.sql`, `README.md`.
- **Phần sinh viên đã sửa / hoàn thiện:** Rà soát và kiểm thử cấu trúc endpoint `/lots`, `/lots/{lot_id}/events`, `/lots/{lot_id}/certificates`, đối chiếu ràng buộc Learner Lab và kiểm thử chạy local.
- **File kết quả:** `app/main.py`, `app/db.py`, `sql/schema.sql`, `README.md`.
- **Commit lưu sản phẩm:** `58d474a`.

### 7.2. Trần Như Hưng (`24110231`) — Hỗ trợ viết template CloudFormation và hàm Lambda
- **Prompt đã dùng:** Tạo template CloudFormation `iac/foundation.yaml` dựng S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm tuân thủ `LabRole` và gắn tag `Project`/`Owner`; viết mẫu hàm `lambda_function.py` xử lý SQS và giải thích chi tiết từng dòng cấu hình để kiểm tra trước khi deploy.
- **Nội dung AI tạo ra:** Template `iac/foundation.yaml` và mẫu `lambda/event_processor/lambda_function.py`.
- **Phần sinh viên đã sửa / hoàn thiện:** Cấu hình sử dụng `LabRole` có sẵn (không tạo IAM Role), gắn tags `Project`/`Owner`, triển khai stack `agritrace-foundation` thật trên `us-east-1`, xác nhận SNS và kiểm tra Outputs.
- **File kết quả:** `iac/foundation.yaml`, `lambda/event_processor/lambda_function.py`.
- **Commit lưu sản phẩm:** `58d474a`, `22bc356`.

### 7.3. Võ Văn Thịnh (`24110341`) & Trần Như Hưng (`24110231`) — Hỗ trợ chuẩn hóa `.gitignore`, `.env.example`, sơ đồ và báo cáo Tuần 1
- **Prompt đã dùng:** Tạo mẫu `.gitignore`, `.env.example`, kiểm tra sơ đồ kiến trúc Draw.io, gợi ý rà soát thiếu sót trong quá trình dựng AWS Learner Lab Tuần 1 và lập/kiểm tra bố cục báo cáo tiến độ `docs/WORKLOG.md`.
- **Nội dung AI tạo ra:** Mẫu `.gitignore`, `.env.example`, hướng dẫn rà soát thiếu sót Tuần 1 và bố cục báo cáo tiến độ.
- **Phần sinh viên đã sửa / hoàn thiện:** Hưng tự vẽ và chỉnh sơ đồ trên Draw.io, chụp ảnh minh chứng thực tế từ AWS Console (`2124-0435-8176`); Thịnh tổng hợp, đối chiếu số liệu thật và hoàn thiện cấu trúc báo cáo `docs/WORKLOG.md`.
- **File kết quả:** `.gitignore`, `.env.example`, `docs/architecture.drawio`, `docs/architecture.png`, `docs/WORKLOG.md`.
- **Commit lưu sản phẩm:** `22bc356`.

---

## 8. KẾT LUẬN
Trong Tuần 1, nhóm đã thiết kế hoàn chỉnh kiến trúc cho **Sàn giao dịch nông sản kết nối Nông dân và Người mua (Agricultural Produce Marketplace — Phase 1)** trên AWS Learner Lab (`us-east-1`), chuẩn bị sẵn bộ khung ứng dụng FastAPI, lược đồ MySQL và CloudFormation IaC, đồng thời triển khai thành công các tài nguyên nền tảng (VPC/Security Groups, S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm) với đầy đủ Tags `Project`/`Owner` trên Account chính `2124-0435-8176`.

Toàn bộ bộ ảnh minh chứng Tuần 1 (`evidence/week1/01` đến `10`) đã được hoàn thiện đầy đủ và lưu trữ trên GitHub. Ở Tuần 2, nhóm sẽ tiến hành dựng RDS MySQL, cập nhật các API Marketplace (*Seasonal listings, Photos S3, Orders via SQS, QR traceability, Seller ratings*) và triển khai ứng dụng lên Elastic Beanstalk.

**Link GitHub tổng dự án:** https://github.com/TranNhuHung-code/agri-supply-chain-aws
