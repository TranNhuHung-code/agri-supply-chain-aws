<div align="center">
BÁO CÁO TIẾN ĐỘ TUẦN 1
ĐỒ ÁN ĐIỆN TOÁN ĐÁM MÂY
HỆ THỐNG TRUY XUẤT NGUỒN GỐC NÔNG SẢN MINH BẠCH (TRANSPARENT AGRICULTURAL SUPPLY CHAIN — PHASE 1)
Giảng viên hướng dẫn: Huỳnh Xuân Phụng
Nhóm đề tài: Transparent Agricultural Supply Chain (Phase 1)
Môi trường triển khai: AWS Learner Lab — us-east-1
Giai đoạn báo cáo: Tuần 1 — Thiết kế kiến trúc, Dựng nền tảng AWS & Tagging

Mã số sinh viên	Họ và tên	Phụ trách
<24110341 / 24110231>	Võ Văn Thịnh	Hạ tầng (VPC/SG), Elastic Beanstalk, RDS MySQL, Backend API & IaC
<24110231 / 24110341>	Trần Như Hưng	Lưu trữ & Sự kiện (S3, SQS, Lambda, SNS), CloudWatch, Sơ đồ & Báo cáo
TP. Hồ Chí Minh, tháng 12 năm 2026

</div>
1. MỤC TIÊU VÀ PHẠM VI TUẦN 1
1.1. Mục tiêu hệ thống
Xây dựng nền tảng cho hệ thống truy xuất nguồn gốc nông sản minh bạch (Phase 1) trên AWS Learner Lab (us-east-1), sử dụng kiến trúc kết hợp Web API (Elastic Beanstalk và RDS MySQL) và xử lý bất đồng bộ hướng sự kiện (S3, SQS, Lambda, SNS và CloudWatch), làm cơ sở cho định hướng mở rộng IoT (Phase 2), dự báo mùa vụ (Phase 3) và đối chứng chống giả mạo bằng chuỗi băm SHA-256 (Research).

1.2. Công việc trọng tâm trong tuần
Võ Văn Thịnh (Thành viên 1 - A) phụ trách nghiên cứu Elastic Beanstalk, RDS, VPC/Security Group và LabRole; kiểm tra Default VPC và tạo 2 Security Groups (agritrace-app-sg, agritrace-db-sg) kèm Tags; rà soát bộ khung app/, sql/schema.sql, iac/foundation.yaml; chạy thử FastAPI ở local (/health, /docs).
Trần Như Hưng (Thành viên 2 - B) phụ trách nghiên cứu S3, SQS, Lambda, SNS, CloudWatch; khởi tạo repo GitHub; thiết kế sơ đồ kiến trúc Draw.io (docs/architecture.drawio, docs/architecture.png); triển khai CloudFormation iac/foundation.yaml tạo S3, SQS, SNS, Lambda, CloudWatch Alarm; kiểm tra LabRole và gắn Tags Project/Owner; kiểm thử luồng SQS -> Lambda -> S3/SNS.
Phạm vi tuần 1: Nhóm hoàn thành thiết kế kiến trúc, chuẩn bị bộ khung mã nguồn, lược đồ SQL và template CloudFormation, dựng xong lớp hạ tầng nền (S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm, Security Groups) trên AWS Learner Lab. Các phần RDS MySQL, triển khai Elastic Beanstalk và tích hợp toàn luồng End-to-End sẽ được thực hiện ở Tuần 2 và Tuần 3 theo đúng kế hoạch 4 tuần.

2. KẾT QUẢ THỰC HIỆN — VÕ VĂN THỊNH 
Vai trò: Hạ tầng (VPC/SG), Elastic Beanstalk, RDS MySQL, Backend API & IaC. Khối lượng kế hoạch: 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

