<div align="center">

# BÁO CÁO TIẾN ĐỘ TUẦN 4 (TỔNG KẾT PHASE 1)

**ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY**  
**SÀN GIAO DỊCH NÔNG SẢN KẾT NỐI NÔNG DÂN VÀ NGƯỜI MUA**  
*(Agricultural Produce Marketplace Connecting Farmers and Buyers)*

**Giảng viên hướng dẫn:** Huỳnh Xuân Phụng  
**Nhóm đề tài:** Domain Apps  
**Môi trường triển khai:** AWS Learner Lab — `us-east-1`  
**Giai đoạn báo cáo:** Tuần 4 — Kiểm thử tổng thể, Tối ưu & Báo cáo chi phí, Dọn dẹp tài nguyên, Báo cáo tổng kết & Video Demo  
*TP. Hồ Chí Minh, tháng 1 năm 2027*

</div>

| Mã số sinh viên | Họ và tên | Phụ trách chính Tuần 4 |
| :--- | :--- | :--- |
| `24110341` | **Võ Văn Thịnh** | Kiểm thử tổng thể cuối kỳ (`v7`, `11/11` E2E PASS, xác minh EB/Lambda), Phân tích chi phí & Ôn tập vấn đáp |
| `24110231` | **Trần Như Hưng** | Vá lỗi `cryptography`, Nâng cấp giao diện tiếng Việt `/ui` & `/trace`, Quay Video Demo, Cleanup AWS, `FINAL_REPORT.md` & `WORKLOG_WEEK4.md` |

---

## 1. MỤC TIÊU VÀ PHẠM VI TUẦN 4

### 1.1. Mục tiêu tuần 4
Hoàn tất trọn vẹn các yêu cầu cuối đợt của **Phase 1** theo đề bài:
1. **Overall Testing (Kiểm thử tổng thể):** Xác minh lại toàn bộ luồng ứng dụng trên URL Elastic Beanstalk phiên bản **`v7`** (gồm giao diện `/ui` tiếng Việt đủ 5 tính năng, `/trace/{lot_id}` QR, Lambda SQS Trigger `Enabled` và `scripts/e2e_test.py` đạt `11/11 PASS`).
2. **Demo Video (<= 10 phút):** Quay, kiểm tra và chia sẻ video demo thực tế trên AWS Learner Lab (`Account 2124-0435-8176`, `us-east-1`).
3. **Cost Optimization & Resource Cleanup:** Ghi nhận chính xác tổng chi phí cuối đợt (`Used $14.90 of $50.00`), phân tích nguyên nhân phát sinh và dọn dẹp hoàn toàn các tài nguyên phát sinh chi phí theo giờ (Terminate Elastic Beanstalk & Delete RDS MySQL), lưu minh chứng vào **`evidence/week-4/`**.
4. **Hồ sơ nộp cuối đợt:** Hoàn thiện `docs/FINAL_REPORT.md`, cập nhật `README.md`, lập `docs/WORKLOG_WEEK4.md` và chuẩn bị kiến thức cho buổi vấn đáp.

### 1.2. Công việc trọng tâm trong tuần
- **Võ Văn Thịnh (`24110341`):** Kiểm tra trạng thái hoạt động cuối kỳ của Elastic Beanstalk (`agritrace-api-env`, phiên bản `v7`, `Status: Ready`, `Health: Green`) và Lambda Event Source Mapping (`UUID: fa33b898-e10f-46b0-8e67-d69be28adad5`, `State: Enabled`); chạy kiểm thử hồi quy tổng thể `scripts/e2e_test.py` trên bản `v7` đạt **`ALL 11/11 E2E CHECKS PASSED`** (`LOT-E2E-BF1812`, `ORD-20261231-1E5492`, `CHAIN_OK=True`); đối chiếu phân tích chi phí và rà soát `docs/FINAL_REPORT.md`.
- **Trần Như Hưng (`24110231`):** Phát hiện và khắc phục triệt để lỗi xác thực `caching_sha2_password` (`cryptography`) khi RDS khởi động lại + lỗi EC2 bootstrap sau phiên Lab; nâng cấp giao diện `/ui` và `/trace/{lot_id}` sang tiếng Việt có dấu trực quan (triển khai lên Elastic Beanstalk phiên bản `v4`–`v7`); soạn kịch bản `docs/DEMO_SCRIPT.md`, quay và xuất bản `VideoDemo.mp4`; ghi nhận chi phí cuối đợt **`$14.90 / $50.00` (`29.8%`)**; thực hiện Cleanup Terminate `agritrace-api-env` và Delete `agritrace-db`; hoàn thiện `README.md`, `docs/FINAL_REPORT.md` và `docs/WORKLOG_WEEK4.md`.
- **Phạm vi tuần 4:** Hoàn thành 100% sản phẩm bàn giao Phase 1 trên GitHub (`main`), đã dọn dẹp sạch tài nguyên tốn phí trên AWS Learner Lab.

