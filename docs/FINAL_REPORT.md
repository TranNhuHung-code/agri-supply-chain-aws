<div align="center">

# BÁO CÁO TỔNG KẾT ĐỒ ÁN PHASE 1

**MÔN HỌC: ĐIỆN TOÁN ĐÁM MÂY (ĐỢT 2 — HK1 2026–2027)**  
**ĐỀ TÀI: SÀN GIAO DỊCH NÔNG SẢN KẾT NỐI NÔNG DÂN VÀ NGƯỜI MUA**  
*(Agricultural Produce Marketplace Connecting Farmers and Buyers — Group: Domain Apps)*

**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Định hướng chuyên đề lớn:** Transparent Agricultural Supply Chain  
**Môi trường triển khai:** AWS Learner Lab — Region `us-east-1` (Account ID: `2124-0435-8176`)  
*TP. Hồ Chí Minh, tháng 12 năm 2026*

</div>

| MSSV | Họ và tên | Vai trò chính trong Phase 1 | Tổng giờ công (4 tuần) |
| :--- | :--- | :--- | :---: |
| `24110341` | **Võ Văn Thịnh** | Amazon RDS MySQL, AWS Elastic Beanstalk, Core Marketplace API (`/sellers`, `/products`, `/ratings`), Security Audit, Automation Scripts (`deploy_eb.ps1`, `e2e_test.py`) & Kiểm thử tổng thể cuối kỳ | 35.5 giờ |
| `24110231` | **Trần Như Hưng** | CloudFormation IaC (`foundation.yaml`, `monitoring.yaml`), S3 Photos + Presigned URL, SQS/Lambda/SNS, QR Traceability & Giao diện `/ui`, CloudWatch Monitoring, Video Demo, Resource Cleanup & Báo cáo | 36.5 giờ |

---

## 1. TỔNG QUAN ĐỀ TÀI VÀ YÊU CẦU HỆ THỐNG

### 1.1. Bối cảnh và mục tiêu Phase 1
Chuỗi cung ứng nông sản truyền thống thường thiếu kênh kết nối trực tiếp theo mùa vụ giữa nông dân/hợp tác xã với người mua, đồng thời người tiêu dùng khó kiểm chứng nguồn gốc lô hàng (nông trại, ngày thu hoạch, hành trình bảo quản). Trong khuôn khổ 4 tuần của học phần Điện toán Đám mây (Phase 1), nhóm xây dựng và triển khai hoàn chỉnh nguyên mẫu **Sàn giao dịch nông sản kết nối Nông dân và Người mua** chạy thật trên **AWS Learner Lab** với 5 nhóm tính năng cốt lõi:
1. **Seasonal Product Listings:** Quản lý người bán (`sellers`) và đăng bán/lọc nông sản theo mùa (`products?season=...`).
2. **Photos on S3:** Lưu ảnh nông sản và chứng từ trên Amazon S3 riêng tư (`Block Public Access` ON) và cấp quyền xem an toàn qua **Presigned URL**.
3. **Orders via SQS:** Đặt hàng trực tuyến ghi nhận đơn vào RDS (trừ tồn kho `stock_kg` nguyên tử), đồng thời đẩy sự kiện `ORDER_CREATED` vào SQS để AWS Lambda xử lý bất đồng bộ, lưu biên nhận JSON lên S3 và gửi email thông báo qua SNS.
4. **QR-Code Traceability:** Sinh mã QR dẫn tới trang `/trace/{lot_id}` hiển thị thông tin lô (`lot info`), ngày thu hoạch (`harvest_date`), ảnh S3, hành trình chuỗi cung ứng và trạng thái kiểm tra toàn vẹn chuỗi băm **SHA-256** (`CHAIN_OK`).
5. **Seller Ratings:** Cho phép người mua đánh giá điểm 1–5 sao, nhận xét và tự động tính điểm trung bình (`avg_score`) của từng người bán.