2.1. Nhiệm vụ 1 — Nghiên cứu dịch vụ AWS nền tảng (2.5 giờ)
Thịnh tìm hiểu cơ chế hoạt động và các giới hạn bắt buộc trong AWS Learner Lab đối với Elastic Beanstalk (LabInstanceProfile), Amazon RDS MySQL (db.t3.micro), Default VPC / Security Groups và IAM LabRole.
Các ràng buộc được nắm rõ để áp dụng xuyên suốt dự án: chỉ sử dụng Region us-east-1 hoặc us-west-2, không tạo IAM User hoặc IAM Role mới, gắn đầy đủ tags Project và Owner cho mọi tài nguyên, dừng hoặc xóa tài nguyên tốn phí sau mỗi buổi thực hành.

2.2. Nhiệm vụ 2 — Rà soát bộ khung Backend, SQL và chuẩn hóa Git (2 giờ)
Sản phẩm: app/main.py, app/db.py, app/Procfile, app/requirements.txt, sql/schema.sql, .gitignore, .env.example.

Thịnh rà soát 3 bảng dữ liệu trong sql/schema.sql gồm lots, supply_chain_events (chứa cặp prev_hash và event_hash độ dài CHAR(64) phục vụ chuỗi băm SHA-256) và certificates.
Thịnh kiểm tra cấu trúc FastAPI (các endpoint POST /lots, GET /lots/{lot_id}, POST /lots/{lot_id}/events, POST /lots/{lot_id}/certificates), cấu hình Gunicorn kết hợp Uvicorn trong app/Procfile, đồng thời rà soát cấu hình .gitignore và .env.example để tránh lộ mật khẩu cơ sở dữ liệu lên GitHub.

2.3. Nhiệm vụ 3 — Xác nhận SNS, Test nóng SQS -> Lambda -> S3/SNS và lập Worklog (1.5 giờ)
Hưng thực hiện xác nhận Email Subscription trên SNS (Confirmed), gửi tin nhắn thử vào hàng đợi agritrace-events-queue để kiểm tra Lambda ghi file vào S3 (audit-logs/...), xuất log ra CloudWatch Logs và gửi thông báo qua SNS.

Minh chứng GitHub: <Bổ sung ảnh SNS Confirmed, SQS/S3/CloudWatch Logs test và Email -> evidence/week1/...>.

2.4. Nhiệm vụ 4 — Chạy thử FastAPI ở local và rà soát iac/foundation.yaml (1.5 giờ)
Thịnh thiết lập môi trường Python local trong thư mục app/, chạy lệnh uvicorn main:app --reload --port 8000 để kiểm tra endpoint /health và giao diện Swagger UI tại /docs.
Ngoài ra, Thịnh rà soát template iac/foundation.yaml và ghi nhận điểm cần cập nhật ở Tuần 2–3: đồng bộ hàm kiểm tra băm verify_event_hash từ lambda/event_processor/lambda_function.py vào code Lambda triển khai thực tế trên AWS.

Minh chứng GitHub: <Bổ sung ảnh chụp màn hình Swagger UI /docs -> evidence/week1/06-fastapi-local-docs.png>.

Kết quả phần Thịnh: Đang hoàn thiện <.../4> nhiệm vụ đã phân công, tổng <.../8> giờ.

3. KẾT QUẢ THỰC HIỆN — TRẦN NHƯ HƯNG 
Vai trò: S3, SQS, Lambda, SNS, CloudWatch, Sơ đồ kiến trúc, Worklog & Báo cáo/Demo. Khối lượng kế hoạch: 04 nhiệm vụ chuyên môn, tối thiểu 8 giờ.

3.1. Nhiệm vụ 1 — Nghiên cứu dịch vụ Serverless và khởi tạo GitHub repository (2.5 giờ)
Hưng tìm hiểu Amazon S3 (Block Public Access, Versioning, Presigned URL), Amazon SQS (Queue và Dead-Letter Queue), AWS Lambda (LabRole), Amazon SNS (Email Subscription) và CloudWatch Logs/Alarms.
Hưng khởi tạo repository TranNhuHung-code/agri-supply-chain-aws (commit 58d474a và 22bc356), tổ chức cấu trúc thư mục app/, lambda/, iac/, sql/, docs/ và evidence/week1-4/.

