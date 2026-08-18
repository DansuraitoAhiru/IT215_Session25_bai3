import os
import re   # thư viện Regular Expression (biểu thức chính quy), dùng để tìm kiếm, kiểm tra hoặc thay thế chuỗi theo một mẫu nhất định
import uuid   # dùng để tạo ra một mã định danh gần như duy nhất
from datetime import datetime
from fastapi import FastAPI, Form, UploadFile, File, HTTPException, status
from data import assignments, submissions

app = FastAPI()
STORAGE_DIR = "storage/submissions"

def validate_student(student_id: str, name: str):
    student_id = student_id.strip()
    name = " ".join(name.split())

    if not student_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "student_id không được rỗng")

    if not re.fullmatch(r"SV\d{6}", student_id):  # fullmatch là hàm dùng để kiểm tra toàn bộ chuỗi có khớp với mẫu hay không
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "student_id phải có dạng SV + 6 chữ số")
    if not name:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Tên sinh viên không được rỗng")
    return student_id, name


def validate_assignment(assign_id: int):
    assignment = assignments.get(assign_id)
    if not assignment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy bài tập")
    if not assignment["is_open"]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bài tập đã đóng")

    deadline = datetime.fromisoformat(assignment["deadline"])
    if datetime.now() > deadline:
        raise HTTPException(status.HTTP_409_CONFLICT, "Đã quá hạn nộp bài")

    return assignment


def submit_count(student_id, assign_id):
    count = 0
    for sub in submissions:
        if sub["student_id"] == student_id and sub["assignment_id"] == assign_id:
            count += 1
        if count >= 3:
            raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ có thể nộp bài tối đa 3 lần")
    return count+1


async def validate_file(sub_file: UploadFile, assignment: dict):
    if not sub_file.filename:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File bắt buộc phải có tên")

    extension = os.path.splitext(sub_file.filename)[1].lower()  # mặc định tách đường dẫn/tên file thành 2 phần, rồi lấy phần tử thứ 2 là kiểu .png, .jpg, .pdf...
    if extension not in assignment["allowed_extensions"]:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Đuôi file không được phép")

    content = await sub_file.read()  # đọc toàn bộ nội dung của file mà người dùng upload
    if len(content) == 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File thì không nên để trống")

    max_size = assignment["max_size_mb"] * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File quá lớn")
    
    return content, extension


def generate_filename(student_id, assign_id, attempt, extension):
    unique_id = uuid.uuid4().hex[:4]  # tạo một mã ngẫu nhiên ngắn 4 ký tự từ UUID

    return (
        f"{student_id}_"
        f"assignment_{assign_id}_"
        f"attemp_{attempt}_"
        f"{unique_id}"
        f"{extension}"
    )


@app.post("/submissions")
async def submit_assignment(student_id: str = Form(...), name: str = Form(...), assign_id: int = Form(...), note: str | None = Form(None), sub_file: UploadFile = File(...)):
    student_id, name = validate_student(student_id, name)
    assignment = validate_assignment(assign_id)
    attempt = submit_count(student_id, assign_id)
    content, extension = await validate_file(sub_file, assignment)
    stored_filename = generate_filename(student_id, assign_id, attempt, extension)

    folder = os.path.join(STORAGE_DIR, f"assignment_{assign_id}", student_id)
    os.makedirs(folder, exist_ok=True)  # dùng để tạo thư mục trong Python
    path = os.path.join(folder, stored_filename)

    try:
        with open(path, "wb") as f:
            f.write(content)
    except Exception:
        if os.path.exists(path):
            os.remove(path)
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Lưu file thất bại")

    submitted_at = datetime.now().isoformat()
    submission = {
        "student_id": student_id,
        "assignment_id": assign_id,
        "attempt": attempt,
        "original_filename": sub_file.filename,
        "stored_filename": stored_filename,
        "file_size": len(content),
        "submitted_at": submitted_at
    }
    submissions.append(submission)

    return {
        "success": True,
        "message": "Bài tập tải lên thành công",
        "data": submission
    }