---

## 2. KẾT QUẢ THỰC HIỆN — VÕ VĂN THỊNH
**Vai trò:** Kiểm thử tổng thể cuối kỳ (`v7`), Xác minh trạng thái hạ tầng, Phân tích chi phí & Ôn tập vấn đáp.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 2.1. Nhiệm vụ 1 — Kiểm tra trạng thái hạ tầng cuối kỳ trước quay Demo (2.0 giờ)
Sử dụng AWS CLI trên CloudShell xác nhận đồng bộ trạng thái sẵn sàng của các dịch vụ cốt lõi sau khi triển khai bản giao diện mới `v7`:
- **AWS Lambda (`agritrace-event-processor`):** Event Source Mapping `fa33b898-e10f-46b0-8e67-d69be28adad5` ở trạng thái **`Enabled`**.
- **Elastic Beanstalk (`agritrace-api-env`):** Phiên bản **`v7`**, **`Status: Ready`**, **`Health: Green`**, URL `agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com`.
- **Minh chứng GitHub:** `evidence/week-4/02-eb-rds-final-healthy.png`

### 2.2. Nhiệm vụ 2 — Chạy kiểm thử hồi quy tổng thể (Overall E2E Test) trên `v7` (2.5 giờ)
Thực thi `python scripts/e2e_test.py` trực tiếp lên URL Elastic Beanstalk `v7` sau khi vá `cryptography` và nâng cấp giao diện tiếng Việt, xác nhận **`ALL 11/11 E2E CHECKS PASSED`**:
- Tạo `seller_id=5`, `lot_id=LOT-E2E-BF1812`, `product_id=4` (`Winter-Spring`, `count=4`).
- Upload ảnh `products/4/7014f4a2_e2e_BF1812.png` lên S3 và kiểm tra Presigned URL trả `HTTP 200`.
- Ghi 2 sự kiện SHA-256 (`last_hash=c487cc0adda5e87f...`), đặt đơn `ORD-20261231-1E5492` trừ tồn kho RDS còn `45.0kg`, xác nhận Lambda ghi biên nhận S3 (`s3_receipts=1`), kiểm tra `/lots/{lot_id}/qr` (`200`) & `/trace/{lot_id}` (`200`, `CHAIN_OK=True`) và đánh giá người bán (`avg_score=5.0`, `total=1`).
- **Minh chứng GitHub:** `evidence/week-4/01-e2e-final-pass.png`

### 2.3. Nhiệm vụ 3 — Đối chiếu phân tích chi phí và rà soát Báo cáo tổng kết (2.0 giờ)
- Rà soát tổng chi phí cuối đợt **`$14.90 / $50.00` (29.8%)**, đối chiếu nguyên nhân phát sinh chính (RDS tự bật sau 7 ngày, Auto Scaling giữ EC2 chạy nền) và kiểm tra tính nhất quán giữa mã nguồn, Video Demo và `docs/FINAL_REPORT.md` + `README.md`.