3.2. Nhiệm vụ 2 — Thiết kế và vẽ sơ đồ kiến trúc trên Draw.io (2.5 giờ)
Sản phẩm: docs/architecture.drawio, docs/architecture.png, docs/ARCHITECTURE_NOTES.md.

Hưng thiết kế sơ đồ luồng dữ liệu 12 bước trên nền us-east-1, thể hiện rõ ranh giới Default VPC (Elastic Beanstalk và RDS MySQL), các dịch vụ managed/serverless (S3, SQS, Lambda, SNS, CloudWatch), cùng bộ Tags và LabRole/LabInstanceProfile.

3.3. Nhiệm vụ 3 — Triển khai iac/foundation.yaml trên AWS Learner Lab (1.5 giờ)
Sản phẩm: Stack CloudFormation agritrace-foundation đạt trạng thái CREATE_COMPLETE lúc 09:51:33 UTC+0700 ngày 10/12/2026 tại Region us-east-1.

Tài nguyên	Tên / Output thực tế trên AWS	Ghi chú kiểm chứng
IAM Role	LabRole và LabInstanceProfile	Sử dụng role có sẵn của Learner Lab (212404358176)
S3 Bucket	agritrace-docs-24110341-24110231-us-east-1	Block Public Access ON, Versioning Enabled, đủ Tags
SQS Queue và DLQ	agritrace-events-queue và agritrace-events-dlq	maxReceiveCount = 3, gắn trigger tới Lambda
SNS Topic	agritrace-alerts-topic	Đã tạo Email Subscription
AWS Lambda	agritrace-event-processor	Runtime python3.12, gắn LabRole
CloudWatch Alarm	agritrace-lambda-errors-alarm	Theo dõi Errors >= 1, cảnh báo qua SNS

Minh chứng GitHub: evidence/week1/01-iam-labrole.png, evidence/week1/02-cloudformation-outputs.png, evidence/week1/04-s3-bucket-tags.png.

3.4. Nhiệm vụ 4 — Kiểm tra Default VPC, tạo 2 Security Groups và gắn Tags (2 giờ)
Kiểm tra Default VPC trên us-east-1 (Account ID 2124-0435-8176) và cấu hình 2 Security Groups để tách biệt tầng ứng dụng và tầng cơ sở dữ liệu.

Thành phần	ID / Tên tài nguyên	Cấu hình / vai trò
Default VPC	vpc-06026408b78336e74	CIDR 172.31.0.0/16 tại us-east-1
App Security Group	agritrace-app-sg (sg-0e79a40637607e2b4)	Cho phép truy cập HTTP cho ứng dụng Elastic Beanstalk
DB Security Group	agritrace-db-sg (sg-01097cbfb11983563)	Chỉ mở cổng MySQL 3306 từ nguồn agritrace-app-sg
Tags	Project / Owner	AgriSupplyChain-Phase1 / VoVanThinh-TranNhuHung

Minh chứng GitHub: <Bổ sung ảnh SNS Confirmed, SQS/S3/CloudWatch Logs test và Email -> evidence/week1/...>.

Kết quả phần Hưng: Đang hoàn thiện <.../4> nhiệm vụ đã phân công, tổng <.../8> giờ.

4. HỌP NHÓM VÀ THỐNG NHẤT KIẾN TRÚC / TÍCH HỢP
Thành viên tham gia: Võ Văn Thịnh, Trần Như Hưng.
Nội dung: Thảo luận phân công Backend/Infra và Serverless/Docs, rà soát luồng dữ liệu Phase 1 và giải pháp phối hợp khi hai thành viên sử dụng hai tài khoản AWS Learner Lab khác nhau.

