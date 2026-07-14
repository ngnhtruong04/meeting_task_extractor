# Meeting Notes Task Extractor

Ứng dụng FastAPI này trích xuất task từ ghi chú họp bằng **Groq API** thông qua **OpenAI-compatible SDK**. Kiến trúc vẫn giữ nguyên: Browser -> FastAPI -> LLM API -> Structured JSON -> Pydantic -> Frontend Table.

## 1) Vì sao thay vLLM

Máy phát triển hiện tại chạy Windows 11 nhưng không có:

- GPU NVIDIA xác nhận được
- CUDA
- WSL2 usable cho inference local

Vì vậy local vLLM không thực tế. Groq là lựa chọn phù hợp hơn vì:

- không cần GPU local
- không cần CUDA
- không cần WSL2
- vẫn giữ được kiến trúc OpenAI-compatible
- FastAPI không phải thay đổi route hay frontend

## 2) Kiến trúc mới

```text
Browser
↓
FastAPI
↓
Groq API
↓
Structured JSON output
↓
Pydantic validation
↓
Frontend table
```

### Thành phần

- **FastAPI**: nhận `POST /extract` và trả JSON đã validate.
- **Groq API**: model cloud như `llama-3.3-70b-versatile`.
- **Prompt engineering**: ép model chỉ trả JSON.
- **Pydantic**: kiểm tra schema và kiểu dữ liệu.
- **HTML/Jinja2**: UI có textbox, nút Extract và bảng kết quả.

## 3) Cấu hình `.env`

Sao chép file mẫu:

```powershell
Copy-Item .env.example .env
```

Các biến chính:

```env
LLM_BASE_URL=https://api.groq.com/openai/v1
GROQ_API_KEY=your_groq_api_key
MODEL_NAME=llama-3.3-70b-versatile
PORT=8011
```

### Ý nghĩa

- `LLM_BASE_URL`: endpoint OpenAI-compatible của Groq.
- `GROQ_API_KEY`: API key lấy từ Groq Console.
- `MODEL_NAME`: model dùng để trích xuất task.
- `PORT`: cổng cho FastAPI, tách khỏi backend LLM.

### Tạo Groq API key

1. Đăng ký hoặc đăng nhập Groq Console.
2. Tạo API key mới.
3. Dán key vào `GROQ_API_KEY` trong `.env`.

## 4) Cài đặt trên Windows

### Tạo virtual environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Cài dependency

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5) Chạy project

### Chạy FastAPI

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```

Hoặc:

```powershell
python run.py
```

### Mở UI

```text
http://127.0.0.1:8011/
```

### Swagger docs

```text
http://127.0.0.1:8011/docs
```

## 6) Structured Output hoạt động thế nào

Prompt yêu cầu model trả về JSON thuần theo schema:

```json
[
  {
    "task_name": "",
    "assignee": "",
    "priority": "High",
    "deadline": ""
  }
]
```

Luồng xử lý:

1. Nhận meeting notes.
2. Gửi prompt sang Groq API.
3. Nhận text JSON.
4. Parse an toàn.
5. Pydantic validate từng task.
6. Trả kết quả cho frontend.

Nếu LLM trả lỗi, app trả HTTP error có kiểm soát và không crash.

## 7) API chính

### `POST /extract`

Body:

```json
{
  "meeting_notes": "..."
}
```

Response thành công:

```json
{
  "tasks": [
    {
      "task_name": "Hoàn thành API login",
      "assignee": "Anh Minh",
      "priority": "High",
      "deadline": "20/07"
    }
  ],
  "count": 1,
  "status": "success"
}
```

## 8) Vì sao giải pháp này tốt hơn vLLM cho máy hiện tại

- Chạy được trên Windows 11 không có GPU NVIDIA.
- Không cần CUDA.
- Không cần WSL2.
- Không phải cài server inference local nặng.
- Vẫn giữ đúng kiến trúc OpenAI-compatible.

## 9) Cách chuyển lại vLLM khi có GPU

Nếu sau này có máy phù hợp, bạn chỉ cần đổi `.env`:

```env
LLM_BASE_URL=http://127.0.0.1:8000/v1
MODEL_NAME=Qwen/Qwen2.5-7B-Instruct
```

Sau đó chạy vLLM local và FastAPI vẫn giữ nguyên routes, Pydantic và frontend.

## 10) Kiểm thử tiếng Việt

Ví dụ meeting notes:

```text
Họp dự án ngày 14/07.

Anh Minh phụ trách hoàn thành API login trước ngày 20/07.

Chị Lan cần kiểm tra database migration.
Deadline 18/07.

Team backend ưu tiên xử lý lỗi authentication.
```

Kỳ vọng:

- `task_name` trích đúng hành động.
- `assignee` giữ đúng tên người.
- `priority` chỉ là High / Medium / Low.
- `deadline` giữ nguyên hoặc để rỗng nếu không rõ.

## 11) Thứ tự chạy nhanh

```powershell
Copy-Item .env.example .env
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8011
```

Mở:

```text
http://127.0.0.1:8011/
```
