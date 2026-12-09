# Weekly Worklog (Mỗi thành viên tối thiểu 8 giờ/tuần)

**Nhóm:**
- Thành viên 1 (A): `<Họ tên - MSSV>` — Vai trò chính: Infra/VPC, Elastic Beanstalk, RDS, Backend API, IaC
- Thành viên 2 (B): `<Họ tên - MSSV>` — Vai trò chính: S3, SQS, Lambda, SNS, CloudWatch, Diagram, Báo cáo & Demo

---

## Tuần 1: Học dịch vụ, Thiết kế kiến trúc, Dựng nền tảng & Tagging

| Ngày | Thành viên | Công việc thực hiện | Số giờ | Bằng chứng / Kết quả |
| :--- | :--- | :--- | :---: | :--- |
| | A | Đọc tài liệu Beanstalk, RDS, VPC/SG, LabRole; khởi tạo Git repo | | |
| | B | Đọc tài liệu S3, SQS, Lambda, SNS; vẽ sơ đồ kiến trúc Draw.io | | `docs/architecture.png` |
| | A | Kiểm tra Default VPC, tạo Security Groups, gắn Tags `Project`/`Owner` | | `evidence/week1/` |
| | B | Tạo S3 Bucket, SQS Queue, SNS Topic (confirm email), gắn Tags | | `evidence/week1/` |

- **Tổng giờ Tuần 1:** A = `.../8h` | B = `.../8h`

---

## Tuần 2: Triển khai tính năng cốt lõi & Kiểm thử từng thành phần

| Ngày | Thành viên | Công việc thực hiện | Số giờ | Bằng chứng / Kết quả |
| :--- | :--- | :--- | :---: | :--- |
| | A | Dựng RDS MySQL (`db.t3.micro`), chạy `sql/schema.sql`, test kết nối | | `evidence/week2/` |
| | A | Deploy FastAPI lên Elastic Beanstalk (`LabInstanceProfile`), test `/lots` | | `evidence/week2/` |
| | B | Cấu hình upload chứng từ S3 Presigned URL & đẩy sự kiện vào SQS | | `evidence/week2/` |
| | B | Deploy Lambda (`LabRole`) đọc SQS, tính hash SHA-256 & gửi SNS | | `evidence/week2/` |

- **Tổng giờ Tuần 2:** A = `.../8h` | B = `.../8h`

---

## Tuần 3: Tích hợp, Bảo mật, CloudWatch & IaC

| Ngày | Thành viên | Công việc thực hiện | Số giờ | Bằng chứng / Kết quả |
| :--- | :--- | :--- | :---: | :--- |
| | A + B | Tích hợp end-to-end toàn luồng Web -> RDS/S3/SQS -> Lambda -> SNS | | `evidence/week3/` |
| | A | Rà soát bảo mật SG (RDS chỉ mở từ Beanstalk SG), kiểm tra biến môi trường | | `evidence/week3/` |
| | B | Cấu hình CloudWatch Logs & Alarm (`Errors >= 1`) | | `evidence/week3/` |
| | A | Kiểm thử triển khai lại nền tảng qua `iac/foundation.yaml` | | `iac/foundation.yaml` |

- **Tổng giờ Tuần 3:** A = `.../8h` | B = `.../8h`

---

## Tuần 4: Test tổng thể, Tối ưu chi phí, Dọn dẹp, Báo cáo & Demo

| Ngày | Thành viên | Công việc thực hiện | Số giờ | Bằng chứng / Kết quả |
| :--- | :--- | :--- | :---: | :--- |
| | A + B | Chạy kiểm thử tổng thể & quay video demo (<= 10 phút) | | Link video demo |
| | A + B | Kiểm tra AWS Billing/Cost, dọn dẹp RDS & Beanstalk (cleanup) | | `evidence/week4/` |
| | A + B | Hoàn thiện báo cáo cuối kỳ, bảng AI Usage & chuẩn bị vấn đáp | | `docs/` |

- **Tổng giờ Tuần 4:** A = `.../8h` | B = `.../8h`