4.1. Khó khăn nhóm gặp phải
Hai thành viên sở hữu hai tài khoản AWS Academy Learner Lab độc lập, trong khi quy định môn học không cho phép tạo IAM User hay IAM Role mới (chỉ dùng LabRole và LabInstanceProfile). Nếu dựng Elastic Beanstalk và RDS ở tài khoản này còn S3, SQS, Lambda ở tài khoản khác sẽ gặp vướng mắc phân quyền Cross-Account và làm phân tán Account ID trong ảnh minh chứng, video demo và báo cáo Billing.

4.2. Nhóm đã xử lý như thế nào
Nhóm thống nhất chọn 1 tài khoản AWS chính (Account ID 2124-0435-8176) làm môi trường triển khai tích hợp chung của cả nhóm (thao tác chung qua chia sẻ màn hình hoặc cấp Temporary AWS CLI Credentials từ mục AWS Details -> Show khi chạy CLI/SDK). Tài khoản AWS còn lại được dùng làm môi trường thử nghiệm cá nhân để cả hai thành viên đều tự tay chạy thử iac/foundation.yaml và nắm rõ từng dịch vụ khi vấn đáp.

Nội dung	Kết quả thống nhất
Tài khoản AWS chính	Account ID 2124-0435-8176, Region duy nhất us-east-1
Phân công	Thịnh phụ trách VPC/SG, RDS, Beanstalk, Backend API, IaC; Hưng phụ trách S3, SQS, Lambda, SNS, CloudWatch, Diagram, Worklog và Demo
Quy ước Tagging	Project=AgriSupplyChain-Phase1, Owner=VoVanThinh-TranNhuHung
Bảo mật mạng	RDS chỉ mở cổng 3306 từ agritrace-app-sg; S3 bật Block Public Access
Quản lý Git	Không commit .env, .venv, __pycache__; mỗi thành viên tự commit phần việc bằng tài khoản Git cá nhân

4.3. Kết quả sau khi thống nhất
Stack agritrace-foundation và 2 Security Groups đã được dựng đồng bộ trên cùng Account 2124-0435-8176, sẵn sàng cho bước kết nối RDS và Elastic Beanstalk ở Tuần 2.

5. TỔNG HỢP CÔNG VIỆC VÀ MỨC HOÀN THÀNH TUẦN 1
5.1. Đối chiếu công việc với kế hoạch
Võ Văn Thịnh 

STT	Nhiệm vụ	Giờ theo kế hoạch	Kết quả đầu ra	Mức hoàn thành nhiệm vụ
1	Đọc tài liệu Elastic Beanstalk, RDS, VPC/SG, LabRole	2.5	Nắm rõ giới hạn Learner Lab và kiến trúc dịch vụ	
2	Rà soát Git repo, app/ và sql/schema.sql, thêm .gitignore và .env.example	2	Bộ khung code, SQL và cấu hình Git chuẩn	Hoàn thành
3	Test  SQS -> Lambda -> S3/SNS, chụp ảnh và lập WORKLOG.md	1.5	docs/WORKLOG.md và ảnh test CLI/Console	
4	Chạy thử FastAPI ở local (/docs), rà soát iac/foundation.yaml	1.5	Test Swagger UI /docs và ghi chú nâng cấp Lambda	
Tổng	8	04/04 nhiệm vụ chuyên môn	

Trần Như Hưng 