### 1.2. Tuân thủ ràng buộc AWS Learner Lab
| Ràng buộc đề bài | Thực hiện thực tế của nhóm | Trạng thái |
| :--- | :--- | :---: |
| Chỉ dùng `us-east-1` / `us-west-2` | Toàn bộ tài nguyên triển khai duy nhất tại `us-east-1` (N. Virginia) | Đạt |
| Chỉ dùng `LabRole` / `LabInstanceProfile`, không tạo IAM User/Role | Lambda dùng `LabRole`, Elastic Beanstalk dùng `LabInstanceProfile`, 0 IAM User/Role tự tạo | Đạt |
| EC2 `nano`–`large`, <= 9 instance, <= 32 vCPU, EBS <= 100 GB | 1 EC2 `t3.micro` (EB) + 1 RDS `db.t3.micro`, EBS `gp2`/`gp3` <= 20 GB | Đạt |
| Gắn Tag `Project` và `Owner` | Gắn đồng bộ `Project=AgriSupplyChain-Phase1`, `Owner=VoVanThinh-TranNhuHung` | Đạt |
| Dừng/xóa tài nguyên sau phiên & báo cáo chi phí cuối đợt | Stop RDS sau mỗi buổi kiểm thử, cleanup cuối đợt & báo cáo `Used $` | Đạt |

---

## 2. KIẾN TRÚC HỆ THỐNG VÀ TRIỂN KHAI TRÊN AWS

### 2.1. Sơ đồ kiến trúc
Sơ đồ kiến trúc hệ thống được lưu tại [`docs/architecture.png`](architecture.png) (file nguồn [`docs/architecture.drawio`](architecture.drawio)).

![Sơ đồ kiến trúc hệ thống](architecture.png)

### 2.2. Danh mục dịch vụ AWS đã triển khai thật (Account `2124-0435-8176`, `us-east-1`)

| Dịch vụ AWS | Tên / ID tài nguyên thực tế | Cấu hình & Vai trò | IaC / Công cụ tạo |
| :--- | :--- | :--- | :--- |
| **VPC & Security Groups** | `vpc-06026408b78336e74` (`172.31.0.0/16`), `agritrace-app-sg` (`sg-0e79a40637607e2b4`), `agritrace-db-sg` (`sg-01097cbfb11983563`) | Tách lớp ứng dụng (TCP `80`) và lớp dữ liệu (TCP `3306` chỉ từ `agritrace-app-sg`) | AWS Console + CLI Audit |
| **AWS Elastic Beanstalk** | App `agritrace-api`, Env `agritrace-api-env` (`e-babbf3rkqg`), `v3` -> `v7` (`Health: Green`) | Python 3.11 (AL2023), chạy FastAPI + Gunicorn/Uvicorn tại `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com` *(đã Terminate sau khi quay Demo)* | AWS CLI + `scripts/deploy_eb.ps1` |
| **Amazon RDS (MySQL)** | `agritrace-db` (`db.t3.micro`), endpoint `agritrace-db.cm0f1rkjy6o7.us-east-1.rds.amazonaws.com` | Cơ sở dữ liệu `agritrace` gồm 7 bảng (`sellers`, `products`, `orders`, `seller_ratings`, `lots`, `supply_chain_events`, `certificates`) *(đã Delete sau khi quay Demo)* | AWS CLI + `sql/schema.sql` |
| **Amazon S3** | `agritrace-docs-24110341-24110231-us-east-1` | Block Public Access ON, Versioning Enabled; lưu ảnh (`products/`), biên nhận (`orders/`), audit log (`audit-logs/`), gói deploy (`deployments/`) | `iac/foundation.yaml` |
| **Amazon SQS** | `agritrace-events-queue` & DLQ `agritrace-events-dlq` | `VisibilityTimeout=60s`, `maxReceiveCount=3`, kết nối Event Source Mapping tới Lambda | `iac/foundation.yaml` |
| **AWS Lambda** | `agritrace-event-processor` (`python3.12`, `LabRole`) | Xử lý `ORDER_CREATED` và `LOT_EVENT` (`verify_event_hash` SHA-256), lưu JSON S3, gửi thông báo SNS | `iac/foundation.yaml` & `lambda_function.py` |
| **Amazon SNS** | `agritrace-alerts-topic` | Email Subscription Confirmed (`24110231@student.hcmute.edu.vn`), nhận thông báo đơn hàng, cảnh báo sai hash & CloudWatch Alarms | `iac/foundation.yaml` |
| **Amazon CloudWatch** | Dashboard `AgriMarketplace-Monitoring` + 3 Alarms (`agritrace-lambda-errors-alarm`, `agritrace-dlq-messages-alarm`, `agritrace-rds-cpu-alarm`) | Giám sát tập trung Lambda, SQS/DLQ, RDS, Elastic Beanstalk và cảnh báo sự cố qua SNS | `iac/foundation.yaml` + `iac/monitoring.yaml` |

