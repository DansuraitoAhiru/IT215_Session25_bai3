Phần A. Báo cáo phân tích và thiết kế giải pháp
A1. Phân tích Input/Output
Input của API

API sử dụng phương thức:

POST /submissions

Dữ liệu được gửi dưới dạng multipart/form-data vì API vừa nhận dữ liệu Form vừa nhận file.

Thành phần	Dữ liệu	Kiểu dữ liệu	Quy tắc kiểm tra
Sinh viên	student_id	String	Không rỗng, có dạng SV + 6 chữ số
Sinh viên	name	String	Không rỗng, loại bỏ khoảng trắng thừa
Bài tập	assign_id	Integer	Bài tập phải tồn tại
Bài tập	note	String	Không bắt buộc
File	sub_file	UploadFile	Có tên, không rỗng, đúng extension, không vượt kích thước
Output khi thành công

Nếu dữ liệu hợp lệ và file được lưu thành công, API trả về:

HTTP 200 OK

{
    "success": true,
    "message": "Bài tập tải lên thành công",
    "data": {
        "student_id": "SV000123",
        "assignment_id": 1,
        "attempt": 1,
        "original_filename": "project.zip",
        "stored_filename": "SV000123_assignment_1_attempt_1_a81c.zip",
        "file_size": 125820,
        "submitted_at": "2026-08-18T20:30:00"
    }
}
Output khi dữ liệu không hợp lệ
Trường hợp	HTTP Status
student_id rỗng hoặc sai định dạng	400 Bad Request
Tên sinh viên rỗng	400 Bad Request
File không có tên	400 Bad Request
File rỗng	400 Bad Request
Extension không được phép	400 Bad Request
File vượt quá kích thước	400 Bad Request
Assignment không tồn tại	404 Not Found
Assignment đã đóng	409 Conflict
Đã quá deadline	409 Conflict
Sinh viên đã nộp đủ 3 lần	409 Conflict
Lỗi khi lưu file	500 Internal Server Error
A2. Đề xuất giải pháp

API nhận dữ liệu bằng Form và nhận file bằng UploadFile.

Quá trình xử lý được thực hiện theo thứ tự:

Kiểm tra student_id và tên sinh viên.
Tìm bài tập dựa vào assignment_id.
Kiểm tra bài tập có đang mở và còn deadline hay không.
Đếm số lần sinh viên đã nộp bài.
Kiểm tra file có tên, không rỗng, đúng phần mở rộng và không vượt quá kích thước cho phép.
Sinh tên file mới dựa trên mã sinh viên, mã bài tập, lần nộp và chuỗi ngẫu nhiên.
Tạo thư mục lưu trữ nếu chưa tồn tại.
Lưu file vào thư mục tương ứng.
Chỉ thêm thông tin vào danh sách submissions sau khi file được lưu thành công.
Trả kết quả cho sinh viên.

Tên file người dùng gửi lên không được sử dụng trực tiếp để tạo đường dẫn lưu trữ. Điều này giúp tránh trường hợp người dùng gửi tên như:

../../main.py

Hệ thống sẽ tạo tên mới, ví dụ:

SV000123_assignment_1_attempt_1_a81c.zip
A3. Thiết kế các bước

Có thể mô tả lưu đồ xử lý như sau:

Nhận request
     ↓
Kiểm tra student_id + name
     ↓
Tìm assignment
     ↓
Assignment tồn tại?
   ↓ Có
Kiểm tra is_open
     ↓
Kiểm tra deadline
     ↓
Đếm số lần nộp
     ↓
Đã đủ 3 lần?
   ↓ Chưa
Kiểm tra file
     ↓
Kiểm tra extension + kích thước
     ↓
Sinh tên file an toàn
     ↓
Tạo thư mục lưu trữ
     ↓
Lưu file
     ↓
Lưu thành công?
   ↓ Có
Ghi nhận submission
     ↓
Trả kết quả thành công