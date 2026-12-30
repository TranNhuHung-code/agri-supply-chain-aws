# KỊCH BẢN QUAY VIDEO DEMO PHASE 1 (MỤC TIÊU: 8 PHÚT 30 GIÂY — TỐI ĐA 10 PHÚT)

- **Đề tài:** *Agricultural Produce Marketplace Connecting Farmers and Buyers* (`Group: Domain Apps`)
- **GVHD:** Huỳnh Xuân Phụng
- **Thành viên:** Võ Văn Thịnh (`24110341`) & Trần Như Hưng (`24110231`)
- **Môi trường quay:** AWS Account `2124-0435-8176` | Region `us-east-1` | Public URL: `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com`

---

## 1. Checklist chuẩn bị trước khi bấm Record (5 phút)
1. **Bật dịch vụ AWS:**
   - Bấm **Start Lab** trên AWS Learner Lab.
   - Vào **RDS → `agritrace-db`**: đảm bảo trạng thái **`Available`** *(nếu đang `Stopped` thì bấm **Start** và đợi ~5 phút)*.
   - Vào **Lambda → `agritrace-event-processor` → Configuration → Triggers**: đảm bảo `SQS: agritrace-events-queue` đang **`Enabled`**.
   - Mở `/health` xác nhận: `{"status":"ok","region":"us-east-1","db_configured":true,"s3_configured":true,"sqs_configured":true}`.
2. **Môi trường quay:**
   - Quay `1080p`, `30fps` (OBS Studio / Clipchamp / Zoom), giữ thanh Taskbar Windows hiển thị ngày giờ, tắt thông báo Zalo/Messenger.
   - Để sẵn 1 file ảnh nông sản (`.jpg`/`.png`) trên Desktop để chọn upload nhanh.
3. **Mở sẵn 8 tab trình duyệt từ trái sang phải:**
   - **Tab 1:** GitHub repo (`https://github.com/TranNhuHung-code/agri-supply-chain-aws`) & ảnh `docs/architecture.png`
   - **Tab 2:** CloudFormation Stacks (`agritrace-foundation`, `agritrace-monitoring`)
   - **Tab 3:** RDS `agritrace-db` / Elastic Beanstalk `agritrace-api-env` / S3 `agritrace-docs-24110341-24110231-us-east-1`
   - **Tab 4:** Web UI `http://agritrace-api-env.eba-69zgdm89.us-east-1.elasticbeanstalk.com/ui`
   - **Tab 5:** Link S3 Object URL trực tiếp (hiện lỗi `403 AccessDenied` để minh họa bảo mật)
   - **Tab 6:** Gmail (`24110231@student.hcmute.edu.vn`)
   - **Tab 7:** CloudWatch Dashboard `AgriMarketplace-Monitoring` & CloudWatch Alarms (3 Alarms)
   - **Tab 8:** Trang AWS Learner Lab hiển thị `Used $ / $100`
4. **Terminal:** Mở sẵn PowerShell tại `d:\Cong nghe phan mem\agri-supply-chain-aws`, gõ sẵn `python scripts/e2e_test.py` (chưa bấm Enter).

---

## 2. Storyboard & Lời thoại chi tiết từng phân cảnh

