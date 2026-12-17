<div align="center">

# BÁO CÁO TIẾN ĐỘ TUẦN 2

**ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY**  
**SÀN GIAO DỊCH NÔNG SẢN KẾT NỐI NÔNG DÂN VÀ NGƯỜI MUA**  
*(Agricultural Produce Marketplace Connecting Farmers and Buyers)*

**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Nhóm đề tài:** Domain Apps  
**Môi trường triển khai:** AWS Learner Lab — `us-east-1`  
**Giai đoạn báo cáo:** Tuần 2 — Triển khai Core Features trên AWS & Kiểm thử từng thành phần  
*TP. Hồ Chí Minh, tháng 12 năm 2026*

</div>

| Mã số sinh viên | Họ và tên | Phụ trách chính |
| :--- | :--- | :--- |
| `24110341` | **Võ Văn Thịnh** | RDS MySQL, Elastic Beanstalk, Core Marketplace API (`/sellers`, `/products`, `/ratings`) |
| `24110231` | **Trần Như Hưng** | Lambda xử lý đơn hàng, S3 Photos (Presigned URL), Orders via SQS, QR Traceability & Báo cáo |

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 2

### 1.1. Mục tiêu tuần 2
Hoàn thiện và đưa lên chạy thật các tính năng cốt lõi của **Sàn giao dịch nông sản kết nối Nông dân và Người mua — Agricultural Produce Marketplace (Phase 1)** trên AWS Learner Lab (`us-east-1`), bảo đảm đủ 5 chức năng trọng tâm theo yêu cầu đề tài:
1. **Seasonal product listings:** Quản lý người bán và đăng bán/lọc nông sản theo mùa trên Amazon RDS MySQL.
2. **Photos on S3:** Upload ảnh nông sản lên bucket riêng tư S3 và hiển thị an toàn qua Presigned URL.
3. **Orders via SQS:** Đặt hàng bất đồng bộ đẩy sự kiện `ORDER_CREATED` vào SQS để AWS Lambda xử lý, lưu biên nhận trên S3 và gửi email thông báo qua SNS.
4. **QR-code traceability:** Sinh mã QR trỏ đến trang truy xuất nguồn gốc lô hàng (`lot info`, `harvest date`, lịch sử chặng và trạng thái chuỗi băm SHA-256).
5. **Seller ratings:** Gửi và tổng hợp điểm đánh giá người bán.

### 1.2. Công việc trọng tâm trong tuần
- **Võ Văn Thịnh (`24110341`):** Tạo và cấu hình Amazon RDS MySQL (`agritrace-db`, `db.t3.micro`, gắn `agritrace-db-sg`), nạp `sql/schema.sql` tạo đủ 7 bảng dữ liệu và bản ghi mẫu; phát triển router `app/routers/marketplace.py` (`/sellers`, `/products`, `/sellers/{id}/ratings`); triển khai ứng dụng FastAPI lên AWS Elastic Beanstalk (`agritrace-api` / `agritrace-api-env`, phiên bản `v2`, Health `Green`), kiểm thử `/health` và `/docs` trên URL public; quản lý chi phí bằng cách Stop RDS sau buổi thực hành.
- **Trần Như Hưng (`24110231`):** Mở rộng `sql/schema.sql` bổ sung 4 bảng Marketplace; nâng cấp và triển khai hàm AWS Lambda `agritrace-event-processor` xử lý đồng thời sự kiện đơn hàng (`ORDER_CREATED`) và sự kiện chuỗi cung ứng (`verify_event_hash`); xây dựng `app/aws_helpers.py` và router `app/routers/orders_qr.py` cho S3 Photos + Presigned URL, Orders via SQS, QR Traceability (`/lots/{lot_id}/qr`, `/trace/{lot_id}`) và trang Demo UI (`/ui`); kiểm thử thực tế với S3, SQS, Lambda, CloudWatch Logs, SNS Email và tổng hợp báo cáo Tuần 2 (`docs/WORKLOG_WEEK2.md`).
- **Phạm vi tuần 2:** Nhóm đã triển khai xong từng thành phần cốt lõi trên AWS Learner Lab (RDS MySQL, Elastic Beanstalk, S3 Photos, SQS, Lambda nâng cấp, SNS) và kiểm thử thành công từng thành phần riêng lẻ cũng như kết nối dịch vụ (`/health` báo `db_configured`, `s3_configured`, `sqs_configured` đều `true`). Kiểm thử tích hợp toàn luồng End-to-End trực tiếp trên URL Elastic Beanstalk, tối ưu bảo mật, giám sát CloudWatch Dashboard và chuẩn hóa IaC sẽ được thực hiện ở Tuần 3.