### 2.4. Nhiệm vụ 4 — Chuẩn bị kiến thức và giải trình vấn đáp (2.0 giờ)
- Hệ thống hóa các nội dung phụ trách để giải thích chi tiết tại buổi vấn đáp: thiết kế 7 bảng MySQL trên RDS, cấu hình Security Group cổng `3306`, luồng CRUD của `marketplace.py`, cơ chế đóng gói Linux `.zip` trên Elastic Beanstalk (`LabInstanceProfile`) và kịch bản E2E 11 bước.

---

## 3. KẾT QUẢ THỰC HIỆN — TRẦN NHƯ HƯNG
**Vai trò:** Khắc phục sự cố cuối đợt, Nâng cấp giao diện tiếng Việt, Quay Video Demo, Resource Cleanup & Hoàn thiện Báo cáo.  
**Khối lượng kế hoạch:** 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

### 3.1. Nhiệm vụ 1 — Khắc phục sự cố triển khai, vá `cryptography` và nâng cấp giao diện tiếng Việt (2.5 giờ)
- **Xử lý sự cố thực tế trước buổi quay Demo:**
  - Chẩn đoán qua Elastic Beanstalk Events & Enhanced Health phát hiện máy EC2 `i-00d536ff6f64d70dc` bị kẹt `No Data` do Auto Scaling tạo đúng lúc phiên Lab tắt → thay máy EC2 mới khi Lab đang chạy để khôi phục môi trường `Ok`.
  - Đọc CloudWatch Log `/aws/elasticbeanstalk/agritrace-api-env/var/log/web.stdout.log` phát hiện `RuntimeError: 'cryptography' package is required for sha256_password or caching_sha2_password auth methods` khi RDS MySQL vừa khởi động lại → bổ sung `cryptography` vào `app/requirements.txt` (commit `66fdf1b`, `d6c2fbf`) và triển khai bản `v4`, khắc phục triệt để lỗi kết nối RDS.
- **Nâng cấp giao diện tiếng Việt có dấu:** Cập nhật cả `/ui` và `/trace/{lot_id}` trong `app/routers/orders_qr.py` (commit `26ba274`) theo tông xanh nông sản hiện đại, hỗ trợ nút lọc nhanh mùa vụ, thông báo trực quan và giữ nguyên `CHAIN_OK` cho E2E.
- **Minh chứng GitHub:** `evidence/week-4/03-eb-ui-5-features.png`, `evidence/week-4/04-eb-qr-traceability.png`

### 3.2. Nhiệm vụ 2 — Lập kịch bản và quay Video Demo <= 10 phút (2.5 giờ)
- Soạn kịch bản chi tiết 5 phân cảnh trong `docs/DEMO_SCRIPT.md` và quay hoàn chỉnh `VideoDemo.mp4` trực tiếp trên AWS Console (`2124-0435-8176`, `us-east-1`), URL Elastic Beanstalk thật (`/ui`, `/trace/...`), Gmail SNS, Terminal chạy `scripts/e2e_test.py`, CloudWatch Dashboard/Alarms và trang chi phí Learner Lab.
- Đã kiểm tra quyền truy cập công khai trên Google Drive (mở trực tiếp không cần đăng nhập, câu kết thúc ở `9:41`, đáp ứng yêu cầu `<= 10 phút`).
- **Link Video Demo:** https://drive.google.com/file/d/17kU9JmSZCmfmeMDvyeh5XUyJ1nSEknjv/view?usp=sharing

### 3.3. Nhiệm vụ 3 — Ghi nhận chi phí cuối đợt và thực hiện Resource Cleanup trên AWS (2.0 giờ)
- Chụp ảnh ngân sách cuối đợt lúc `07:10` ngày `01/01/2027`: **`Used $14.9 of $50`** (`29.8%`).
- Thực hiện dọn dẹp dứt điểm các tài nguyên tốn phí theo giờ ngay sau khi quay xong Video Demo:
  1. **Elastic Beanstalk (`agritrace-api-env`):** Thực hiện `Terminate environment` → xác nhận `Environment successfully terminated.` lúc `07:16` ngày `01/01/2027` (giải phóng luôn EC2 & Elastic IP).
  2. **Amazon RDS (`agritrace-db`):** Thực hiện `Delete DB instance` (bỏ tick `Create final snapshot` và xác nhận xóa automated backups) → xác nhận `Successfully deleted DB instance agritrace-db` lúc `07:18` ngày `01/01/2027`.
  3. Giữ nguyên các tài nguyên Serverless (`S3`, `SQS`, `Lambda`, `SNS`, `CloudWatch` stacks `agritrace-foundation` & `agritrace-monitoring`) với chi phí nền `~$0/ngày` và bấm `End Lab`.