| Phân cảnh | Thời lượng | Màn hình | Người trình bày | Nội dung thao tác & Lời thoại chính |
| :--- | :---: | :--- | :---: | :--- |
| **Cảnh 1 — Giới thiệu & Kiến trúc** | `0:00 – 1:00` | Tab 1 (`GitHub` & `architecture.png`) | Hưng *(hoặc cả 2)* | Chào thầy, giới thiệu nhóm 2 thành viên (Võ Văn Thịnh `24110341`, Trần Như Hưng `24110231`) và đề tài *Agricultural Produce Marketplace Connecting Farmers and Buyers* (Domain Apps). Chỉ nhanh sơ đồ kiến trúc: 6 dịch vụ AWS bắt buộc (Elastic Beanstalk, RDS MySQL, S3, SQS, Lambda, SNS) + CloudWatch trên `us-east-1`, tuân thủ `LabRole`/`LabInstanceProfile`, đặt Lambda ngoài VPC để tránh chi phí NAT Gateway. |
| **Cảnh 2 — Hạ tầng AWS & Bảo mật** | `1:00 – 2:15` | Tab 2 & Tab 3 (`CFN`, `RDS`, `EB`, `S3`) | Thịnh *(hoặc Hưng)* | Chỉ góc phải Console rõ Account `2124-0435-8176` & Region `us-east-1`. Show 2 CloudFormation stack `agritrace-foundation` & `agritrace-monitoring` (`CREATE_COMPLETE`). Show RDS `agritrace-db` (`db.t3.micro`, gắn `agritrace-db-sg` chỉ mở cổng `3306` từ `agritrace-app-sg`), Elastic Beanstalk `agritrace-api-env` (`v3`, `Green`), và S3 bật Block Public Access + Versioning + Tags `Project`/`Owner`. |
| **Cảnh 3A — Listings & S3 Photos** | `2:15 – 3:30` | Tab 4 (`/ui`) & Tab 5 (`S3 403`) | Hưng | **1. Seasonal Listings:** Lọc mùa `Winter-Spring` trên `/ui` → hiện sản phẩm từ RDS kèm ảnh S3 Presigned URL và tồn kho.<br>**2. Photos on S3:** Upload 1 ảnh nông sản mới → ảnh hiển thị ngay qua Presigned URL; mở nhanh Tab 5 chứng minh truy cập Object URL trực tiếp bị S3 chặn `403 AccessDenied`. |
| **Cảnh 3B — Orders via SQS -> Lambda -> SNS** | `3:30 – 4:30` | Tab 4 (`/ui`) & Tab 6 (`Gmail`) | Hưng | **3. Orders via SQS:** Bấm **Đặt hàng qua SQS** → hiện `order_id`, `sqs_message_id`, tồn kho RDS giảm tự động. Đợi 3–5 giây bấm **Kiểm tra biên nhận S3 (Lambda)** → hiện `lambda_processed: true` và file JSON trong `orders/`. Chuyển sang Tab 6 (Gmail) mở email `[AgriMarketplace] New Order #...` từ AWS SNS. |
| **Cảnh 3C — QR Traceability & Seller Ratings** | `4:30 – 5:45` | Tab 4 (`/ui`) & `/trace/...` | Hưng | **4. QR Traceability & SHA-256:** Bấm **Tạo mã QR & Mở trang Trace** → mở `/trace/LOT-...` hiện `lot info`, `harvest_date`, ảnh S3, lịch sử chặng & nhãn `CHAIN_OK`. Giải thích nhanh chuỗi băm `prev_hash`/`event_hash` SHA-256 và cảnh báo `HASH_MISMATCH_ALERT` qua SNS.<br>**5. Seller Ratings:** Chấm 5 sao + nhận xét → bấm **Gửi đánh giá** → bấm **Xem điểm TB** hiện `avg_score` từ RDS. |
| **Cảnh 4 — E2E Automation & CloudWatch** | `5:45 – 7:15` | Terminal & Tab 7 (`CloudWatch`) | Thịnh | Chuyển qua Terminal bấm Enter chạy `python scripts/e2e_test.py` → sau ~15 giây hiện **`ALL 11/11 E2E CHECKS PASSED`** trên URL EB thật. Mở Tab 7: bấm Refresh **CloudWatch Dashboard (`AgriMarketplace-Monitoring`)** thấy đủ 4 biểu đồ (Lambda, SQS/DLQ, RDS, EB) và show **3 Alarms** gắn SNS. |
| **Cảnh 5 — Chi phí, Cleanup & Phase 2–3** | `7:15 – 8:30` | Tab 8 (`Budget`) & Tab 1 | Hưng *(hoặc cả 2)* | Show `Used $ / $100` trên AWS Learner Lab, tóm tắt tối ưu chi phí (`db.t3.micro`, Stop RDS sau mỗi buổi, Serverless pay-per-use) và xác nhận dọn dẹp tài nguyên ngay sau khi quay video. Trình bày định hướng chuyên đề lớn *Transparent Agricultural Supply Chain*: Phase 2 (IoT farming data gắn vào lot), Phase 3 (dự báo giá/nhu cầu mùa vụ), Research (mô hình truy xuất chống giả mạo SHA-256 và thực nghiệm đo đạc trên AWS). Cảm ơn thầy và kết thúc. |

---

## 3. Lưu ý sau khi quay xong Video
- Xem lại toàn bộ video: kiểm tra **âm thanh rõ**, **chữ đọc được**, **tổng thời lượng <= 10:00**.
- Chỉ thực hiện **Resource Cleanup (Terminate EB, Stop/Delete RDS)** **SAU KHI** đã kiểm tra xong file video đạt yêu cầu!
- Xuất video `.mp4`, tải lên Google Drive (quyền *Anyone with the link can view*) hoặc YouTube (*Unlisted*) rồi dán link vào `README.md` và `docs/FINAL_REPORT.md`.