---

## 2. KẾT QUẢ THỰC HIỆN — VÕ VĂN THỊNH
**Vai trò:** Hạ tầng RDS MySQL, Elastic Beanstalk & Core Marketplace API.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 2.1. Nhiệm vụ 1 — Dựng Amazon RDS MySQL và khởi tạo lược đồ cơ sở dữ liệu (2.5 giờ)
Sử dụng AWS CLI trên CloudShell với Temporary AWS Credentials trỏ về Account chính `2124-0435-8176` (`us-east-1`) để tạo RDS MySQL và chạy `sql/schema.sql` nạp bảng + dữ liệu mẫu.

| Thành phần | Giá trị thực tế trên AWS | Ghi chú kiểm chứng |
| :--- | :--- | :--- |
| DB Instance ID | `agritrace-db` | Trạng thái `available` |
| Instance Class | `db.t3.micro` | Tuân thủ giới hạn Learner Lab |
| Endpoint | `agritrace-db.cm0f1rkjy6o7.us-east-1.rds.amazonaws.com` | Nằm trong Default VPC `us-east-1` |
| Security Group | `sg-01097cbfb11983563` (`agritrace-db-sg`) | Chỉ mở cổng `3306` theo quy ước bảo mật |
| Tags | `Project=AgriSupplyChain-Phase1`, `Owner=VoVanThinh-TranNhuHung` | Đúng quy định gắn tag |
| Bảng dữ liệu | `certificates`, `lots`, `orders`, `products`, `seller_ratings`, `sellers`, `supply_chain_events` | Đủ 7/7 bảng + bản ghi mẫu `LOT-2026-001` (`Xoai Cat Hoa Loc`) |

- **Commit lưu sản phẩm:** `00b8b11`.
- **Minh chứng GitHub:** `evidence/week2/10-rds-cli-create-describe.png`, `evidence/week2/11-rds-schema-tables.png`

### 2.2. Nhiệm vụ 2 — Phát triển API Sellers, Seasonal Listings và Seller Ratings (3 giờ)
- **Sản phẩm:** `app/routers/marketplace.py`, cập nhật `app/main.py` gắn `marketplace_router`.
- Triển khai đầy đủ các endpoint kết nối MySQL RDS:
  - **Sellers:** `POST /sellers`, `GET /sellers` (lọc theo `region`, tính tự động `rating_count` và `avg_score`), `GET /sellers/{seller_id}` (kèm danh sách sản phẩm của nông trại).
  - **Seasonal product listings:** `POST /products` (kiểm tra tồn tại `seller_id` và `lot_id`), `GET /products` (lọc theo `season`, `category`, `seller_id`, `only_active` và tự sinh `photo_url` từ S3 Presigned URL), `GET /products/{product_id}`.
  - **Seller ratings:** `POST /sellers/{seller_id}/ratings` (ràng buộc `score` từ `1` đến `5`), `GET /sellers/{seller_id}/ratings` (trả tổng số đánh giá và điểm trung bình `avg_score`).
- **Commit lưu sản phẩm:** `d545828`.

### 2.3. Nhiệm vụ 3 — Tạo và triển khai ứng dụng lên AWS Elastic Beanstalk (2.5 giờ)
Đóng gói và triển khai thư mục `app/` lên môi trường Python trên AWS Elastic Beanstalk (Account `2124-0435-8176`, `us-east-1`), cấu hình đầy đủ Environment Properties kết nối RDS, S3 và SQS.