### 2.3. Thiết kế cơ sở dữ liệu và API
- **Lược đồ cơ sở dữ liệu ([`sql/schema.sql`](../sql/schema.sql)):** 7 bảng có khóa ngoại ràng buộc toàn vẹn:
  - Tầng Marketplace: `sellers`, `products` (gắn `seller_id`, `lot_id`, `season`, `photo_s3_key`, `stock_kg`), `orders` (gắn `product_id`, `sqs_message_id`), `seller_ratings` (`CHECK (score BETWEEN 1 AND 5)`).
  - Tầng Truy xuất & Chống giả mạo: `lots` (chứa `harvest_date`, `origin_region`, `current_stage`), `supply_chain_events` (chứa cặp `prev_hash CHAR(64)` và `event_hash CHAR(64)`), `certificates`.
- **Tổ chức Backend tách module:** `app/main.py` gắn 2 router độc lập (`app/routers/marketplace.py` và `app/routers/orders_qr.py`) cùng module dùng chung `app/aws_helpers.py` và `app/db.py`, kèm giao diện Web Demo tương tác `/ui` đủ 5 tính năng.

---

## 3. BẢO MẬT, GIÁM SÁT VÀ TỰ ĐỘNG HÓA (SECURITY, MONITORING & IaC)

### 3.1. Các biện pháp bảo mật đã kiểm chứng thực tế
1. **Cách ly mạng lớp cơ sở dữ liệu:** Kết quả kiểm tra Security Group (`evidence/week-3/06a`–`06e`) xác nhận `agritrace-db-sg` (`sg-01097cbfb11983563`) chỉ cho phép TCP `3306` từ `sg-0e79a40637607e2b4` (`agritrace-app-sg`), `IpRanges: []` (không mở `0.0.0.0/0`). Do đó dù `PubliclyAccessible: true` được bật từ bước nạp schema Tuần 2, kết nối trực tiếp từ Internet vào cổng MySQL vẫn bị chặn hoàn toàn ở tầng Security Group.
2. **Bảo vệ dữ liệu S3 bằng Block Public Access + Presigned URL:** Truy cập trực tiếp Object URL ảnh trên S3 bị chặn và trả XML **`403 AccessDenied`** (`evidence/week-3/04-s3-block-public-access-denied.png`), trong khi truy cập thông qua Presigned URL tạm thời (`ExpiresIn=3600`) trả `HTTP 200` hiển thị ảnh bình thường trên `/ui`.
3. **Bảo vệ bí mật & toàn vẹn dữ liệu:** Không có file `.env`, mật khẩu DB hay khóa AWS nào tồn tại trong toàn bộ lịch sử Git (`.gitignore` chặn `.env`, `.venv`, `__pycache__`). Chuỗi băm SHA-256 trên `supply_chain_events` được Lambda kiểm tra lại; khi gửi tin nhắn giả lập sai hash (`TAMPER_TEST`), hệ thống lập tức gửi cảnh báo **`HASH_MISMATCH_ALERT`** qua SNS (`evidence/week-3/05-sns-hash-mismatch-alert.png`).

