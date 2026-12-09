# Ghi chú Kiến trúc & Ôn tập Vấn đáp (Tuần 1)

## 1. Luồng dữ liệu cần vẽ trên sơ đồ (Draw.io)
1. **User** gửi HTTP request tới **Elastic Beanstalk** (EC2 `t3.micro` trong Default VPC, gắn `LabInstanceProfile`).
2. **Elastic Beanstalk**:
   - Đọc/ghi dữ liệu lô hàng vào **Amazon RDS (MySQL `db.t3.micro`)** qua Security Group nội bộ (chỉ mở port `3306` từ SG của Beanstalk).
   - Lưu/tạo **Presigned URL** cho ảnh và chứng từ lên **Amazon S3** (Block Public Access = ON).
   - Đẩy sự kiện cập nhật trạng thái lô hàng (JSON + `event_hash`) vào **Amazon SQS**.
3. **AWS Lambda** (gắn `LabRole`) tự động được kích hoạt bởi **SQS** (`Event Source Mapping`):
   - Xác thực lại chữ ký băm **SHA-256**, lưu audit log lên **S3**, và xuất log ra **CloudWatch Logs**.
   - Publish thông báo/cảnh báo tới **Amazon SNS Topic** $\rightarrow$ gửi Email cho người quản lý.
4. **CloudWatch Alarm** theo dõi metric `Errors` của Lambda và báo động qua **SNS** nếu có lỗi.

## 2. Câu hỏi vấn đáp thường gặp
1. **Tại sao dùng SQS giữa Beanstalk và Lambda thay vì gọi Lambda trực tiếp?**
   - Để **tách rời (decouple)** luồng web và xử lý nền: nếu nhiều nông trại gửi sự kiện cùng lúc hoặc gửi email chậm, web vẫn phản hồi nhanh; nếu Lambda lỗi, SQS giữ lại tin nhắn và thử lại (retry / DLQ).
2. **Sự khác biệt giữa SQS và SNS trong kiến trúc này?**
   - **SQS** là hàng đợi (Queue, cơ chế *Pull*) để lưu giữ và điều phối công việc 1-1 cho Lambda xử lý ổn định.
   - **SNS** là dịch vụ phát tán (Pub/Sub, cơ chế *Push*) để gửi thông báo tức thì tới nhiều người nhận (Email/SMS).
3. **Tại sao không tạo IAM User/Role mới mà dùng `LabRole`?**
   - AWS Learner Lab giới hạn quyền IAM để đảm bảo an toàn môi trường lab; `LabRole` và `LabInstanceProfile` được cấp sẵn đủ quyền vận hành Beanstalk, Lambda, S3, SQS, SNS, CloudWatch.
4. **Phase 2, Phase 3 và Research kế thừa Phase 1 thế nào?**
   - **Phase 2 (IoT):** Cảm biến gửi nhiệt độ/độ ẩm vào cùng `agritrace-events-queue` $\rightarrow$ dùng lại Lambda & bảng RDS.
   - **Phase 3 (Forecasting):** Xuất dữ liệu từ RDS sang S3 để chạy mô hình dự báo nhu cầu/giá mùa vụ.
   - **Research (Tamper-proof):** Chuỗi `prev_hash` $\rightarrow$ `event_hash` (SHA-256) ở Phase 1 là mô hình đối chứng (baseline) để đo độ trễ/chi phí so với sổ cái bất biến/Blockchain trên AWS.
