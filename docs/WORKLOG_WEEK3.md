<div align="center">

# BÁO CÁO TIẾN ĐỘ TUẦN 3

**ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY**  
**SÀN GIAO DỊCH NÔNG SẢN KẾT NỐI NÔNG DÂN VÀ NGƯỜI MUA**  
*(Agricultural Produce Marketplace Connecting Farmers and Buyers)*

**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Nhóm đề tài:** Domain Apps  
**Môi trường triển khai:** AWS Learner Lab — `us-east-1` (Account: `2124-0435-8176`)  
**Giai đoạn báo cáo:** Tuần 3 — Tích hợp End-to-End, Bảo mật, Giám sát CloudWatch & Tự động hóa IaC  
*TP. Hồ Chí Minh, tháng 12 năm 2026*

</div>

| Mã số sinh viên | Họ và tên | Phụ trách chính |
| :--- | :--- | :--- |
| `24110341` | **Võ Văn Thịnh** | Kiểm tra & cứng hóa Bảo mật (SG/RDS/Tags), Deploy EB `v3` (`deploy_eb.ps1`), Script & chạy E2E (`e2e_test.py`), Stop RDS |
| `24110231` | **Trần Như Hưng** | CloudWatch Dashboard & Alarms (`iac/monitoring.yaml`), Đồng bộ `iac/foundation.yaml`, Nâng cấp `/ui` 5 tính năng, Test S3 403 & Hash Mismatch Alert |

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 3

### 1.1. Mục tiêu tuần 3
Hoàn thiện tích hợp toàn luồng **End-to-End**, rà soát bảo mật mạng/dữ liệu, thiết lập giám sát tập trung bằng **Amazon CloudWatch** và chuẩn hóa tự động hóa **IaC / Deployment** cho hệ thống **Agricultural Produce Marketplace (Phase 1)** trên AWS Learner Lab (`us-east-1`):
1. **Integration (Tích hợp E2E trên Elastic Beanstalk):** Chạy trọn luồng trên URL public `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com` nối RDS MySQL, S3, SQS, Lambda và SNS.
2. **Security (Bảo mật):** Cứng hóa Security Groups (`agritrace-db-sg` chỉ mở cổng `3306` từ `agritrace-app-sg`), kiểm chứng S3 `Block Public Access` (`403 Access Denied` với URL trực tiếp vs Presigned URL), kiểm tra Tags `Project`/`Owner` và đảm bảo không lộ secrets trên Git.
3. **Monitoring (CloudWatch):** Dựng CloudWatch Dashboard `AgriMarketplace-Monitoring` và các CloudWatch Alarms (`SQS DLQ >= 1`, `RDS CPU >= 80%`) cảnh báo qua SNS `agritrace-alerts-topic`.
4. **Automation / IaC:** Đồng bộ code Lambda mới vào `iac/foundation.yaml`, xây dựng `iac/monitoring.yaml`, viết script tự động đóng gói/deploy `scripts/deploy_eb.ps1` và script kiểm thử tự động `scripts/e2e_test.py`.

### 1.2. Công việc trọng tâm trong tuần
- **Võ Văn Thịnh (`24110341`):** Rà soát và gỡ bỏ 2 IP lẻ cũ trên `agritrace-db-sg` để chỉ cho phép duy nhất `agritrace-app-sg`; kiểm tra Tags RDS & Elastic Beanstalk; viết `scripts/deploy_eb.ps1` đóng gói chuẩn Linux (`/`) và cập nhật Elastic Beanstalk lên phiên bản `v3` (`Health: Green`); viết và chạy `scripts/e2e_test.py` vượt qua `11/11` bước E2E trên URL public của Elastic Beanstalk; thực hiện Stop RDS cuối buổi.
- **Trần Như Hưng (`24110231`):** Dọn sạch 3 file `.pyc` bị track từ Tuần 1; nâng cấp giao diện Web `/ui` trong `app/routers/orders_qr.py` tích hợp đủ 5 tính năng Marketplace; đồng bộ code Lambda mới (`ORDER_CREATED` + `verify_event_hash`) vào `iac/foundation.yaml`; viết và triển khai `iac/monitoring.yaml` tạo CloudWatch Dashboard + Alarms; kiểm thử S3 `403 Access Denied` và cảnh báo `HASH_MISMATCH_ALERT` qua SNS.
- **Phạm vi tuần 3:** Nhóm đã hoàn thành tích hợp End-to-End tự động (`11/11` bước PASS), cứng hóa bảo mật Security Group & S3, dựng CloudWatch Dashboard/Alarms và chuẩn hóa script deploy/IaC trên nhánh `week3` (sẵn sàng merge sạch về `main`). Giai đoạn kiểm thử tổng thể, tính chi phí Billing, dọn dẹp tài nguyên và quay video demo sẽ thực hiện ở **Tuần 4**.

