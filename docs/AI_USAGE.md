# Khai báo sử dụng AI (AI Usage Disclosure)

Theo quy định môn học, nhóm ghi rõ các phần có sự hỗ trợ của công cụ AI và cam kết đã kiểm tra, deploy thật trên AWS Learner Lab cũng như nắm vững toàn bộ cấu hình để giải thích khi vấn đáp.

| Thành phần / File | Công cụ AI hỗ trợ | Mức độ hỗ trợ | Phần sinh viên tự kiểm chứng & chỉnh sửa |
| :--- | :--- | :--- | :--- |
| Cấu trúc repo & `README.md` | | Khung thư mục khởi đầu | Điều chỉnh theo phân công nhóm |
| `app/main.py`, `app/db.py` | | Sinh code khung FastAPI + boto3 | Tự test API, cấu hình env & deploy Beanstalk |
| `lambda/event_processor/lambda_function.py` | | Mẫu hàm đọc SQS + hash SHA-256 + SNS | Test trigger thật trên AWS Console & xem CloudWatch Logs |
| `iac/foundation.yaml` | | Khung CloudFormation tuân thủ `LabRole` | Kiểm thử stack trên `us-east-1` & xác nhận tag |
| Sơ đồ kiến trúc & Báo cáo | | Gợi ý bố cục | Tự vẽ sơ đồ và viết kết quả đo thực tế |