- **Minh chứng GitHub:** `evidence/week-4/05-final-cost-budget.png`, `evidence/week-4/06-cleanup-eb-terminated.png`, `evidence/week-4/07-cleanup-rds-ec2.png`

### 3.4. Nhiệm vụ 4 — Hoàn thiện Báo cáo tổng kết Phase 1, `README.md` và `WORKLOG_WEEK4.md` (2.0 giờ)
- Viết hoàn chỉnh `docs/FINAL_REPORT.md` (tổng hợp đủ 8 phần: Tổng quan, Kiến trúc, Bảo mật/Monitoring/IaC, Kết quả E2E, Chi phí `$14.90/$50` & Cleanup, Khai báo AI 4 tuần, Định hướng Phase 2/3/Research SHA-256).
- Cập nhật `README.md` gắn link Video Demo, mục lục 4 tuần và chi phí cuối đợt; lập `docs/WORKLOG_WEEK4.md` và chuẩn bị ôn tập vấn đáp.

---

## 4. HỌP NHÓM VÀ TỔNG KẾT / BÀN GIAO PHASE 1
- **Thành viên tham gia:** Võ Văn Thịnh, Trần Như Hưng.
- **Nội dung:** Rà soát các sự cố phát sinh trước giờ quay Demo, chạy lại kiểm thử hồi quy `v7`, kiểm tra video hoàn thiện, đối chiếu chi phí cuối đợt và chốt hồ sơ bàn giao trên nhánh `main`.

### 4.1. Khó khăn nhóm gặp phải
1. **Lỗi `No Data` trên Elastic Beanstalk sau phiên `End Lab`:** Auto Scaling thay máy EC2 khi phiên Lab đang tắt khiến máy mới chạy rỗng không khởi chạy Nginx/FastAPI.
2. **Lỗi `500 Internal Server Error` do thiếu gói `cryptography`:** Khi RDS MySQL 8 khởi động lại sau chu kỳ Stop, cache `caching_sha2_password` bị xóa sạch khiến `pymysql` yêu cầu gói `cryptography` để mã hóa mật khẩu.
3. **Cảnh báo `Warning` của Elastic Beanstalk với `LabRole`:** Enhanced Health đôi lúc báo thiếu quyền truy cập Auto Scaling từ `LabRole` mặc định của Learner Lab dù ứng dụng chạy bình thường.
4. **Chi phí tăng lên `$14.90` do tài nguyên chạy nền:** Auto Scaling giữ EC2 chạy gần 6 ngày và RDS tự khởi động lại sau 7 ngày Stop.

### 4.2. Nhóm đã xử lý như thế nào
| Vấn đề | Cách xử lý thực tế |
| :--- | :--- |
| Máy EC2 rỗng `No Data` sau `End Lab` | Terminate instance rỗng trong lúc Lab đang bật để Auto Scaling dựng máy mới sạch sẽ tự cài bản mới nhất |
| Thiếu `cryptography` cho MySQL 8 | Bổ sung `cryptography` vào `app/requirements.txt` và deploy phiên bản mới trên EB (`v4`–`v7`), chạy lại E2E pass `11/11` |
| Warning Auto Scaling từ `LabRole` | Xác minh `/health`, `/ui` và `describe-environments` (`Health: Green`) hoạt động bình thường, giữ nguyên `LabRole` đúng quy định và giải trình rõ |
| Chi phí nền `$14.90 / $50` | Ghi nhận trung thực, thực hiện **Terminate EB** và **Delete RDS** (không giữ snapshot) ngay sau khi quay xong Video Demo để khóa chi phí ở `$14.90` |