---

## 2. KẾT QUẢ THỰC HIỆN — VÕ VĂN THỊNH
**Vai trò:** Tích hợp E2E trên Elastic Beanstalk/RDS, Bảo mật mạng & Tự động hóa deploy/test.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 2.1. Nhiệm vụ 1 — Kiểm tra và cứng hóa Bảo mật (Security Audit) (2.0 giờ)
- Dùng AWS CLI trên CloudShell kiểm tra chi tiết Inbound/Outbound rules của `agritrace-db-sg` (`sg-01097cbfb11983563`) và `agritrace-app-sg` (`sg-0e79a40637607e2b4`).
- Phát hiện và thu hồi (`revoke-security-group-ingress`) **2 IP lẻ còn sót từ Tuần 2** (`18.233.158.222/32` và `123.21.206.210/32`) khỏi `agritrace-db-sg`, đưa `"IpRanges"` về `[]` — chỉ cho phép duy nhất `sg-0e79a40637607e2b4` (`agritrace-app-sg`) truy cập cổng `3306`.
- Kiểm tra trạng thái `agritrace-db` và xác nhận đầy đủ Tags `Project=AgriSupplyChain-Phase1`, `Owner=VoVanThinh-TranNhuHung` trên cả Security Groups, RDS và Elastic Beanstalk `agritrace-api-env`.
- **Commit lưu sản phẩm:** `acdc3fd`.
- **Minh chứng GitHub:** `evidence/week-3/06a-security-audit-sg.png`, `06b`–`06g-security-audit-rds-eb-tags.png`.

### 2.2. Nhiệm vụ 2 — Tự động hóa đóng gói và Deploy Elastic Beanstalk `v3` (2.5 giờ)
- **Sản phẩm:** `scripts/deploy_eb.ps1`.
- Viết script PowerShell tự động đóng gói thư mục `app/` bằng Python `zipfile` ép đường dẫn dấu `/` chuẩn Linux (tránh lỗi `backslashes` trên Amazon Linux 2023), tự bỏ qua `.venv`, `.env`, `__pycache__`, hỗ trợ cả chế độ `-PackageOnly` (upload qua CloudShell) và chế độ deploy trực tiếp lên S3/Elastic Beanstalk.
- Đóng gói bản code `/ui` 5 tính năng mới từ nhánh `week3` và cập nhật `agritrace-api-env` lên phiên bản **`v3`** đạt `Status: Ready`, `Health: Green`.
- **Commit lưu sản phẩm:** `e1587e5`.
- **Minh chứng GitHub:** `evidence/week-3/07-eb-v3-green.png`.