| Thành phần | Giá trị thực tế trên AWS | Ghi chú kiểm chứng |
| :--- | :--- | :--- |
| Application Name | `agritrace-api` | Ứng dụng Elastic Beanstalk chính |
| Environment Name | `agritrace-api-env` | Triển khai phiên bản `v1` -> `v2` |
| Status / Health | `Ready` / `Green` | Môi trường hoạt động ổn định |
| Public URL (CNAME) | `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com` | Truy cập công khai được `/docs` và `/health` |
| Kết quả `/health` | `{"status":"ok","region":"us-east-1","db_configured":true,"s3_configured":true,"sqs_configured":true}` | Xác nhận cấu hình đủ RDS, S3 và SQS |

- **Commit lưu sản phẩm:** `19932d7`.
- **Minh chứng GitHub:** `evidence/week2/12-eb-cli-deploy-health.png`, `evidence/week2/13-eb-public-docs.png`, `evidence/week2/14-eb-public-health.png`

### 2.4. Nhiệm vụ 4 — Kiểm thử public endpoint và tối ưu chi phí (1 giờ)
- Truy cập trực tiếp URL công khai của Elastic Beanstalk kiểm tra `/health` (`db_configured: true`, `s3_configured: true`, `sqs_configured: true`) và `/docs` (hiển thị đầy đủ cả 2 nhóm router `S3 Photos, Orders SQS & QR Traceability` và `Marketplace: Sellers, Seasonal Products & Ratings`).
- Thực hiện dừng RDS sau buổi triển khai để tiết kiệm ngân sách AWS Learner Lab.

---

## 3. KẾT QUẢ THỰC HIỆN — TRẦN NHƯ HƯNG
**Vai trò:** Lambda xử lý sự kiện, S3 Photos, Orders via SQS, QR Traceability, Demo UI & Báo cáo.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 3.1. Nhiệm vụ 1 — Nâng cấp và kiểm thử AWS Lambda `agritrace-event-processor` (2.5 giờ)
- **Sản phẩm:** `lambda/event_processor/lambda_function.py` (đồng bộ và bấm **Deploy** lên `index.py` của hàm `agritrace-event-processor` trên AWS Console).
- Kiểm tra và kích hoạt lại Trigger `SQS: agritrace-events-queue` về trạng thái `Enabled` sau khi bật phiên Learner Lab mới.
- Phân nhánh xử lý trong `lambda_handler` theo `event_type`:
  - `process_order_event`: Xử lý tin nhắn `ORDER_CREATED` từ SQS, ghi log JSON `"Processed marketplace order"` ra CloudWatch Logs, lưu biên nhận JSON lên S3 tại `orders/{order_id}/{message_id}.json` (`order_status: "PROCESSED"`), và gửi email thông báo qua SNS `agritrace-alerts-topic`.
  - `process_lot_event`: Giữ nguyên quy trình xác thực băm SHA-256 (`verify_event_hash`) cho sự kiện lô hàng và ghi `audit-logs/{lot_id}/{message_id}.json`.
- **Kiểm thử thực tế trên AWS:** Gửi đơn hàng `ORD-2026-001` (`Xoai Cat Hoa Loc`, `15 kg`, `750000`) vào SQS → Lambda tạo thành công file biên nhận `407.0 B` trên S3, ghi log không lỗi trên CloudWatch (`Max Memory Used: 94 MB`) và gửi email `[AgriMarketplace] New Order #ORD-2026-001` về `24110231@student.hcmute.edu.vn`.
- **Minh chứng GitHub:** `evidence/week2/01-lambda-order-code.png`, `evidence/week2/02-sqs-send-order.png`, `evidence/week2/03-s3-order-receipt.png`, `evidence/week2/04-cloudwatch-order-log.png`, `evidence/week2/05-sns-order-email.png`