### 3.2. Giám sát tập trung CloudWatch
- Stack CloudFormation `agritrace-monitoring` ([`iac/monitoring.yaml`](../iac/monitoring.yaml)) đạt `CREATE_COMPLETE` lúc `13:20:07 UTC+0700` ngày `24/12/2026` (`evidence/week-3/01-cfn-monitoring-stack.png`).
- **Dashboard `AgriMarketplace-Monitoring`** hiển thị dữ liệu thực tế trên cả 4 widget (Lambda `Invocations/Errors/Duration`, SQS & DLQ, RDS `CPUUtilization/DatabaseConnections`, Elastic Beanstalk `EnvironmentHealth/Requests`) (`evidence/week-3/02-cloudwatch-dashboard.png`). Nhờ chính biểu đồ RDS trên Dashboard này, nhóm đã phát hiện kịp thời sự kiện AWS tự động bật lại RDS sau 7 ngày Stop để chủ động tắt bảo toàn ngân sách.
- **3 Alarms hoạt động đồng bộ (`Actions enabled` → SNS):** `agritrace-lambda-errors-alarm`, `agritrace-dlq-messages-alarm` (`OK`), `agritrace-rds-cpu-alarm` (`OK`) (`evidence/week-3/03-cloudwatch-alarms.png`).

### 3.3. Infrastructure as Code (IaC) & Automation Scripts
- [`iac/foundation.yaml`](../iac/foundation.yaml): Đã đồng bộ code Lambda mới (`ORDER_CREATED` + `verify_event_hash`, tối ưu `3200` ký tự dưới giới hạn `4096` ký tự của CloudFormation `ZipFile`).
- [`iac/monitoring.yaml`](../iac/monitoring.yaml): Định nghĩa tái sử dụng toàn bộ CloudWatch Dashboard và Alarms cho Phase 2–3.
- [`scripts/deploy_eb.ps1`](../scripts/deploy_eb.ps1): Tự động nén `app/` theo chuẩn đường dẫn Linux `/`, loại bỏ `.pyc`, tải lên S3 và deploy phiên bản mới lên Elastic Beanstalk.
- [`scripts/e2e_test.py`](../scripts/e2e_test.py): Kịch bản kiểm thử tự động 11 bước End-to-End không cần phụ thuộc thư viện ngoài.

---

## 4. KẾT QUẢ KIỂM THỬ TỔNG THỂ (TESTING RESULTS)

### 4.1. Kiểm thử tích hợp End-to-End trực tiếp trên Elastic Beanstalk
Chạy `python scripts/e2e_test.py` trực tiếp lên `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com` đạt **`ALL 11/11 E2E CHECKS PASSED`** (`evidence/week-3/08-e2e-test-eb-pass.png`):

| STT | Kịch bản kiểm thử | Kết quả thực tế |
| :---: | :--- | :--- |
| 1 | `GET /health` | `PASS` — `db_configured`, `s3_configured`, `sqs_configured` đều `true` |
| 2 | `POST /sellers` | `PASS` — Tạo `seller_id=3` |
| 3 | `POST /lots` | `PASS` — Tạo `lot_id=LOT-E2E-6378BF` |
| 4 | `POST /products` | `PASS` — Tạo `product_id=3` mùa `Winter-Spring` |
| 5 | `GET /products?season=Winter-Spring` | `PASS` — Lọc theo mùa vụ trả `count=3` |
| 6 | `POST /photos/upload` + Presigned URL | `PASS` — Upload `products/3/1a39078b_e2e_6378BF.png`, tải Presigned URL `HTTP 200` |
| 7 | `POST /lots/{lot_id}/events` (SHA-256 + SQS) | `PASS` — Ghi 2 sự kiện nối chuỗi băm (`last_hash=17ef843700d0bee2...`) |
| 8 | `POST /orders` + trừ tồn kho RDS | `PASS` — Tạo `ORD-20261224-EDEF85`, tồn kho giảm còn `45.0kg`, đẩy SQS |
| 9 | `GET /orders/{order_id}` (Lambda -> S3 receipt) | `PASS` — Lambda xử lý SQS tạo `s3_receipts=1` |
| 10 | `GET /lots/{lot_id}/qr` & `/trace/{lot_id}` | `PASS` — `qr=200`, `trace=200`, xác thực chuỗi băm `CHAIN_OK=True` |
| 11 | `POST` & `GET /sellers/{seller_id}/ratings` | `PASS` — Chấm điểm và tính trung bình `avg_score=5.0` (`total=1`) |