### 4.3. Kết quả sau khi thống nhất
Toàn bộ sản phẩm bàn giao Phase 1 đã hoàn chỉnh: Video Demo trực tuyến (`VideoDemo.mp4`), báo cáo tổng kết `docs/FINAL_REPORT.md`, 4 báo cáo Worklog tuần, bộ mã nguồn/IaC/scripts đầy đủ trên GitHub và bộ ảnh minh chứng 4 tuần (đủ 7 ảnh Tuần 4 trong `evidence/week-4/`).

---

## 5. TỔNG HỢP CÔNG VIỆC VÀ MỨC HOÀN THÀNH TUẦN 4

### 5.1. Đối chiếu công việc với kế hoạch

**Võ Văn Thịnh (`24110341`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Kiểm tra trạng thái sẵn sàng EB `v7` (`Health: Green`) & Lambda SQS Trigger | 2.0 | Xác minh đồng bộ hạ tầng cuối kỳ (`02-eb-rds-final-healthy.png`) | Hoàn thành |
| 2 | Chạy kiểm thử hồi quy tổng thể `scripts/e2e_test.py` trên bản `v7` | 2.5 | `ALL 11/11 E2E CHECKS PASSED` (`LOT-E2E-BF1812`, `01-e2e-final-pass.png`) | Hoàn thành |
| 3 | Đối chiếu phân tích chi phí cuối đợt (`$14.90 / $50`) & rà soát báo cáo | 2.0 | Hoàn thiện và đồng kiểm chứng `FINAL_REPORT.md` & `README.md` | Hoàn thành |
| 4 | Hệ thống hóa tài liệu & ôn tập vấn đáp phần RDS/EB/Marketplace/E2E | 2.0 | Sẵn sàng giải thích toàn bộ cấu hình và mã nguồn phụ trách | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **8.5** | | **Hoàn thành 100%** |

**Trần Như Hưng (`24110231`)**

| STT | Nhiệm vụ | Giờ thực hiện | Kết quả đầu ra | Mức hoàn thành |
| :---: | :--- | :---: | :--- | :--- |
| 1 | Vá lỗi `cryptography`, sửa lỗi EC2 EB & nâng cấp giao diện tiếng Việt `/ui`, `/trace` | 2.5 | `app/requirements.txt`, `app/routers/orders_qr.py`, EB `v7`, ảnh `03`, `04` | Hoàn thành |
| 2 | Soạn `docs/DEMO_SCRIPT.md` & quay hoàn thiện Video Demo (`VideoDemo.mp4`) | 2.5 | Video Demo trên Google Drive (`<= 10 phút`) + `docs/DEMO_SCRIPT.md` | Hoàn thành |
| 3 | Chụp chi phí cuối đợt (`$14.90/$50`) & Resource Cleanup (Terminate EB, Delete RDS) | 2.0 | Ảnh `05-final-cost-budget.png`, `06-cleanup-eb-terminated.png`, `07-cleanup-rds-ec2.png` | Hoàn thành |
| 4 | Hoàn thiện `README.md`, `docs/FINAL_REPORT.md`, `docs/WORKLOG_WEEK4.md` & ôn vấn đáp | 2.0 | Bộ hồ sơ tổng kết Phase 1 hoàn chỉnh trên GitHub | Hoàn thành |
| **Tổng** | **04/04 nhiệm vụ chuyên môn** | **9.0** | | **Hoàn thành 100%** |

### 5.2. Thời lượng làm việc (Tuần 4 & Tổng 4 tuần)

| Thành viên | Tuần 1 | Tuần 2 | Tuần 3 | Tuần 4 | Tổng 4 tuần |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Võ Văn Thịnh** (`24110341`) | 9.0 giờ | 9.0 giờ | 9.0 giờ | **8.5 giờ** | **35.5 giờ** |
| **Trần Như Hưng** (`24110231`) | 9.5 giờ | 9.0 giờ | 9.0 giờ | **9.0 giờ** | **36.5 giờ** |

### 5.3. Danh mục file và minh chứng Tuần 4 trên GitHub

| Sinh viên phụ trách | Sản phẩm / Minh chứng | Liên kết trực tiếp |
| :--- | :--- | :--- |
| `24110231` – Trần Như Hưng | Vá gói `cryptography` & nâng cấp giao diện tiếng Việt `/ui`, `/trace` | `app/requirements.txt`, `app/routers/orders_qr.py` |
| `24110231` – Trần Như Hưng | Kịch bản Demo & Video Demo Phase 1 (<= 10 phút) | `docs/DEMO_SCRIPT.md`, [Google Drive Video (`VideoDemo.mp4`)](https://drive.google.com/file/d/17kU9JmSZCmfmeMDvyeh5XUyJ1nSEknjv/view?usp=sharing) |
| Cả nhóm | Báo cáo tổng kết Phase 1 & README cập nhật | `docs/FINAL_REPORT.md`, `README.md` |
| `24110341` – Võ Văn Thịnh | Minh chứng Kiểm thử hồi quy `11/11` E2E PASS & trạng thái EB `v7` / Lambda | `evidence/week-4/01-e2e-final-pass.png`, `02-eb-rds-final-healthy.png` |
| `24110231` – Trần Như Hưng | Minh chứng Web UI & QR Traceability trên URL EB thật | `evidence/week-4/03-eb-ui-5-features.png`, `04-eb-qr-traceability.png` |
| `24110231` – Trần Như Hưng | Minh chứng Chi phí cuối đợt (`$14.90/$50`) & Resource Cleanup | `evidence/week-4/05-final-cost-budget.png`, `06-cleanup-eb-terminated.png`, `07-cleanup-rds-ec2.png` |
| Cả nhóm | Báo cáo tiến độ và khai báo AI Tuần 4 | `docs/WORKLOG_WEEK4.md` |

---

## 6. ĐỊNH HƯỚNG SAU PHASE 1 (CHUYÊN ĐỀ LỚN)
Kết thúc 4 tuần Phase 1, toàn bộ mã nguồn và hạ tầng IaC (`iac/foundation.yaml`, `iac/monitoring.yaml`, `sql/schema.sql`, `scripts/`) được giữ nguyên làm nền tảng cho chuyên đề lớn **Transparent Agricultural Supply Chain**:
- **Phase 2:** Gắn dữ liệu cảm biến IoT nông trại (nhiệt độ, độ ẩm kho lạnh) vào từng `lot_id` qua cùng luồng SQS → Lambda → S3/RDS.
- **Phase 3:** Xây dựng bài toán dự báo giá và nhu cầu nông sản theo mùa vụ từ dữ liệu đơn hàng lịch sử.
- **Research:** Thiết kế thực nghiệm đo đạc trên AWS so sánh mô hình chuỗi băm nhẹ SHA-256 (Phase 1) với các mô hình sổ cái bất biến chống giả mạo về độ trễ, thông lượng và chi phí.

---

## 7. KHAI BÁO SỬ DỤNG AI TRONG TUẦN 4
**Công cụ:** Google Antigravity. **Model khai báo:** Gemini.  
Nhóm tiếp tục khai báo minh bạch vai trò hỗ trợ của AI trong Tuần 4: hỗ trợ chẩn đoán lỗi log `cryptography` / EC2 `No Data`, nâng cấp CSS/HTML tiếng Việt cho `/ui` & `/trace/{lot_id}`, gợi ý kịch bản Demo và tổng hợp bố cục `FINAL_REPORT.md` / `WORKLOG_WEEK4.md`.

### 7.1. Trần Như Hưng (`24110231`) — Hỗ trợ sửa lỗi triển khai, giao diện tiếng Việt, kịch bản Demo & Báo cáo
- **Prompt đã dùng:** Lên kế hoạch Tuần 4 và kịch bản quay Video Demo <= 10 phút; phân tích log Elastic Beanstalk (`No Data` và `RuntimeError: cryptography`); nâng cấp giao diện `/ui` và `/trace/{lot_id}` sang tiếng Việt có dấu; cập nhật `README.md`, soạn `docs/FINAL_REPORT.md` và `docs/WORKLOG_WEEK4.md` từ số liệu thực tế.
- **Nội dung AI tạo ra:** Kịch bản `docs/DEMO_SCRIPT.md`, mã HTML/CSS tiếng Việt trong `app/routers/orders_qr.py`, bản cập nhật `README.md`, `docs/FINAL_REPORT.md` và `docs/WORKLOG_WEEK4.md`.
- **Phần sinh viên đã sửa / hoàn thiện:** Tự xử lý Terminate EC2 rỗng và thêm `cryptography` vào `app/requirements.txt`, đóng gói & deploy phiên bản `v4`–`v7` lên Elastic Beanstalk, tự quay & xuất bản `VideoDemo.mp4` lên Google Drive, chụp ảnh chi phí `$14.90 / $50.00`, tự thao tác Terminate EB & Delete RDS và đối chiếu đủ 7 ảnh minh chứng `evidence/week-4/`.
- **File kết quả:** `app/requirements.txt`, `app/routers/orders_qr.py`, `README.md`, `docs/DEMO_SCRIPT.md`, `docs/FINAL_REPORT.md`, `docs/WORKLOG_WEEK4.md`, `evidence/week-4/03`–`07`.
- **Commit lưu sản phẩm:** `d6c2fbf`, `66fdf1b`, `26ba274` *(và commit chốt hồ sơ Tuần 4 trên `week4` -> `main`)*.

### 7.2. Võ Văn Thịnh (`24110341`) — Hỗ trợ kiểm thử tổng thể cuối kỳ và rà soát báo cáo
- **Prompt đã dùng:** Kiểm tra lệnh AWS CLI xác nhận trạng thái Elastic Beanstalk `v7` và Lambda Event Source Mapping trước khi chạy hồi quy `scripts/e2e_test.py`; đối chiếu bảng tổng hợp chi phí cuối đợt cho báo cáo tổng kết Phase 1.
- **Nội dung AI tạo ra:** Checklist rà soát cuối kỳ và gợi ý cấu trúc phân tích tối ưu chi phí.
- **Phần sinh viên đã sửa / hoàn thiện:** Tự chạy kiểm tra trạng thái EB `v7` (`Health: Green`) & Lambda Trigger (`Enabled`), thực thi `scripts/e2e_test.py` đạt `11/11 PASS` trên `v7`, chụp 2 ảnh `evidence/week-4/01`–`02` và đồng kiểm chứng `docs/FINAL_REPORT.md`, `docs/WORKLOG_WEEK4.md`.
- **File kết quả:** `evidence/week-4/01-e2e-final-pass.png`, `evidence/week-4/02-eb-rds-final-healthy.png`, đồng kiểm chứng `docs/FINAL_REPORT.md`, `docs/WORKLOG_WEEK4.md`.

---

## 8. KẾT LUẬN
Trong Tuần 4, nhóm đã hoàn tất toàn bộ các hạng mục cuối kỳ của **Phase 1 — Agricultural Produce Marketplace Connecting Farmers and Buyers**: nâng cấp hoàn thiện giao diện tiếng Việt, vá dứt điểm lỗi xác thực `cryptography` trên Elastic Beanstalk `v7`, chạy hồi quy đạt **`11/11` E2E PASS**, quay hoàn chỉnh **Video Demo (`VideoDemo.mp4`, <= 10 phút)**, báo cáo minh bạch chi phí cuối đợt (**`$14.90 / $50.00`** — 29.8% ngân sách), dọn dẹp sạch toàn bộ tài nguyên tính phí giờ chạy (`Terminate agritrace-api-env`, `Delete agritrace-db`), và hoàn thiện trọn bộ hồ sơ báo cáo trên GitHub sẵn sàng nộp bài và vấn đáp.

- **Link GitHub tổng dự án:** https://github.com/TranNhuHung-code/agri-supply-chain-aws
- **Link Video Demo (<= 10 phút):** https://drive.google.com/file/d/17kU9JmSZCmfmeMDvyeh5XUyJ1nSEknjv/view?usp=sharing