### 2.3. Nhiệm vụ 3 — Viết script kiểm thử tự động `scripts/e2e_test.py` & Chạy E2E trên EB (3.0 giờ)
- **Sản phẩm:** `scripts/e2e_test.py` (dùng thư viện chuẩn `urllib`, không phụ thuộc gói ngoài).
- Kiểm thử tự động toàn bộ **11 bước** trực tiếp vào URL `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com`:
  1. `GET /health` → xác nhận `db_configured`, `s3_configured`, `sqs_configured` đều `true`.
  2. `POST /sellers` → tạo người bán mới trên RDS.
  3. `POST /lots` → tạo lô hàng mới trên RDS.
  4. `POST /products` & `GET /products?season=Winter-Spring` → đăng và lọc sản phẩm theo mùa.
  5. `POST /photos/upload` → upload ảnh PNG lên S3 và kiểm tra mở thành công qua Presigned URL (`HTTP 200`).
  6. `POST /lots/{lot_id}/events` → ghi 2 sự kiện chuỗi cung ứng, sinh chuỗi hash SHA-256 và đẩy SQS.
  7. `POST /orders` → tạo đơn hàng, xác nhận RDS trừ tồn kho (`stock_kg`) và gửi `ORDER_CREATED` vào SQS.
  8. `GET /orders/{order_id}` → xác nhận Lambda đã xử lý SQS và lưu biên nhận trên S3 (`lambda_processed: true`).
  9. `GET /lots/{lot_id}/qr` & `GET /trace/{lot_id}` → xác nhận sinh mã QR (`200`) và trang truy xuất hiển thị `CHAIN_OK`.
  10. `POST` & `GET /sellers/{seller_id}/ratings` → gửi đánh giá 5 sao và xác nhận `avg_score`.
- Khi chạy thực tế, phát hiện bước 9 (`s3_receipts=0`) do Trigger SQS trên Lambda bị `Disabled` sau lần Start Lab mới; chủ động dùng CLI `aws lambda update-event-source-mapping --enabled` kích hoạt lại và chạy lại đạt **`ALL 11/11 E2E CHECKS PASSED!`**.
- **Commit lưu sản phẩm:** `8c5fd10`.
- **Minh chứng GitHub:** `evidence/week-3/08-e2e-test-eb-pass.png`.

### 2.4. Nhiệm vụ 4 — Stop RDS cuối buổi & quản lý chi phí (1.0 giờ)
- Thực hiện `aws rds stop-db-instance --db-instance-identifier agritrace-db` ngay sau khi kiểm thử E2E xong và xác nhận trạng thái `DBInstanceStatus: stopped` trước khi kết thúc phiên Lab.
- **Commit lưu sản phẩm:** `8c5fd10`.
- **Minh chứng GitHub:** `evidence/week-3/09-rds-stopped-week3.png`.

---

## 3. KẾT QUẢ THỰC HIỆN — TRẦN NHƯ HƯNG
**Vai trò:** CloudWatch Monitoring, IaC, Nâng cấp `/ui` & Kiểm thử Bảo mật S3 / Hash Mismatch Alert.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 3.1. Nhiệm vụ 1 — Dọn sạch Git & Nâng cấp giao diện Web `/ui` đủ 5 tính năng (2.0 giờ)
- Sửa lại `git config user.name` thành `Tran Nhu Hung` và gỡ bỏ hoàn toàn 3 file `.pyc` (`app/__pycache__/db.cpython-313.pyc`, `main.cpython-313.pyc`, `lambda/event_processor/__pycache__/lambda_function.cpython-313.pyc`) khỏi lịch sử theo dõi của Git.
- Nâng cấp hàm `marketplace_demo_ui()` (`/ui`) trong `app/routers/orders_qr.py` bổ sung đầy đủ 5 thẻ chức năng: Danh sách & Lọc nông sản theo mùa (kèm ảnh S3 Presigned URL), Upload ảnh S3, Đặt hàng qua SQS + kiểm tra biên nhận S3, Tạo QR & Truy xuất nguồn gốc, Gửi & xem đánh giá người bán; thêm hàm `esc(...)` chống XSS khi render HTML.