STT	Nhiệm vụ	Giờ theo kế hoạch	Kết quả đầu ra	Mức hoàn thành nhiệm vụ
1	Đọc tài liệu S3, SQS, Lambda, SNS, CloudWatch	2.5	Nắm rõ luồng xử lý sự kiện bất đồng bộ	
2	Vẽ sơ đồ kiến trúc chi tiết trên Draw.io	2.5	docs/architecture.drawio và docs/architecture.png	Hoàn thành
3	Chạy iac/foundation.yaml tạo S3, SQS, SNS, Lambda, CloudWatch Alarm	1.5	Stack agritrace-foundation CREATE_COMPLETE và Tags (01, 02, 04)	Hoàn thành
4	Kiểm tra Default VPC (us-east-1), tạo 2 Security Groups và Tags	2	agritrace-app-sg, agritrace-db-sg (03-vpc-security-groups.png)	
Tổng	8	04/04 nhiệm vụ chuyên môn	

5.2. Thời lượng làm việc
Thành viên	Nhiệm vụ chuyên môn	Giờ công tuần 1	Hoàn thành nhiệm vụ trong tuần
Võ Văn Thịnh -9 giờ/tuần
Trần Như Hưng -10 giờ/tuần


5.3. Danh mục file và minh chứng trên GitHub
Sinh viên phụ trách	Sản phẩm / minh chứng	Liên kết trực tiếp
Cả nhóm	Tài liệu tổng quan và hướng dẫn chạy	README.md
24110341 / 24110231 – Võ Văn Thịnh	Mã nguồn Backend FastAPI và DB	app/main.py, app/db.py, app/Procfile, app/requirements.txt
24110341 / 24110231 – Võ Văn Thịnh	Lược đồ cơ sở dữ liệu MySQL	sql/schema.sql
24110341 / 24110231 – Võ Văn Thịnh	Cấu hình Git và biến môi trường mẫu	.gitignore, .env.example
24110231 / 24110341 – Trần Như Hưng	Template CloudFormation nền tảng	iac/foundation.yaml
24110231 / 24110341 – Trần Như Hưng	Hàm Lambda xác thực SHA-256	lambda/event_processor/lambda_function.py
24110231 / 24110341 – Trần Như Hưng	Sơ đồ kiến trúc và ghi chú vấn đáp	docs/architecture.drawio, docs/architecture.png, docs/ARCHITECTURE_NOTES.md
Cả nhóm	Nhật ký công việc và khai báo AI	docs/WORKLOG.md, docs/AI_USAGE.md
24110231 / 24110341 – Trần Như Hưng	Minh chứng LabRole, Stack, S3 Tags	evidence/week1/01-iam-labrole.png, 02-cloudformation-outputs.png, 04-s3-bucket-tags.png
24110341 / 24110231 – Võ Văn Thịnh	Minh chứng VPC và Security Groups	evidence/week1/03-vpc-security-groups.png

6. KẾ HOẠCH TRIỂN KHAI TUẦN 2
Võ Văn Thịnh — Backend, RDS & Elastic Beanstalk	Trần Như Hưng — S3, SQS, Lambda & Monitoring
Tạo RDS MySQL (db.t3.micro, gắn agritrace-db-sg), chạy sql/schema.sql (2.5 giờ).	Hoàn thiện upload chứng từ lên S3 và Presigned URL cho /lots/{id}/certificates (2.5 giờ).
Hoàn thiện API POST /lots, GET /lots/{lot_id} kết nối RDS và kiểm thử CRUD (3 giờ).	Hoàn thiện API đẩy sự kiện kèm SHA-256 hash vào SQS cho /lots/{id}/events (2 giờ).
Tạo Elastic Beanstalk (LabInstanceProfile, gắn agritrace-app-sg), cấu hình Env Properties và deploy app/ (2.5 giờ).	Cập nhật và test Lambda thật (lambda_function.py) xác thực hash, ghi audit log S3, gửi mail SNS (2.5 giờ).
Stop RDS sau mỗi buổi thực hành để tối ưu chi phí.	Chụp ảnh minh chứng từng dịch vụ (evidence/week2/) và cập nhật báo cáo Tuần 2 (1 giờ).
Mục tiêu tuần 2: Đưa Web API chạy thật trên Elastic Beanstalk kết nối RDS MySQL và hoàn thiện luồng xử lý sự kiện qua S3, SQS, Lambda, SNS.