### 3.2. Nhiệm vụ 2 — Mở rộng lược đồ SQL và xây dựng tính năng Photos on S3 + Presigned URL (2 giờ)
- **Sản phẩm:** `sql/schema.sql`, `app/aws_helpers.py`, các endpoint `/photos/upload`, `/photos/presigned`, `/photos/list` trong `app/routers/orders_qr.py`.
- Đề xuất và bổ sung 4 bảng Marketplace (`sellers`, `products`, `orders`, `seller_ratings`) kèm dữ liệu mẫu `INSERT IGNORE` vào `sql/schema.sql` để Thịnh nạp lên RDS.
- Xây dựng hàm `generate_s3_presigned_url` trong `app/aws_helpers.py` giúp hiển thị ảnh nông sản trên trình duyệt thông qua link ký tạm thời dù bucket `agritrace-docs-24110341-24110231-us-east-1` vẫn bật `Block Public Access`.
- **Kiểm thử thực tế với S3:** Upload ảnh `Anh nong san.jpg` lên S3 thành công tại `products/1/81cf79bd_Anh_nong_san.jpg` (`87.6 KB`) và hiển thị ảnh trực tiếp qua Presigned URL trên trình duyệt.
- **Minh chứng GitHub:** `evidence/week2/06-s3-photo-presigned.png`, `evidence/week2/06b-s3-products-folder.png`

### 3.3. Nhiệm vụ 3 — Xây dựng API Orders via SQS, QR-code Traceability và Demo UI (3 giờ)
- **Sản phẩm:** `app/routers/orders_qr.py`, cập nhật `app/main.py` và bổ sung thư viện thuần Python `segno` vào `app/requirements.txt`.
- Triển khai các endpoint:
  - **Orders via SQS:** `POST /orders` (sinh mã đơn `ORD-YYYYMMDD-XXXXXX`, lưu bảng `orders` & trừ `stock_kg` khi nối RDS, đẩy payload `ORDER_CREATED` vào SQS `agritrace-events-queue`) và `GET /orders/{order_id}` (tra cứu trạng thái đơn từ RDS và biên nhận S3 do Lambda ghi).
  - **QR-code traceability:** `GET /lots/{lot_id}/qr` (sinh ảnh QR định dạng SVG/PNG trỏ đến `/trace/{lot_id}`) và `GET /trace/{lot_id}` (trang HTML hiển thị thông tin lô hàng, `harvest_date`, ảnh S3 Presigned URL, hành trình chuỗi cung ứng + trạng thái kiểm tra chuỗi băm SHA-256).
  - **Demo Web UI:** `GET /ui` cung cấp giao diện thao tác trực quan 3 cột (Upload ảnh S3, Đặt hàng qua SQS, Tạo mã QR & mở trang truy xuất).
- **Kiểm thử thực tế:** Đặt đơn hàng `ORD-20261215-DDF7A8` từ giao diện `/ui` đẩy thẳng vào SQS, nhận được `sqs_message_id` và email xác nhận qua SNS; sinh mã QR và mở trang `/trace/LOT-2026-001` đọc thành công dữ liệu audit log trên S3.
- **Commit lưu sản phẩm:** `d1bae52`.
- **Minh chứng GitHub:** `evidence/week2/07-ui-order-sqs-qr.png`, `evidence/week2/08-qr-trace-page.png`, `evidence/week2/09-web-order-sns-email.png`

### 3.4. Nhiệm vụ 4 — Quản lý nhánh Git, merge PR và tổng hợp Worklog Tuần 2 (1.5 giờ)
- Tạo nhánh `week2` để phát triển độc lập, loại trừ các file cache `.pyc` trước khi push; phối hợp review và thực hiện merge Pull Request #1 (`a03d654`) và #2 (`3df4ce1`) đưa code của hai thành viên về `main`.
- Đối chiếu toàn bộ commit, cấu hình AWS thực tế và 15 ảnh minh chứng để lập báo cáo `docs/WORKLOG_WEEK2.md`.