### 3.2. Nhiệm vụ 2 — Đồng bộ `iac/foundation.yaml` & Dựng CloudWatch Monitoring bằng IaC (2.5 giờ)
- **Sản phẩm:** `iac/foundation.yaml` (cập nhật), `iac/monitoring.yaml` (tạo mới).
- Đồng bộ code Lambda mới (`ORDER_CREATED` + `verify_event_hash`) vào phần inline `ZipFile` trong `iac/foundation.yaml` và chuẩn hóa `OwnerTag=VoVanThinh-TranNhuHung`.
- Viết `iac/monitoring.yaml` triển khai stack CloudFormation trên `us-east-1` tạo:
  - **Dashboard `AgriMarketplace-Monitoring`:** 4 biểu đồ theo dõi `AWS/Lambda` (Invocations, Errors, Duration), `AWS/SQS` (Main Queue & DLQ), `AWS/RDS` (CPUUtilization & DatabaseConnections) và `AWS/ElasticBeanstalk` (EnvironmentHealth & ApplicationRequestsTotal).
  - **2 CloudWatch Alarms:** `agritrace-dlq-messages-alarm` (`ApproximateNumberOfMessagesVisible >= 1` trên `agritrace-events-dlq`) và `agritrace-rds-cpu-alarm` (`CPUUtilization >= 80%` trên `agritrace-db`), gắn tag `Project`/`Owner` và trỏ `AlarmActions` về SNS `agritrace-alerts-topic`.
- **Minh chứng GitHub:** `evidence/week-3/01-cfn-monitoring-stack.png`, `02-cloudwatch-dashboard.png`, `03-cloudwatch-alarms.png`.

### 3.3. Nhiệm vụ 3 — Kiểm thử Bảo mật S3 & Cảnh báo `HASH_MISMATCH_ALERT` (2.5 giờ)
- Kiểm chứng cơ chế `Block Public Access` trên S3: truy cập URL trực tiếp của object trong bucket `agritrace-docs-24110341-24110231-us-east-1` bị chặn với **`403 Access Denied`**, trong khi truy cập qua Presigned URL hiển thị ảnh bình thường.
- Kiểm thử cơ chế chống giả mạo SHA-256: gửi sự kiện sai mã băm để Lambda phát hiện và gửi email cảnh báo **`HASH_MISMATCH_ALERT`** qua SNS.
- **Minh chứng GitHub:** `evidence/week-3/04-s3-block-public-access-denied.png`, `05-sns-hash-mismatch-alert.png`.

### 3.4. Nhiệm vụ 4 — Tổng hợp minh chứng & phối hợp chốt nhánh `week3` (1.5 giờ)
- Lưu trữ đầy đủ 5 ảnh minh chứng phần Monitoring/Security (`01`–`05`) vào `evidence/week-3/`, hoàn tất commit `dfa3a04` và phối hợp kiểm tra điều kiện merge nhánh `week3` về `main`.

---

## 4. HỌP NHÓM VÀ THỐNG NHẤT TÍCH HỢP
- **Thành viên tham gia:** Võ Văn Thịnh, Trần Như Hưng.
- **Nội dung:** Rà soát an ninh SG/RDS/S3, thống nhất luồng test E2E tự động và kiểm tra chéo nhánh `week3` trước khi merge vào `main`.

### 4.1. Khó khăn nhóm gặp phải
1. **IP lẻ còn sót từ Tuần 2 trên `agritrace-db-sg`:** Trong giai đoạn test local Tuần 2 có mở tạm 2 IP `/32` vào cổng `3306`, cần rà soát thu hồi triệt để trước khi bàn giao Tuần 3.
2. **Trigger SQS tự chuyển sang `Disabled` mỗi khi Start Lab lại:** Khi chạy `e2e_test.py` tới bước 9 (`GET /orders/{order_id}`), Lambda chưa xử lý message do Trigger SQS đang ở trạng thái `Disabled`.
3. **Thư mục minh chứng lệch quy ước đặt tên:** Thư mục ảnh Tuần 3 hiện đang đặt là `evidence/week-3/` (có dấu `-`), khác với `evidence/week1/` và `evidence/week2/`.