7. KHAI BÁO SỬ DỤNG AI TRONG TUẦN 1
Công cụ: <Điền tên công cụ AI thực tế>. Model khai báo: <Điền model thực tế>. Nhóm sử dụng AI để tham khảo cấu trúc repo, gợi ý template CloudFormation tuân thủ LabRole, khung code FastAPI/Lambda và rà soát checklist công việc. Nội dung đưa vào sản phẩm được đối chiếu với mã nguồn, kết quả AWS và minh chứng GitHub.

7.1. <Họ tên> (<MSSV>) — Hỗ trợ khởi tạo khung repo, FastAPI và SQL Schema
Prompt đã dùng:

<Dán prompt thực tế đã sử dụng>

Nội dung AI tạo ra: Khung thư mục dự án, app/main.py, app/db.py, sql/schema.sql, README.md.

Phần sinh viên đã sửa / hoàn thiện: Điều chỉnh các endpoint /lots, /lots/{lot_id}/events, /lots/{lot_id}/certificates, rà soát ràng buộc Learner Lab và kiểm thử chạy local.

File kết quả: app/main.py, app/db.py, sql/schema.sql, README.md.

Commit lưu sản phẩm: 58d474a.

7.2. <Họ tên> (<MSSV>) — Hỗ trợ viết template CloudFormation và hàm Lambda
Prompt đã dùng:

<Dán prompt thực tế đã sử dụng>

Nội dung AI tạo ra: Template iac/foundation.yaml và mẫu lambda/event_processor/lambda_function.py.

Phần sinh viên đã sửa / hoàn thiện: Cấu hình sử dụng LabRole có sẵn (không tạo IAM Role), gắn tags Project/Owner, triển khai stack agritrace-foundation thật trên us-east-1 và kiểm tra Outputs.

File kết quả: iac/foundation.yaml, lambda/event_processor/lambda_function.py.

Commit lưu sản phẩm: 58d474a, 22bc356.

7.3. <Họ tên> (<MSSV>) — Hỗ trợ chuẩn hóa .gitignore, .env.example và báo cáo Tuần 1
Prompt đã dùng:

<Dán prompt thực tế đã sử dụng>

Nội dung AI tạo ra: Mẫu .gitignore, .env.example, hướng dẫn rà soát thiếu sót Tuần 1 và bố cục báo cáo tiến độ.

Phần sinh viên đã sửa / hoàn thiện: Tự vẽ và chỉnh sơ đồ trên Draw.io, chụp ảnh minh chứng thực tế từ AWS Console (2124-0435-8176), điền số liệu thật và đối chiếu tiến độ nhóm.

File kết quả: .gitignore, .env.example, docs/architecture.drawio, docs/architecture.png, docs/WORKLOG.md.

Commit lưu sản phẩm: 22bc356.

8. KẾT LUẬN
Trong Tuần 1, nhóm đã thiết kế hoàn chỉnh kiến trúc hệ thống truy xuất nguồn gốc nông sản trên AWS Learner Lab (us-east-1), chuẩn bị sẵn bộ khung ứng dụng FastAPI, lược đồ MySQL và CloudFormation IaC, đồng thời triển khai thành công các tài nguyên nền tảng (VPC/Security Groups, S3, SQS, DLQ, SNS, Lambda, CloudWatch Alarm) với đầy đủ Tags Project/Owner trên Account chính 2124-0435-8176.

Sau khi hoàn tất các ảnh chụp kiểm thử bổ sung (SG rules/tags, FastAPI local /docs, test nóng SQS -> Lambda -> S3/SNS) và chốt số giờ thực tế, nhóm sẽ bước sang Tuần 2 để dựng RDS MySQL và triển khai ứng dụng lên Elastic Beanstalk.

Link Github tổng dự án: https://github.com/TranNhuHung-code/agri-supply-chain-aws