---

## 4. HỌP NHÓM VÀ THỐNG NHẤT KIẾN TRÚC / TÍCH HỢP
- **Thành viên tham gia:** Võ Văn Thịnh, Trần Như Hưng.
- **Nội dung:** Lập kế hoạch phân công Tuần 2, chốt lược đồ `sql/schema.sql`, thống nhất cách chia file router tránh xung đột Git và phương án triển khai RDS/Elastic Beanstalk trên cùng một tài khoản AWS Learner Lab chính.

### 4.1. Khó khăn nhóm gặp phải
1. **Hạn chế quyền truy cập Console giữa 2 tài khoản Learner Lab:** Thịnh không đăng nhập trực tiếp vào AWS Console tài khoản chính `2124-0435-8176` của Hưng để bấm tạo RDS MySQL và Elastic Beanstalk.
2. **Hành vi đặc thù của AWS Learner Lab sau `End Lab`:** Khi khởi động lại phiên Lab mới, Trigger `SQS -> Lambda` (`SQSToLambdaMapping`) bị tự động chuyển sang trạng thái `Disabled`, khiến tin nhắn gửi vào SQS không kích hoạt Lambda nếu không bật lại.
3. **Nguy cơ xung đột code khi làm song song:** Hai thành viên cùng bổ sung nhiều endpoint Marketplace vào cùng thư mục `app/` trong thời gian ngắn.

### 4.2. Nhóm đã xử lý như thế nào
| Vấn đề | Giải pháp thống nhất và áp dụng |
| :--- | :--- |
| Dựng RDS & EB trên tài khoản chính | Hưng cấp Temporary AWS CLI Credentials từ phiên Lab đang bật (`AWS Details -> Show`); Thịnh dùng CloudShell chạy CLI tạo `agritrace-db` (RDS) và `agritrace-api-env` (Elastic Beanstalk) trực tiếp trên Account `2124-0435-8176` |
| Chống xung đột code Git | Chốt trước `sql/schema.sql` trên nhánh `week2`, sau đó tách hoàn toàn 2 router độc lập: `app/routers/orders_qr.py` (Hưng) và `app/routers/marketplace.py` (Thịnh), chỉ gắn `include_router` trong `app/main.py` |
| Trigger SQS bị `Disabled` | Đưa vào checklist bắt buộc đầu mỗi phiên Lab: kiểm tra `Lambda -> Configuration -> Triggers` chuyển về `Enabled` trước khi test |
| Cài thư viện QR trên Elastic Beanstalk | Chọn gói `segno` thuần Python (không phụ thuộc thư viện C/Pillow) để deploy mượt trên Amazon Linux của Elastic Beanstalk |

### 4.3. Kết quả sau khi thống nhất
Cả 2 router đã ghép sạch sẽ trên nhánh `main` (commit mới nhất `19932d7`), ứng dụng triển khai lên `agritrace-api-env` đạt `Status: Ready`, `Health: Green`, và `/health` xác nhận kết nối cấu hình đầy đủ cả RDS, S3 và SQS.

---

## 5. TỔNG HỢP CÔNG VIỆC VÀ MỨC HOÀN THÀNH TUẦN 2

### 5.1. Đối chiếu công việc với kế hoạch