### 4.2. Kiểm thử tổng thể cuối kỳ trên phiên bản `v7` & Video Demo Tuần 4
- **Khắc phục & nâng cấp cuối đợt:** Bổ sung thư viện `cryptography` vào `app/requirements.txt` để xử lý dứt điểm lỗi xác thực `caching_sha2_password` khi RDS MySQL khởi động lại, đồng thời nâng cấp giao diện `/ui` và `/trace/{lot_id}` sang tiếng Việt có dấu trực quan (triển khai Elastic Beanstalk phiên bản **`v7`**, `Status: Ready`, `Health: Green`, Trigger SQS `Enabled` — `evidence/week-4/02-eb-rds-final-healthy.png`).
- **Kiểm thử hồi quy tổng thể (Overall E2E Test) trên `v7`:** Chạy lại `python scripts/e2e_test.py` trực tiếp lên URL Elastic Beanstalk đạt **`ALL 11/11 E2E CHECKS PASSED`** (`seller_id=5`, `lot_id=LOT-E2E-BF1812`, `product_id=4`, `order_id=ORD-20261231-1E5492`, `new_stock=45.0kg`, `s3_receipts=1`, `CHAIN_OK=True`, `avg_score=5.0` — `evidence/week-4/01-e2e-final-pass.png`).
- **Video Demo (<= 10 phút):** [VideoDemo.mp4 — Google Drive](https://drive.google.com/file/d/17kU9JmSZCmfmeMDvyeh5XUyJ1nSEknjv/view?usp=sharing)
- **Minh chứng giao diện & QR trên URL EB thật:** `evidence/week-4/03-eb-ui-5-features.png` và `evidence/week-4/04-eb-qr-traceability.png`.

---

## 5. BÁO CÁO CHI PHÍ CUỐI ĐỢT, TỐI ƯU CHI PHÍ VÀ DỌN DẸP TÀI NGUYÊN

### 5.1. Tổng hợp chi phí cuối đợt (AWS Learner Lab Budget)
- **Ngân sách được cấp (AWS Learner Lab):** `$50.00`
- **Tổng chi phí thực tế cuối đợt (`Used $`):** **`$14.90`** *(ghi nhận lúc `07:10` ngày `01/01/2027` ngay sau khi hoàn tất quay Video Demo — minh chứng: `evidence/week-4/05-final-cost-budget.png`)*
- **Tỷ lệ sử dụng ngân sách:** **`29.8%`** (còn dư `$35.10`, an toàn tuyệt đối trong hạn mức).
- **Phân tích nguyên nhân phát sinh chính:** Chi phí tập trung ở 2 dịch vụ tính theo giờ chạy là **Amazon RDS (`db.t3.micro` + 20 GB EBS)** (có 1 đợt AWS tự khởi động lại sau đủ 7 ngày Stop) và **Elastic Beanstalk EC2 (`t3.micro` + Elastic IP)** (có giai đoạn Auto Scaling tự thay thế instance khi phiên Lab kết thúc). Các dịch vụ Serverless (S3, SQS, Lambda, SNS, CloudWatch) hầu như không phát sinh chi phí đáng kể.

### 5.2. Các biện pháp tối ưu chi phí đã áp dụng
1. **Chọn cấu hình tối ưu trong giới hạn miễn phí/thấp:** Dùng `db.t3.micro` cho RDS MySQL và `t3.micro` cho Elastic Beanstalk, dung lượng ổ đĩa tối thiểu (`<= 20 GB`).
2. **Kiến trúc không NAT Gateway:** Đặt `agritrace-event-processor` Lambda ngoài VPC để giao tiếp trực tiếp với S3, SQS, SNS, tiết kiệm chi phí giờ chạy cố định của NAT Gateway (`~$0.045/giờ` + phí xử lý dữ liệu).
3. **Tận dụng Serverless trả tiền theo lượt dùng:** S3, SQS, Lambda và SNS gần như tốn `$0` khi không có tải.
4. **Kỷ luật dừng và xóa tài nguyên sau kiểm thử/demo:** Chủ động Stop RDS (`agritrace-db`) cuối mỗi buổi test (`evidence/week-3/09-rds-stopped-week3.png`), dùng CloudWatch Dashboard phát hiện sớm RDS tự bật sau 7 ngày, và thực hiện xóa hoàn toàn các tài nguyên tính phí theo giờ ngay sau khi quay xong Video Demo.

### 5.3. Kết quả dọn dẹp tài nguyên (Resource Cleanup)
Ngay sau khi hoàn tất quay và kiểm tra Video Demo sáng `01/01/2027`, nhóm đã thực hiện dọn dẹp toàn bộ tài nguyên phát sinh chi phí chạy ngầm:

| Tài nguyên AWS | Hành động Cleanup | Trạng thái xác nhận | Minh chứng |
| :--- | :--- | :--- | :--- |
| **Elastic Beanstalk (`agritrace-api-env`)** | `Terminate environment` (xóa luôn EC2 & Elastic IP) | `Environment successfully terminated.` (`07:16` ngày `01/01/2027`) | `evidence/week-4/06-cleanup-eb-terminated.png` |
| **Amazon RDS (`agritrace-db`)** | `Delete DB instance` (bỏ `Create final snapshot`, xóa automated backups) | `Successfully deleted DB instance agritrace-db` (`07:18` ngày `01/01/2027`) | `evidence/week-4/07-cleanup-rds-ec2.png` |
| **Tài nguyên Serverless (S3, SQS, Lambda, SNS, CloudWatch)** | Giữ nguyên 2 stack `agritrace-foundation` & `agritrace-monitoring` | Chi phí nền `~$0/ngày`, sẵn sàng tái sử dụng cho Phase 2–3 | Đã lưu toàn bộ IaC tại `iac/` |

---

## 6. KHAI BÁO SỬ DỤNG AI TỔNG HỢP (TUẦN 1 – TUẦN 4)
- **Công cụ sử dụng:** Google Antigravity (`Gemini`).
- **Phạm vi hỗ trợ của AI:** Tham khảo cấu trúc thư mục repo, gợi ý mã nguồn khung FastAPI/routers, hàm Lambda xử lý đa loại sự kiện, template CloudFormation (`iac/foundation.yaml`, `iac/monitoring.yaml`), script tự động hóa (`deploy_eb.ps1`, `e2e_test.py`) và rà soát bố cục báo cáo/worklog.
- **Phần sinh viên tự thực hiện và chịu trách nhiệm:** Thiết kế và vẽ sơ đồ kiến trúc Draw.io, tự triển khai và vận hành toàn bộ tài nguyên thật trên AWS Learner Lab (`2124-0435-8176`), xử lý các vấn đề thực tế phát sinh (Trigger SQS tự chuyển `Disabled` sau `End Lab`, chọn thư viện `segno`, khắc phục giới hạn `4096` ký tự `ZipFile`, cấu hình Security Groups, xử lý RDS tự bật sau 7 ngày), chạy kiểm thử E2E thật, quay Video Demo và nắm vững từng dòng cấu hình/mã nguồn để trả lời vấn đáp.
- **Chi tiết từng prompt và commit theo tuần:** Xem Mục 7 trong [`docs/WORKLOG.md`](WORKLOG.md), [`docs/WORKLOG_WEEK2.md`](WORKLOG_WEEK2.md), [`docs/WORKLOG_WEEK3.md`](WORKLOG_WEEK3.md) và [`docs/WORKLOG_WEEK4.md`](WORKLOG_WEEK4.md).

---

## 7. ĐỊNH HƯỚNG MỞ RỘNG CHUYÊN ĐỀ LỚN (TRANSPARENT AGRICULTURAL SUPPLY CHAIN)

Toàn bộ hạ tầng IaC (`iac/foundation.yaml`, `iac/monitoring.yaml`), lược đồ cơ sở dữ liệu (`sql/schema.sql`) và bộ API/Lambda của Phase 1 được thiết kế mô-đun hóa để tái sử dụng trực tiếp cho các giai đoạn tiếp theo trong cùng ràng buộc AWS Learner Lab:

### 7.1. Phase 2 — Tích hợp dữ liệu IoT nông trại gắn vào từng lô hàng
- Mở rộng thêm nguồn dữ liệu từ cảm biến nông trại/kho lạnh (nhiệt độ, độ ẩm, tọa độ GPS) gửi sự kiện định kỳ (`event_type = "IOT_TELEMETRY"`) vào cùng kiến trúc hàng đợi **SQS → Lambda → S3/RDS**.
- Bổ sung bảng `lot_iot_readings` liên kết khóa ngoại tới `lots(lot_id)` để hiển thị biểu đồ nhiệt độ bảo quản trực tiếp trên trang QR `/trace/{lot_id}`, tự động kích hoạt cảnh báo **SNS** nếu nhiệt độ vượt ngưỡng an toàn.

### 7.2. Phase 3 — Dự báo giá và nhu cầu nông sản theo mùa vụ
- Thiết lập pipeline định kỳ trích xuất dữ liệu giao dịch (`orders`, `products`, `lots`) từ RDS sang vùng lưu trữ phân tích trên **S3** theo cấu trúc phân vùng mùa vụ.
- Huấn luyện mô hình dự báo chuỗi thời gian (Time-series Forecasting) cho giá bán và nhu cầu tiêu thụ từng loại nông sản theo mùa (`season`, `origin_region`), cung cấp endpoint gợi ý giá/sản lượng cho nông dân khi đăng bán.

### 7.3. Hướng nghiên cứu (Research) — Mô hình truy xuất nguồn gốc chống giả mạo
- **Câu hỏi nghiên cứu (Research Question):** *Mô hình chuỗi băm nhẹ (Off-chain SHA-256 Hash-Chain kết hợp RDS + S3 Versioning Audit Log) như kiến trúc Phase 1 có đạt được sự cân bằng tối ưu hơn về độ trễ xác thực, thông lượng ghi nhận và chi phí vận hành trên AWS so với mô hình sổ cái bất biến/Blockchain (như Hyperledger Fabric hoặc Merkle-anchored ledger) cho chuỗi cung ứng nông sản quy mô vừa và nhỏ hay không?*
- **Phương pháp thực nghiệm:** Xây dựng bộ benchmark tạo tải sự kiện chuỗi cung ứng ở nhiều mức (10, 50, 200 sự kiện/phút) kèm các kịch bản giả lập tấn công sửa đổi/chèn/xóa bản ghi tại tầng CSDL.
- **Chỉ số đo đạc trên AWS:** Đo độ trễ đầu-cuối (End-to-End Latency qua CloudWatch Logs), thông lượng xử lý SQS–Lambda, tỷ lệ phát hiện giả mạo (Detection Rate), và chi phí ước tính trên mỗi 100.000 sự kiện truy xuất giữa 2 phương án kiến trúc.

---

## 8. KẾT LUẬN
Qua 4 tuần thực hiện, nhóm đã xây dựng và vận hành thành công phiên bản **Phase 1 — Agricultural Produce Marketplace Connecting Farmers and Buyers** trên AWS Learner Lab (`us-east-1`), đáp ứng đầy đủ 6 dịch vụ AWS bắt buộc, 5 tính năng Marketplace & QR Traceability, bảo mật nhiều lớp, giám sát CloudWatch bằng IaC và kiểm thử tự động `11/11` bước End-to-End. Hệ thống tạo nền tảng kỹ thuật vững chắc để mở rộng sang Phase 2 (IoT), Phase 3 (Dự báo mùa vụ) và nghiên cứu mô hình truy xuất chống giả mạo trong giai đoạn chuyên đề tiếp theo.

**Repository GitHub:** https://github.com/TranNhuHung-code/agri-supply-chain-aws