### 4.2. Nhóm đã xử lý như thế nào
| Vấn đề | Giải pháp đã áp dụng |
| :--- | :--- |
| IP lẻ trên `agritrace-db-sg` | Chạy `revoke-security-group-ingress` xóa sạch `18.233.158.222/32` và `123.21.206.210/32`, chỉ giữ duy nhất `sg-0e79a40637607e2b4` (`agritrace-app-sg`) |
| Trigger SQS bị `Disabled` | Chạy `aws lambda update-event-source-mapping --enabled` ngay trên CloudShell để bật lại Trigger và chạy lại `e2e_test.py` pass `11/11` |
| Chuẩn bị merge `week3` -> `main` | Kiểm tra `git diff origin/main..origin/week3` và `py_compile` toàn bộ mã nguồn Python xác nhận fast-forward sạch, không conflict |

### 4.3. Kết quả sau khi thống nhất
Nhánh `week3` đã bao gồm trọn vẹn 4 commit của cả 2 thành viên (`dfa3a04`, `acdc3fd`, `e1587e5`, `8c5fd10`), mọi hàm API và script E2E đã kiểm thử thành công trên môi trường Elastic Beanstalk + RDS thật.

---

## 5. TỔNG HỢP CÔNG VIỆC VÀ MỨC HOÀN THÀNH TUẦN 3

### 5.1. Đối chiếu công việc với kế hoạch