**Võ Văn Thịnh (`24110341`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Dựng Amazon RDS MySQL (`agritrace-db`, `db.t3.micro`) và nạp `sql/schema.sql` | 2.5 | RDS `available`, đủ 7 bảng & dữ liệu mẫu (`10`, `11`) | Hoàn thành |
| 2 | Code API Sellers, Seasonal Listings & Seller Ratings (`app/routers/marketplace.py`) | 3.0 | Router `marketplace.py` tích hợp `main.py` (commit `d545828`) | Hoàn thành |
| 3 | Tạo & Deploy Elastic Beanstalk (`agritrace-api-env`, `v2`, `Health: Green`) | 2.5 | Public URL chạy được `/docs` & `/health` (`12`, `13`, `14`) | Hoàn thành |
| 4 | Kiểm thử endpoint public, chụp minh chứng và quản lý chi phí (Stop RDS) | 1.0 | Đủ ảnh `10`–`14` trên GitHub và dừng RDS cuối buổi | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **9.0** | | **Hoàn thành 100%** |

**Trần Như Hưng (`24110231`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Nâng cấp & test AWS Lambda `agritrace-event-processor` cho `ORDER_CREATED` | 2.5 | Lambda xử lý SQS -> S3 receipt + CloudWatch + SNS email (`01`–`05`) | Hoàn thành |
| 2 | Mở rộng `sql/schema.sql`, viết `app/aws_helpers.py` & API S3 Photos + Presigned URL | 2.0 | Upload & xem ảnh sản phẩm S3 qua Presigned URL (`06`, `06b`) | Hoàn thành |
| 3 | Viết `app/routers/orders_qr.py` (Orders SQS, QR Traceability, `/ui`) & test AWS | 3.0 | Đặt hàng từ `/ui` qua SQS + sinh QR & trang `/trace/{lot_id}` (`07`–`09`) | Hoàn thành |
| 4 | Quản lý nhánh `week2`, merge PR và tổng hợp báo cáo `docs/WORKLOG_WEEK2.md` | 1.5 | PR #1, #2 merge sạch về `main` và hoàn thiện Worklog Tuần 2 | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **9.0** | | **Hoàn thành 100%** |

### 5.2. Thời lượng làm việc

| Thành viên | Nhiệm vụ chuyên môn | Giờ công tuần 2 | Hoàn thành nhiệm vụ trong tuần |
| :--- | :--- | :---: | :--- |
| **Võ Văn Thịnh** (`24110341`) | 04 nhiệm vụ chuyên môn | **9.0 giờ/tuần** | Hoàn thành 100% |
| **Trần Như Hưng** (`24110231`) | 04 nhiệm vụ chuyên môn | **9.0 giờ/tuần** | Hoàn thành 100% |

### 5.3. Danh mục file và minh chứng trên GitHub

| Sinh viên phụ trách | Sản phẩm / Minh chứng | Liên kết trực tiếp |
| :--- | :--- | :--- |
| `24110231` – Trần Như Hưng | Lược đồ MySQL mở rộng 7 bảng | `sql/schema.sql` |
| `24110231` – Trần Như Hưng | Lambda xử lý `ORDER_CREATED` & `verify_event_hash` | `lambda/event_processor/lambda_function.py` |
| `24110231` – Trần Như Hưng | AWS helpers, Router S3 Photos / Orders SQS / QR & UI | `app/aws_helpers.py`, `app/routers/orders_qr.py`, `app/requirements.txt` |
| `24110341` – Võ Văn Thịnh | Router Marketplace (Sellers, Seasonal Products, Ratings) | `app/routers/marketplace.py`, `app/main.py` |
| `24110231` – Trần Như Hưng | Minh chứng Lambda, SQS, S3 Receipt, CloudWatch, SNS Email | `evidence/week2/01-lambda-order-code.png`, `02-sqs-send-order.png`, `03-s3-order-receipt.png`, `04-cloudwatch-order-log.png`, `05-sns-order-email.png` |
| `24110231` – Trần Như Hưng | Minh chứng S3 Photos Presigned URL, `/ui` Orders SQS, QR & Trace | `evidence/week2/06-s3-photo-presigned.png`, `06b-s3-products-folder.png`, `07-ui-order-sqs-qr.png`, `08-qr-trace-page.png`, `09-web-order-sns-email.png` |
| `24110341` – Võ Văn Thịnh | Minh chứng RDS MySQL & kiểm tra 7 bảng dữ liệu | `evidence/week2/10-rds-cli-create-describe.png`, `11-rds-schema-tables.png` |
| `24110341` – Võ Văn Thịnh | Minh chứng deploy Elastic Beanstalk, `/docs` & `/health` public | `evidence/week2/12-eb-cli-deploy-health.png`, `13-eb-public-docs.png`, `14-eb-public-health.png` |
| Cả nhóm | Báo cáo tiến độ và khai báo AI Tuần 2 | `docs/WORKLOG_WEEK2.md` |

---

## 6. KẾ HOẠCH TRIỂN KHAI TUẦN 3

| Võ Văn Thịnh — Tích hợp End-to-End, Bảo mật & IaC | Trần Như Hưng — CloudWatch Monitoring, Kiểm thử E2E & Tài liệu |
| :--- | :--- |
| Kiểm thử toàn luồng **End-to-End** trực tiếp trên URL Elastic Beanstalk: tạo Seller → Product theo mùa → Upload ảnh S3 → Đặt hàng (ghi RDS + trừ tồn kho + SQS → Lambda) → Chấm điểm Seller (**3 giờ**). | Thiết lập **CloudWatch Dashboard** và bổ sung Alarms theo dõi đồng bộ Elastic Beanstalk, RDS CPU/Connections, Lambda Errors và SQS DLQ (**2.5 giờ**). |
| Rà soát **Bảo mật**: kiểm tra Inbound/Outbound rules của `agritrace-db-sg` và `agritrace-app-sg`, đảm bảo không lộ secrets trong repo/log, kiểm tra cơ chế `Block Public Access` + Presigned URL (**2 giờ**). | Kiểm thử luồng **QR-code Traceability** đầy đủ với dữ liệu thật trên RDS + sự kiện chuỗi cung ứng SHA-256 (`POST /lots/{id}/events` → xác thực chuỗi băm hợp lệ và giả lập sai hash) (**2.5 giờ**). |
| Hoàn thiện tự động hóa **IaC**: đồng bộ code Lambda mới vào `iac/foundation.yaml` và viết script/template bổ trợ cho tầng ứng dụng/CSDL (**2.5 giờ**). | Mở rộng trang `/ui` kết nối đầy đủ danh sách sản phẩm theo mùa và đánh giá người bán để phục vụ quay Demo Tuần 4 (**2 giờ**). |
| Bổ sung ảnh minh chứng `Stop RDS` sau mỗi phiên để theo dõi chi phí chặt chẽ (**0.5 giờ**). | Chụp bộ minh chứng Tuần 3 (`evidence/week3/`) và tổng hợp `docs/WORKLOG_WEEK3.md` (**1.5 giờ**). |

**Mục tiêu tuần 3:** Vận hành trơn tru toàn bộ luồng End-to-End trên Elastic Beanstalk kết nối RDS + S3 + SQS + Lambda + SNS, có giám sát CloudWatch trực quan, rà soát bảo mật và đồng bộ IaC.

---

## 7. KHAI BÁO SỬ DỤNG AI TRONG TUẦN 2
**Công cụ:** Google Antigravity. **Model khai báo:** Gemini.  
Nhóm sử dụng AI để hỗ trợ phân công kế hoạch Tuần 2, thiết kế mở rộng lược đồ SQL, gợi ý cấu trúc tách router FastAPI và hàm Lambda xử lý đa loại sự kiện. Toàn bộ mã nguồn đều được sinh viên kiểm tra, tự triển khai lên AWS Learner Lab và đối chiếu bằng ảnh minh chứng thực tế.

### 7.1. Trần Như Hưng (`24110231`) — Hỗ trợ mở rộng Lambda, `sql/schema.sql` và Router S3/SQS/QR
- **Prompt đã dùng:** Lên kế hoạch phân công Tuần 2; nâng cấp `lambda/event_processor/lambda_function.py` xử lý cả sự kiện đơn hàng `ORDER_CREATED` và sự kiện lô hàng SHA-256; mở rộng `sql/schema.sql` cho 4 bảng Marketplace và tách router `app/routers/orders_qr.py` cho S3 Photos Presigned URL, Orders via SQS, QR Traceability và Demo UI `/ui`.
- **Nội dung AI tạo ra:** Kế hoạch Tuần 2, bản cập nhật `lambda_function.py`, `sql/schema.sql`, `app/aws_helpers.py`, `app/routers/orders_qr.py` và cập nhật `app/main.py`.
- **Phần sinh viên đã sửa / hoàn thiện:** Bổ sung thư viện `segno` vào `app/requirements.txt`, kích hoạt lại Trigger SQS trên AWS Console, deploy code mới lên Lambda `agritrace-event-processor`, thiết lập `.env` local để kiểm thử thực tế với S3/SQS/Lambda/SNS, chụp 10 ảnh minh chứng `01`–`09` và thực hiện merge PR nhánh `week2`.
- **File kết quả:** `lambda/event_processor/lambda_function.py`, `sql/schema.sql`, `app/aws_helpers.py`, `app/routers/orders_qr.py`, `app/main.py`, `app/requirements.txt`.
- **Commit lưu sản phẩm:** `d1bae52`, `a03d654`, `3df4ce1`.

### 7.2. Võ Văn Thịnh (`24110341`) — Hỗ trợ viết Router Marketplace và câu lệnh CLI triển khai RDS/EB
- **Prompt đã dùng:** Xây dựng router `app/routers/marketplace.py` cho CRUD người bán (`/sellers`), sản phẩm theo mùa (`/products` kèm lọc mùa vụ và Presigned URL) và đánh giá người bán (`/sellers/{id}/ratings`); tham khảo lệnh AWS CLI khởi tạo RDS MySQL và kiểm tra trạng thái Elastic Beanstalk trên Learner Lab.
- **Nội dung AI tạo ra:** Bộ khung router `app/routers/marketplace.py` và tham khảo cú pháp AWS CLI cho RDS/Elastic Beanstalk.
- **Phần sinh viên đã sửa / hoàn thiện:** Tự triển khai RDS MySQL `agritrace-db` (`db.t3.micro`, `agritrace-db-sg`, gắn đủ Tags), chạy `sql/schema.sql` xác minh 7 bảng bằng `pymysql`, tích hợp router vào `app/main.py`, đóng gói & deploy phiên bản `v2` lên Elastic Beanstalk `agritrace-api-env` đạt `Health: Green`, kiểm thử `/docs` & `/health` public và chụp 5 ảnh minh chứng `10`–`14`.
- **File kết quả:** `app/routers/marketplace.py`, `app/main.py`, `evidence/week2/10`–`14`.
- **Commit lưu sản phẩm:** `00b8b11`, `d545828`, `19932d7`.

---

## 8. KẾT LUẬN
Trong Tuần 2, nhóm đã hoàn thiện đầy đủ các thành phần cốt lõi của **Sàn giao dịch nông sản kết nối Nông dân và Người mua (Phase 1)** trên AWS Learner Lab (`us-east-1`, Account `2124-0435-8176`): dựng xong Amazon RDS MySQL (`agritrace-db`) với 7 bảng dữ liệu, nâng cấp AWS Lambda (`agritrace-event-processor`) xử lý đơn hàng SQS, hoàn thiện toàn bộ API Marketplace (*Seasonal listings, Photos on S3, Orders via SQS, QR traceability, Seller ratings*) và đưa ứng dụng chạy công khai trên Elastic Beanstalk (`agritrace-api-env`, Health `Green`) với `/health` xác nhận kết nối đủ RDS, S3 và SQS.

Toàn bộ mã nguồn và 15 ảnh minh chứng Tuần 2 (`evidence/week2/01` đến `14`, gồm `06b`) đã được tích hợp đầy đủ trên nhánh `main`. Bước sang Tuần 3, nhóm sẽ thực hiện kiểm thử tích hợp End-to-End trực tiếp trên URL Elastic Beanstalk, rà soát bảo mật, thiết lập giám sát CloudWatch tập trung và đồng bộ IaC.

**Link GitHub tổng dự án:** https://github.com/TranNhuHung-code/agri-supply-chain-aws