**Võ Văn Thịnh (`24110341`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Kiểm tra & cứng hóa Bảo mật (SG `3306`, RDS, EB Tags) | 2.0 | Xóa 2 IP lẻ, giữ `agritrace-app-sg`, đủ Tags (`06a`–`06g`) | Hoàn thành |
| 2 | Viết `scripts/e2e_test.py` & chạy E2E trên Elastic Beanstalk | 3.0 | `11/11` bước E2E PASS trên EB thật (`08`) | Hoàn thành |
| 3 | Viết `scripts/deploy_eb.ps1` & deploy bản `v3` lên EB | 2.5 | `agritrace-api-env` `v3` `Health: Green` (`07`) | Hoàn thành |
| 4 | Stop RDS cuối buổi, chụp minh chứng & commit Git | 1.0 | RDS `stopped` (`09`) và push 3 commit lên `week3` | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **8.5** | | **Hoàn thành 100%** |

**Trần Như Hưng (`24110231`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Dọn `.pyc` khỏi Git & nâng cấp `/ui` đủ 5 tính năng Marketplace | 2.0 | Repo sạch `.pyc`; `/ui` hoàn chỉnh trong `orders_qr.py` | Hoàn thành |
| 2 | Đồng bộ `iac/foundation.yaml` & dựng `iac/monitoring.yaml` | 2.5 | Stack CloudWatch Dashboard + 2 Alarms `CREATE_COMPLETE` (`01`–`03`) | Hoàn thành |
| 3 | Test S3 `403 Access Denied` & cảnh báo `HASH_MISMATCH_ALERT` | 2.5 | Chụp ảnh S3 403 & email SNS cảnh báo hash (`04`, `05`) | Hoàn thành |
| 4 | Tổng hợp minh chứng & phối hợp chốt nhánh `week3` | 1.5 | Đẩy commit `dfa3a04` & rà soát merge `week3` | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **8.5** | | **Hoàn thành 100%** |

### 5.2. Thời lượng làm việc

| Thành viên | Nhiệm vụ chuyên môn | Giờ công tuần 3 | Hoàn thành nhiệm vụ trong tuần |
| :--- | :---: | :---: | :--- |
| **Võ Văn Thịnh** (`24110341`) | 04 nhiệm vụ chuyên môn | **8.5 giờ/tuần** | Hoàn thành 100% |
| **Trần Như Hưng** (`24110231`) | 04 nhiệm vụ chuyên môn | **8.5 giờ/tuần** | Hoàn thành 100% |

### 5.3. Danh mục file và minh chứng trên GitHub

| Sinh viên phụ trách | Sản phẩm / Minh chứng | Liên kết trực tiếp |
| :--- | :--- | :--- |
| `24110231` – Trần Như Hưng | Template CloudFormation CloudWatch Dashboard & Alarms | `iac/monitoring.yaml` |
| `24110231` – Trần Như Hưng | Template CloudFormation nền tảng đồng bộ Lambda mới | `iac/foundation.yaml` |
| `24110231` – Trần Như Hưng | Giao diện `/ui` nâng cấp đủ 5 tính năng Marketplace | `app/routers/orders_qr.py` |
| `24110341` – Võ Văn Thịnh | Script tự động đóng gói & deploy Elastic Beanstalk | `scripts/deploy_eb.ps1` |
| `24110341` – Võ Văn Thịnh | Script kiểm thử tự động End-to-End 11 bước | `scripts/e2e_test.py` |
| `24110231` – Trần Như Hưng | Minh chứng Monitoring, Alarms, S3 403 & Hash Mismatch | `evidence/week-3/01-cfn-monitoring-stack.png` – `05-sns-hash-mismatch-alert.png` |
| `24110341` – Võ Văn Thịnh | Minh chứng Security Audit, EB `v3` Green, E2E Pass, RDS Stopped | `evidence/week-3/06a`–`06g`, `07-eb-v3-green.png`, `08-e2e-test-eb-pass.png`, `09-rds-stopped-week3.png` |
| Cả nhóm | Báo cáo tiến độ và khai báo AI Tuần 3 | `docs/WORKLOG_WEEK3.md` |

---

## 6. KẾ HOẠCH TRIỂN KHAI TUẦN 4

| Võ Văn Thịnh — Kiểm thử tổng thể, Billing, Cleanup & Báo cáo kỹ thuật | Trần Như Hưng — Kịch bản Demo, Video <= 10 phút, Rà soát Evidence & Báo cáo |
| :--- | :--- |
| Merge `week3` vào `main`, chạy kiểm thử tổng thể toàn bộ kịch bản từ tạo lô → đặt hàng → giao hàng (**2 giờ**). | Chuẩn bị kịch bản và quay **Video Demo <= 10 phút** (thấy rõ Account ID, Region, thao tác thật trên `/ui`, `/trace`, CloudWatch, Email SNS) (**3 giờ**). |
| Kiểm tra **AWS Billing/Cost**, ghi nhận tổng chi phí toàn đợt và đề xuất tối ưu chi phí (**1.5 giờ**). | Rà soát toàn bộ ảnh `evidence/week1`–`week4` đảm bảo đủ Account ID + Region + Time (**1.5 giờ**). |
| **Cleanup** toàn bộ tài nguyên (Terminate Elastic Beanstalk, Delete RDS, xóa S3/CloudFormation Stacks) sau khi quay demo xong và chụp ảnh xác nhận (**1.5 giờ**). | Hoàn thiện báo cáo tổng hợp cuối kỳ, `AI_USAGE` & tổng kết Worklog (**2.5 giờ**). |
| Viết báo cáo phần kỹ thuật, định hướng **Phase 2–3** & câu hỏi **Research** (**3 giờ**). | Tổng hợp slide và ôn tập chéo vấn đáp giữa 2 thành viên (**1 giờ**). |

**Mục tiêu tuần 4:** Hoàn thiện toàn bộ sản phẩm nộp (source code sạch trên `main`, báo cáo cuối kỳ + sơ đồ kiến trúc, video demo `<= 10 phút`, ảnh xác nhận Billing và Cleanup sạch tài nguyên).

---

## 7. KHAI BÁO SỬ DỤNG AI TRONG TUẦN 3
**Công cụ:** Google Antigravity. **Model khai báo:** Gemini.  
Nhóm sử dụng AI để tham khảo cấu trúc template CloudFormation cho CloudWatch Dashboard/Alarms, script PowerShell tự động đóng gói/deploy Elastic Beanstalk và script kiểm thử E2E bằng Python. Toàn bộ mã nguồn, cấu hình AWS và kết quả kiểm thử đều được sinh viên tự triển khai và xác minh thực tế trên AWS Learner Lab.

### 7.1. Trần Như Hưng (`24110231`) — Hỗ trợ `iac/monitoring.yaml`, đồng bộ `iac/foundation.yaml` và nâng cấp `/ui`
- **Prompt đã dùng:** Viết template CloudFormation `iac/monitoring.yaml` tạo CloudWatch Dashboard và Alarms (SQS DLQ, RDS CPU) tuân thủ Learner Lab; đồng bộ code Lambda mới vào `iac/foundation.yaml` và mở rộng trang `/ui` trong `app/routers/orders_qr.py` đủ 5 tính năng Marketplace.
- **Nội dung AI tạo ra:** Bộ khung `iac/monitoring.yaml`, bản cập nhật `iac/foundation.yaml` và giao diện HTML/JS nâng cấp trong `orders_qr.py`.
- **Phần sinh viên đã sửa / hoàn thiện:** Triển khai stack monitoring trên `us-east-1`, dọn sạch 3 file `.pyc` khỏi Git, trực tiếp kiểm thử S3 `403 Access Denied`, giả lập sai hash nhận email `HASH_MISMATCH_ALERT` qua SNS và chụp 5 ảnh `01`–`05`.
- **File kết quả:** `iac/monitoring.yaml`, `iac/foundation.yaml`, `app/routers/orders_qr.py`, `evidence/week-3/01`–`05`.
- **Commit lưu sản phẩm:** `dfa3a04`.

### 7.2. Võ Văn Thịnh (`24110341`) — Hỗ trợ script `deploy_eb.ps1`, `e2e_test.py` và lệnh CLI Security Audit
- **Prompt đã dùng:** Viết script PowerShell `scripts/deploy_eb.ps1` đóng gói thư mục `app/` chuẩn Linux (`/`) và hỗ trợ deploy lên Elastic Beanstalk; viết `scripts/e2e_test.py` bằng Python chuẩn để kiểm thử toàn luồng API Marketplace; tham khảo lệnh AWS CLI kiểm tra và thu hồi rule thừa trên Security Group.
- **Nội dung AI tạo ra:** Script `scripts/deploy_eb.ps1`, `scripts/e2e_test.py` và cú pháp AWS CLI rà soát SG/RDS/EB.
- **Phần sinh viên đã sửa / hoàn thiện:** Tự rà soát và thu hồi 2 IP lẻ cũ khỏi `agritrace-db-sg`, đóng gói & deploy phiên bản `v3` lên `agritrace-api-env` đạt `Health: Green`, tự bật lại Trigger SQS của Lambda qua CLI khi gặp lỗi bước 9, chạy pass `11/11` bước E2E, thực hiện Stop RDS cuối buổi và chụp bộ ảnh `06a`–`09`.
- **File kết quả:** `scripts/deploy_eb.ps1`, `scripts/e2e_test.py`, `evidence/week-3/06a`–`09`.
- **Commit lưu sản phẩm:** `acdc3fd`, `e1587e5`, `8c5fd10`.

---

## 8. KẾT LUẬN
Trong Tuần 3, nhóm đã hoàn tất tích hợp toàn bộ luồng nghiệp vụ **Agricultural Produce Marketplace (Phase 1)** trên Elastic Beanstalk (`v3`, `Health: Green`) kết nối RDS MySQL, S3, SQS, Lambda và SNS; vượt qua toàn bộ `11/11` bước kiểm thử E2E tự động; cứng hóa bảo mật Security Group (`agritrace-db-sg` chỉ mở `3306` từ `agritrace-app-sg`) và S3 `Block Public Access`; đồng thời dựng xong CloudWatch Dashboard + Alarms và chuẩn hóa các script IaC/Deployment.

Nhánh `week3` đã sẵn sàng merge sạch vào `main` để nhóm bước vào Tuần 4 hoàn thiện kiểm thử tổng thể, quay video demo `<= 10 phút`, thống kê Billing và cleanup toàn bộ tài nguyên trên AWS Learner Lab.

**Link GitHub tổng dự án:** https://github.com/TranNhuHung-code/agri-supply-chain-aws
