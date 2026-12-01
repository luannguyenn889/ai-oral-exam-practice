# ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)

**Tên đề tài NCKH:** Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo  
**Tên dự án phần mềm:** AI Oral Exam Practice  
**Đơn vị quản lý chuyên môn:** Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn  
**Thời gian thực hiện đề tài:** 01/06/2026 – 31/03/2027  
**Tiêu chuẩn tham chiếu:** IEEE Std 830 / ISO/IEC/IEEE 29148

---

## Thông tin kiểm soát tài liệu

| Thuộc tính | Nội dung |
|---|---|
| **Phiên bản** | 1.0 |
| **Ngày lập** | 30/11/2026 |
| **Trạng thái** | Bản đặc tả chính thức phục vụ thiết kế, triển khai và đánh giá NCKH |
| **Người hướng dẫn** | ThS. Vũ Sơn Lâm (Khoa CNTT – Trường Đại học Quy Nhơn) |
| **Nhóm thực hiện** | Trần Minh Vương, Nguyễn Hồ Thế Luân, Trương Thị Uyên Trang, Trương Thị Thùy Trang, Hà Thị Minh Tâm (Lớp CNTT 46C – Khóa 46) |
| **Tài liệu nguồn** | Thuyết minh đề tài NCKH của sinh viên; Đề xuất schema PostgreSQL (`docs/POSTGRESQL_SCHEMA_PROPOSAL.md`); Tài liệu kế hoạch & phân tích hệ thống (`plan/`) |

### Lịch sử thay đổi

| Phiên bản | Ngày | Người thực hiện | Nội dung thay đổi |
|---|---|---|---|
| 1.0 | 30/11/2026 | Nhóm đề tài NCKH | Khởi tạo tài liệu SRS đầy đủ dựa trên Thuyết minh đề tài NCKH và kiến trúc hệ thống hiện hành. |

---

## Mục lục

1. [Giới thiệu](#1-giới-thiệu)
2. [Mô tả tổng quan hệ thống](#2-mô-tả-tổng-quan-hệ-thống)
3. [Yêu cầu chức năng](#3-yêu-cầu-chức-năng)
4. [Yêu cầu giao diện bên ngoài](#4-yêu-cầu-giao-diện-bên-ngoài)
5. [Yêu cầu phi chức năng](#5-yêu-cầu-phi-chức-năng)
6. [Mô hình dữ liệu và Ma trận truy vết](#6-mô-hình-dữ-liệu-và-ma-trận-truy-vết)
7. [Phụ lục A: Ví dụ mẫu cấu trúc Chỉ dẫn chấm điểm (Rubric)](#7-phụ-lục-a-ví-dụ-mẫu-cấu-trúc-chỉ-dẫn-chấm-điểm-rubric)

---

## 1. Giới thiệu

### 1.1 Mục đích tài liệu

Tài liệu Đặc tả Yêu cầu Phần mềm (Software Requirements Specification – SRS) này xác định đầy đủ, rõ ràng và có thể kiểm chứng các yêu cầu chức năng, yêu cầu phi chức năng, giao diện hệ thống và ràng buộc dữ liệu cho hệ thống **Phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo (AI Oral Exam Practice)**.

Tài liệu phục vụ các đối tượng:
- **Nhóm sinh viên thực hiện đề tài:** Làm cơ sở thống nhất để thiết kế kiến trúc, cơ sở dữ liệu, API, pipeline AI, giao diện Web App và xây dựng kịch bản kiểm thử.
- **Giảng viên hướng dẫn và Hội đồng nghiệm thu NCKH:** Làm căn cứ đối chiếu mức độ hoàn thiện của sản phẩm so với mục tiêu và nội dung nghiên cứu trong bản Thuyết minh.
- **Giảng viên chuyên môn tham gia thử nghiệm (Pilot Test):** Hiểu rõ quy trình xây dựng câu hỏi, chỉ dẫn chấm điểm (rubric) và cơ chế chấm đối chiếu.

### 1.2 Phạm vi sản phẩm

#### Trong phạm vi (In-Scope)
Hệ thống là một ứng dụng Web hỗ trợ sinh viên (trọng tâm là sinh viên Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn) chủ động ôn luyện thi vấn đáp thông qua giọng nói tiếng Việt với sự hỗ trợ của Trí tuệ nhân tạo:
1. **Quản lý học phần, ngân hàng câu hỏi và chỉ dẫn chấm điểm:** Giảng viên tạo và quản lý học phần, câu hỏi vấn đáp, đáp án tham chiếu (hoặc ý chính) và bộ tiêu chí/chỉ dẫn chấm điểm (Rubric) có quản lý phiên bản.
2. **Mô phỏng luyện tập vấn đáp bằng giọng nói:** Sinh viên chọn câu hỏi, ghi âm câu trả lời trực tiếp trên trình duyệt (thời lượng thiết kế trung bình 5–7 phút/câu trả lời, trong môi trường phòng học/phòng lab ít tạp âm), nghe lại và gửi bài.
3. **Chuyển đổi giọng nói thành văn bản (Speech-to-Text – STT):** Tự động nhận dạng giọng nói tiếng Việt sang văn bản, cho phép sinh viên xem lại, chỉnh sửa lỗi nhận dạng và xác nhận trước khi chấm điểm.
4. **Phân tích ngữ nghĩa, chấm điểm tự động và phản hồi chi tiết (LLM Grading):** Ứng dụng Mô hình ngôn ngữ lớn (LLM) để phân tích chiều sâu kiến thức và tính logic dựa trên câu hỏi, đáp án tham chiếu và chỉ dẫn chấm điểm của giảng viên; trả về điểm theo từng tiêu chí, chỉ ra lỗi sai/ý thiếu và đề xuất hướng cải thiện cụ thể.
5. **Theo dõi lịch sử luyện tập:** Sinh viên xem lại các phiên đã thực hiện, transcript, điểm số và nhận xét để cải thiện qua từng lần luyện tập.
6. **Hỗ trợ đánh giá thực nghiệm NCKH:** Cho phép giảng viên chấm mẫu độc lập trên cùng phiên bản rubric để đối chiếu với kết quả AI (tính độ lệch trung bình tuyệt đối – MAE và các chỉ số liên quan), quản lý đồng thuận nghiên cứu và xuất dữ liệu đã khử định danh.

#### Ngoài phạm vi (Out-of-Scope)
- Không sử dụng kết quả chấm điểm của AI làm điểm thi kết thúc học phần chính thức; hệ thống đóng vai trò công cụ **hỗ trợ ôn luyện** và **tiền đề nghiên cứu**.
- Không tích hợp phân tích cảm xúc giọng nói, đánh giá ngữ điệu (prosody), nhận diện khuôn mặt hay ghi hình video (được định hướng là hướng phát triển tương lai).
- Không hỗ trợ nhận dạng giọng nói trong môi trường nhiễu nặng hoặc hội thoại đa người nói (speaker diarization).
- Không triển khai ứng dụng di động native (iOS/Android) trong giai đoạn đề tài; chỉ tối ưu ứng dụng Web (Web App).

### 1.3 Định nghĩa, thuật ngữ và từ viết tắt

| Thuật ngữ / Viết tắt | Giải thích |
|---|---|
| **AI** | Artificial Intelligence – Trí tuệ nhân tạo. |
| **STT** | Speech-to-Text – Công nghệ chuyển đổi giọng nói thành văn bản (ví dụ: Whisper hoặc API tương đương). |
| **LLM** | Large Language Model – Mô hình ngôn ngữ lớn (ví dụ: Google Gemini, OpenAI GPT hoặc giải pháp tương đương). |
| **Rubric / Chỉ dẫn chấm điểm** | Bộ tiêu chí đánh giá có cấu trúc do giảng viên cung cấp cho từng câu hỏi, gồm tên tiêu chí, mô tả yêu cầu, thang điểm tối đa và hướng dẫn chấm chi tiết. |
| **Transcript** | Văn bản được chuyển đổi từ bản ghi âm câu trả lời của sinh viên. |
| **Phiên luyện tập (Practice Session)** | Một lượt sinh viên chọn một câu hỏi cụ thể, ghi âm câu trả lời, xác nhận transcript và nhận kết quả đánh giá AI. |
| **MAE** | Mean Absolute Error – Độ lệch trung bình tuyệt đối giữa điểm do AI chấm và điểm do giảng viên chấm, dùng để kiểm chứng độ chính xác hệ thống. |
| **WER** | Word Error Rate – Tỷ lệ lỗi từ của mô hình nhận dạng giọng nói tiếng Việt. |
| **RBAC** | Role-Based Access Control – Kiểm soát truy cập dựa trên vai trò người dùng. |
| **JWT** | JSON Web Token – Chuẩn mã thông báo phục vụ xác thực phiên làm việc qua HTTP. |
| **QNU** | Quy Nhon University – Trường Đại học Quy Nhơn. |
| **MVP** | Minimum Viable Product – Sản phẩm khả dụng tối thiểu cho giai đoạn thử nghiệm. |

### 1.4 Tài liệu tham khảo

1. Thuyết minh đề tài NCKH của sinh viên: *“Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo”*, Khoa CNTT, Trường Đại học Quy Nhơn (2026).
2. Burrows, S., Gurevych, I., & Stein, B. (2015). *The Eras and Trends of Automatic Short Answer Grading*. International Journal of Artificial Intelligence in Education.
3. Gan, W., Qi, Z., Wu, J., & Lin, J. C.-W. (2023). *Large Language Models in Education: Vision and Opportunities*. arXiv:2311.13160.
4. Hung, J. T., et al. (2024). *Socratic Mind: Scalable Oral Assessment Powered By AI*. Proceedings of the Eleventh ACM Conference on Learning @ Scale.
5. Ipeirotis, P. (2025). *Fighting Fire with Fire: Scalable Personalized Oral Exams with an ElevenLabs Voice AI Agent*.
6. Speakology AI (2025). *AI-powered oral exams*.
7. Võ, T. T. C., et al. (2025). *Ứng dụng trí tuệ nhân tạo để xây dựng hệ thống thi cử*. FIT-IUH.
8. Tài liệu kỹ thuật nội bộ dự án: `README.md`, `docs/POSTGRESQL_SCHEMA_PROPOSAL.md`, `plan/PRODUCT_BACKLOG.md`, `plan/PHAN_TICH_CHUC_NANG_HE_THONG.md`.

### 1.5 Tổng quan tài liệu

- **Mục 2** mô tả bối cảnh kiến trúc, nhóm người dùng, môi trường vận hành và các ràng buộc thực tế của đề tài.
- **Mục 3** đặc tả chi tiết toàn bộ yêu cầu chức năng theo 9 phân hệ nghiệp vụ kèm mã định danh (`FR-*`).
- **Mục 4** mô tả giao diện người dùng, giao diện API giữa các service và yêu cầu phần cứng/truyền thông.
- **Mục 5** xác định các chỉ tiêu phi chức năng có thể đo lường (`NFR-*`) về hiệu năng, chất lượng AI, bảo mật và tính tái lập.
- **Mục 6** trình bày mô hình dữ liệu khái quát và ma trận truy vết giữa nội dung nghiên cứu trong Thuyết minh và các yêu cầu kỹ thuật.
- **Phụ lục A** minh họa mẫu "Chỉ dẫn chấm điểm" cho một câu hỏi học phần CNTT.

---

## 2. Mô tả tổng quan hệ thống

### 2.1 Góc nhìn sản phẩm và kiến trúc tổng thể

Hệ thống được thiết kế theo kiến trúc 3 dịch vụ tách biệt (Service-oriented Web Architecture) nhằm cô lập nghiệp vụ quản lý dữ liệu với pipeline xử lý AI (STT và LLM):

- **Frontend Web App (Angular 21):** Giao diện người dùng cho Sinh viên, Giảng viên, Nghiên cứu viên và Quản trị viên; chịu trách nhiệm ghi âm qua trình duyệt và gọi API duy nhất tới Backend.
- **Backend Core API (Spring Boot – Java 21):** Điểm vào API duy nhất của hệ thống, xử lý xác thực/phân quyền, quản lý học phần, ngân hàng câu hỏi, rubric, phiên luyện tập, lưu trữ metadata trên PostgreSQL, quản lý tệp âm thanh trên Private Object Storage và điều phối gọi sang AI Service.
- **AI Service (FastAPI – Python 3.10+):** Dịch vụ nội bộ (không công khai trực tiếp ra trình duyệt) đảm nhiệm pipeline STT (Whisper hoặc tương đương) và pipeline chấm điểm/phản hồi ngữ nghĩa bằng LLM (Gemini/OpenAI hoặc tương đương) theo cấu trúc JSON chuẩn hóa.

```mermaid
flowchart LR
  User["Trình duyệt người dùng<br/>(Mic / Audio)"] --> FE["Angular Frontend<br/>(:4200)"]
  FE -->|"HTTPS / REST (/api)"| BE["Spring Boot Backend<br/>(:8080)"]
  BE --> DB[("PostgreSQL<br/>(Dữ liệu nghiệp vụ & lịch sử)")]
  BE --> OBJ[("Private Object Storage<br/>(Tệp ghi âm audio)")]
  BE -->|"HTTP nội bộ"| AI["FastAPI AI Service<br/>(:8000)"]
  AI --> STT["STT Engine<br/>(Whisper / API)"]
  AI --> LLM["LLM Engine<br/>(Gemini / OpenAI API)"]
```

### 2.2 Chức năng tổng quan và luồng nghiệp vụ chính

#### Sơ đồ tổng quan vai trò và chức năng chính

```mermaid
flowchart TD
  subgraph Actors["Tác nhân hệ thống"]
    SV["Sinh viên"]
    GV["Giảng viên"]
    NCV["Nghiên cứu viên"]
    QT["Quản trị viên"]
  end

  subgraph Core["Các nhóm chức năng chính"]
    F1["Quản lý tài khoản & Phân quyền"]
    F2["Quản lý Học phần, Câu hỏi & Rubric"]
    F3["Luyện tập vấn đáp & Ghi âm"]
    F4["Chuyển giọng nói thành văn bản (STT) & Duyệt Transcript"]
    F5["Chấm điểm tự động & Phản hồi AI (LLM)"]
    F6["Xem lịch sử & Theo dõi tiến bộ"]
    F7["Chấm đối chiếu & Đánh giá thực nghiệm (MAE)"]
  end

  SV --> F1
  SV --> F3
  SV --> F4
  SV --> F5
  SV --> F6

  GV --> F1
  GV --> F2
  GV --> F7

  NCV --> F1
  NCV --> F7

  QT --> F1
  QT --> F2
```

#### Luồng nghiệp vụ cốt lõi (End-to-End Practice Flow)
1. **Chuẩn bị học liệu:** Giảng viên tạo học phần, soạn câu hỏi vấn đáp, đáp án tham chiếu và thiết lập Rubric (chỉ dẫn chấm điểm).
2. **Khởi tạo phiên:** Sinh viên đăng nhập, chọn học phần được ghi danh và chọn câu hỏi để bắt đầu phiên luyện tập (hệ thống khóa tham chiếu tới phiên bản câu hỏi và rubric tại thời điểm tạo phiên).
3. **Ghi âm câu trả lời:** Sinh viên trả lời bằng giọng nói tiếng Việt (5–7 phút), có thể nghe lại, ghi lại trước khi gửi tệp âm thanh lên hệ thống.
4. **Chuyển đổi STT & Xác nhận Transcript:** Backend chuyển âm thanh sang AI Service thực hiện STT; sinh viên xem văn bản nhận dạng, sửa lỗi chính tả/thuật ngữ nếu có và nhấn xác nhận.
5. **Chấm điểm & Phản hồi AI:** AI Service đánh giá transcript dựa trên câu hỏi, đáp án mẫu và rubric, trả về điểm từng tiêu chí, tổng điểm, điểm mạnh, lỗi sai/ý thiếu và gợi ý cải thiện.
6. **Lưu trữ & Đối soát:** Kết quả được lưu vào lịch sử của sinh viên. Với tập mẫu nghiên cứu, giảng viên chấm độc lập trên cùng phiên bản rubric để đối chiếu MAE với AI.

### 2.3 Phân loại và đặc điểm người dùng

| Vai trò | Mã vai trò | Mô tả đặc điểm | Nhu cầu & Quyền hạn chính |
|---|---|---|---|
| **Sinh viên** | `student` | Đối tượng sử dụng chính (sinh viên Khoa CNTT, QNU); thành thạo web cơ bản, có nhu cầu tự ôn tập mọi lúc mọi nơi. | Xem học phần được ghi danh, chọn câu hỏi, ghi âm trả lời, xem/sửa/xác nhận transcript, xem điểm & phản hồi AI, xem lịch sử luyện tập cá nhân, quản lý đồng thuận tham gia nghiên cứu. |
| **Giảng viên** | `instructor` | Giảng viên các học phần có thi vấn đáp; nắm rõ chuyên môn và tiêu chí đánh giá. | Quản lý học phần phụ trách, tạo/cập nhật câu hỏi (theo phiên bản), biên soạn đáp án tham chiếu và chỉ dẫn chấm điểm (rubric), xem và chấm đối chiếu các phiên luyện tập mẫu. |
| **Nghiên cứu viên** | `researcher` | Thành viên nhóm đề tài NCKH / GVHD thực hiện đánh giá thực nghiệm. | Xem thống kê đối soát AI – Giảng viên (MAE, độ lệch từng tiêu chí), xem cấu hình model/prompt version, xuất tập dữ liệu đã khử định danh cho các tài khoản có đồng thuận. |
| **Quản trị viên** | `admin` | Quản trị vận hành tối thiểu trong giai đoạn triển khai và Pilot Test. | Quản lý tài khoản, gán vai trò, khóa/mở tài khoản, tạo học phần gốc và gán giảng viên/sinh viên, cấu hình tham số hệ thống. |

> **Lưu ý:** Một tài khoản có thể đảm nhiệm nhiều vai trò (ví dụ: Giảng viên đồng thời là Nghiên cứu viên) nhờ bảng `user_roles`. Mọi kiểm soát quyền phải được thực thi ở Backend.

### 2.4 Môi trường vận hành

- **Phía người dùng (Client):** Trình duyệt web hiện đại (Google Chrome, Microsoft Edge, Firefox phiên bản phát hành trong 2 năm gần nhất) có hỗ trợ Web Audio API / MediaRecorder API, thiết bị có microphone và loa/tai nghe.
- **Môi trường âm thanh mục tiêu:** Không gian phòng học, phòng lab hoặc phòng cá nhân tương đối yên tĩnh, ít tạp âm nền; ngôn ngữ sử dụng là tiếng Việt (có xen kẽ thuật ngữ tiếng Anh chuyên ngành CNTT).
- **Phía máy chủ (Server):**
  - Frontend: Node.js ≥ 22.12, Angular 21.
  - Backend: Java 21 (JDK 21), Spring Boot 3.x, Maven ≥ 3.6.3.
  - AI Service: Python ≥ 3.10, FastAPI, Uvicorn.
  - Cơ sở dữ liệu: PostgreSQL ≥ 15.
  - Lưu trữ tệp âm thanh: Private Object Storage (MinIO / S3-compatible hoặc thư mục lưu trữ nội bộ có kiểm soát truy cập ở giai đoạn thử nghiệm).

### 2.5 Ràng buộc thiết kế và triển khai

1. **Ràng buộc kinh phí nghiên cứu:** Tổng kinh phí đề tài là 4.500.000 VNĐ; do đó kiến trúc AI cần hỗ trợ linh hoạt cả API thương mại chi phí thấp (ví dụ: Gemini API tier miễn phí/giá thấp, OpenAI API) và mô hình mã nguồn mở tự host (ví dụ: Whisper local/faster-whisper) thông qua lớp Adapter.
2. **Tính tái lập và truy vết khoa học (Reproducibility):** Mọi phiên luyện tập phải lưu bất biến phiên bản câu hỏi (`question_version_id`), phiên bản rubric (`rubric_version_id`), nhà cung cấp/phiên bản mô hình STT (`provider`, `model_version`) và phiên bản mô hình/prompt chấm điểm (`model_version`, `prompt_version`).
3. **Ranh giới bảo mật:** Trình duyệt không bao giờ gọi trực tiếp AI Service hoặc nhà cung cấp LLM/STT bên ngoài; không lưu API key ở Frontend; không lưu dữ liệu nhị phân audio trong PostgreSQL.
4. **Quy trình phát triển linh hoạt (Agile):** Hệ thống được phân rã theo module để xây dựng và kiểm chứng cuốn chiếu (cốt lõi STT & chấm điểm trước, sau đó hoàn thiện giao diện, đối soát và báo cáo).

### 2.6 Giả định và phụ thuộc

- **Giả định:** Người dùng cấp quyền truy cập microphone cho trình duyệt; đường truyền mạng ổn định khi tải lên tệp ghi âm dung lượng 5–20 MB; giảng viên cung cấp bộ câu hỏi và chỉ dẫn chấm điểm chuẩn hóa cho ít nhất 1 học phần CNTT phục vụ thử nghiệm.
- **Phụ thuộc:** Độ chính xác của bước STT và chấm điểm phụ thuộc vào chất lượng kết nối và giới hạn hạn mức (rate limit) của các nhà cung cấp mô hình AI bên ngoài (nếu dùng Cloud API) hoặc cấu hình phần cứng GPU/CPU (nếu chạy Whisper cục bộ).

---

## 3. Yêu cầu chức năng

Mức độ ưu tiên sử dụng quy ước **MoSCoW**:
- **Must (Bắt buộc):** Phải có trong phiên bản MVP để đạt mục tiêu đề tài.
- **Should (Nên có):** Quan trọng cho chất lượng sử dụng và đánh giá thực nghiệm.
- **Could (Có thể có):** Tối ưu bổ sung nếu còn thời gian/nguồn lực.

### 3.1 Phân hệ Xác thực, Tài khoản và Phân quyền (`AUTH`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-AUTH-01** | Đăng ký tài khoản | Cho phép người dùng đăng ký bằng `email` (duy nhất, không phân biệt hoa thường), `fullName`, `password` (tối thiểu 8 ký tự). Mật khẩu được băm bằng thuật toán an toàn (BCrypt/Argon2). Email trùng trả mã lỗi `409 Conflict`. | Must |
| **FR-AUTH-02** | Đăng nhập & cấp phát JWT | Cho phép đăng nhập bằng email và mật khẩu. Khi hợp lệ và tài khoản đang hoạt động (`is_active = true`), trả về `accessToken` (JWT), `tokenType`, `expiresIn` và thông tin cơ bản kèm danh sách vai trò. Sai thông tin hoặc tài khoản bị khóa trả `401 Unauthorized`. | Must |
| **FR-AUTH-03** | Đăng nhập Google OAuth2 | Hỗ trợ đăng nhập nhanh bằng tài khoản Google (ưu tiên email sinh viên/giảng viên `@st.qnu.edu.vn`, `@qnu.edu.vn`) và ánh xạ vào bảng định danh người dùng. | Could |
| **FR-AUTH-04** | Kiểm soát truy cập theo vai trò (RBAC) | Backend xác thực JWT và kiểm tra vai trò trên mọi endpoint được bảo vệ; trả `403 Forbidden` nếu không đủ quyền. Frontend ẩn/chặn route tương ứng nhưng không thay thế kiểm tra của Backend. | Must |
| **FR-AUTH-05** | Quản lý phiên & Đăng xuất | Hỗ trợ đăng xuất, xóa token phía client và tự động chuyển hướng về màn hình đăng nhập khi token hết hạn kèm thông báo rõ ràng. | Must |

### 3.2 Phân hệ Quản lý Học phần & Ghi danh (`CRS`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-CRS-01** | Tạo và cập nhật học phần | Giảng viên/Quản trị viên tạo mới hoặc chỉnh sửa học phần gồm: mã học phần (`code`), tên học phần (`name`), mô tả (`description`), học kỳ (`semester`), khoa/bộ môn (`department`), trạng thái (`is_active`). | Must |
| **FR-CRS-02** | Phân công giảng viên & Ghi danh sinh viên | Cho phép gán một hoặc nhiều giảng viên phụ trách học phần (`course_instructors`) và gán sinh viên vào học phần (`course_enrollments`, hỗ trợ thêm lẻ hoặc nhập danh sách). | Must |
| **FR-CRS-03** | Xem danh sách học phần theo phạm vi | Sinh viên chỉ thấy các học phần mình đã ghi danh và đang mở. Giảng viên chỉ thấy và quản lý các học phần mình được phân công phụ trách. | Must |
| **FR-CRS-04** | Đóng / Ẩn học phần (Soft-delete) | Cho phép chuyển trạng thái `is_active = false` để ngừng nhận phiên luyện tập mới; không xóa vật lý nhằm bảo toàn toàn bộ lịch sử luyện tập và dữ liệu nghiên cứu cũ. | Must |

### 3.3 Phân hệ Ngân hàng Câu hỏi, Đáp án mẫu & Chỉ dẫn chấm điểm (`QST`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-QST-01** | Tạo câu hỏi vấn đáp | Giảng viên tạo câu hỏi thuộc học phần mình phụ trách, gồm: tiêu đề (`title`), nội dung câu hỏi (`prompt`), chủ đề (`topic`), độ khó (`difficulty`: Dễ/Trung bình/Khó), thời lượng gợi ý (`time_limit_seconds`, mặc định 300–420 giây tương ứng 5–7 phút), thẻ từ khóa (`tags`) và đáp án tham chiếu/các ý chính (`reference_answer`). | Must |
| **FR-QST-02** | Quản lý phiên bản câu hỏi | Khi giảng viên sửa nội dung câu hỏi đã từng có sinh viên luyện tập, hệ thống tạo một `question_version` mới (`version_no + 1`) thay vì ghi đè bản cũ, đảm bảo phiên cũ luôn hiển thị đúng đề bài lúc thi. | Must |
| **FR-QST-03** | Thiết lập Chỉ dẫn chấm điểm (Rubric) | Giảng viên tạo Rubric gắn với một `question_version`, bao gồm: chỉ dẫn chấm điểm tổng quát (`grading_instructions`) và danh sách các tiêu chí (`rubric_criteria`: thứ tự, tên tiêu chí, mô tả yêu cầu đạt điểm, điểm tối đa `max_score`). | Must |
| **FR-QST-04** | Ràng buộc hợp lệ & Phiên bản Rubric | Hệ thống kiểm tra: có ít nhất 1 tiêu chí, mọi `max_score > 0`, tổng điểm `total_score` bằng đúng tổng `max_score` các tiêu chí (ví dụ thang điểm 10.00). Khi sửa Rubric đã được phiên luyện tập tham chiếu, hệ thống tự động tạo `rubric_version` mới. | Must |
| **FR-QST-05** | Bật/tắt và Tìm kiếm câu hỏi | Giảng viên có thể bật/tắt hiển thị câu hỏi (`is_active`). Sinh viên và giảng viên có thể lọc/tìm kiếm câu hỏi theo học phần, chủ đề, độ khó hoặc từ khóa; sinh viên không nhìn thấy câu hỏi bị tắt hoặc ngoài học phần đã ghi danh. | Must |
| **FR-QST-06** | Xem trước cấu trúc Rubric gửi AI | Giảng viên có thể xem trước bản tóm tắt câu hỏi + đáp án tham chiếu + rubric dưới dạng có cấu trúc trước khi kích hoạt cho sinh viên luyện tập. | Should |

### 3.4 Phân hệ Luyện tập Thi vấn đáp & Ghi âm giọng nói (`PRC`)

#### Vòng đời trạng thái của một Phiên luyện tập (State Diagram)

```mermaid
stateDiagram-v2
  [*] --> draft: Sinh viên tạo phiên
  draft --> recording: Bắt đầu ghi âm
  recording --> uploaded: Tải tệp audio thành công
  uploaded --> transcribing: Gửi sang AI Service (STT)
  transcribing --> transcript_review: STT thành công
  transcribing --> transcription_failed: STT lỗi
  transcription_failed --> transcribing: Thử lại STT
  transcript_review --> grading: Sinh viên xác nhận transcript
  grading --> completed: LLM chấm điểm thành công
  grading --> grading_failed: LLM lỗi / JSON không hợp lệ
  grading_failed --> grading: Thử lại chấm điểm
  draft --> cancelled: Hủy phiên
  recording --> cancelled: Hủy phiên
  transcript_review --> cancelled: Hủy phiên
  completed --> [*]
  cancelled --> [*]
```

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-PRC-01** | Khởi tạo phiên luyện tập | Sinh viên chọn câu hỏi đang mở trong học phần đã ghi danh. Hệ thống tạo `practice_session` ở trạng thái `draft`, chụp cố định `question_version_id` và `rubric_version_id` hiện hành. Chặn tạo phiên nếu câu hỏi chưa có rubric hợp lệ. | Must |
| **FR-PRC-02** | Kiểm tra và xin quyền Microphone | Trước khi ghi âm, giao diện yêu cầu quyền truy cập microphone của trình duyệt; hiển thị hướng dẫn khắc phục nếu người dùng từ chối hoặc thiết bị không có mic. | Must |
| **FR-PRC-03** | Ghi âm câu trả lời trực tiếp | Cho phép sinh viên Bắt đầu, Tạm dừng/Tiếp tục (nếu trình duyệt hỗ trợ) và Dừng ghi âm. Hiển thị đồng hồ đếm thời gian trực tiếp và cảnh báo nhẹ khi gần đạt giới hạn 5–7 phút (hoặc `time_limit_seconds` của câu hỏi). | Must |
| **FR-PRC-04** | Nghe lại và Ghi lại trước khi nộp | Sau khi dừng ghi âm, sinh viên có thể phát lại bản ghi để tự kiểm tra chất lượng âm thanh và chọn "Ghi lại" nếu chưa hài lòng trước khi bấm nộp. | Must |
| **FR-PRC-05** | Tải lên tệp âm thanh & Kiểm tra hợp lệ | Khi sinh viên nộp bài, Frontend tải tệp âm thanh (ví dụ: `audio/webm`, `audio/wav`, `audio/mp3`, `audio/m4a`) lên Backend. Backend kiểm tra định dạng, dung lượng tối đa (mặc định ≤ 25 MB), thời lượng hợp lệ (> 3 giây và ≤ 10 phút), tính mã băm SHA-256, lưu tệp vào Private Object Storage và ghi metadata vào `audio_assets`. | Must |
| **FR-PRC-06** | Hủy phiên & Phục hồi lỗi | Cho phép sinh viên hủy phiên khi chưa hoàn tất (`cancelled`). Khi xảy ra lỗi mạng, lỗi STT hoặc lỗi chấm điểm, hiển thị rõ trạng thái lỗi và nút thử lại mà không làm mất dữ liệu audio đã tải lên. | Must |

### 3.5 Phân hệ Chuyển đổi Giọng nói thành Văn bản – STT (`STT`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-STT-01** | Tự động chuyển giọng nói tiếng Việt sang văn bản | Sau khi tải audio thành công, Backend gửi yêu cầu tới FastAPI AI Service để chạy mô hình STT (ưu tiên cấu hình tiếng Việt, ví dụ: Whisper / faster-whisper / API tương đương). | Must |
| **FR-STT-02** | Lưu lịch sử lượt chạy STT | Mỗi lần chạy STT được ghi thành một bản ghi riêng trong `transcription_runs` gồm: `provider`, `model_version`, `language`, `raw_transcript`, `processing_ms`, `status`, `error_code`. Thử lại STT tạo bản ghi mới, không ghi đè bản ghi cũ. | Must |
| **FR-STT-03** | Xem, chỉnh sửa và xác nhận Transcript | Khi STT hoàn tất (`transcript_review`), hệ thống hiển thị văn bản nhận dạng cho sinh viên. Sinh viên được phép sửa lỗi nhận dạng (đặc biệt là thuật ngữ tiếng Anh/CNTT) và nhấn "Xác nhận & Chấm điểm". Hệ thống lưu bản đã xác nhận vào `practice_sessions.transcript_text` và ghi `transcript_confirmed_at`, đồng thời vẫn giữ nguyên `raw_transcript` gốc để phục vụ phân tích WER nghiên cứu. | Must |
| **FR-STT-04** | Xử lý trường hợp audio rỗng/không có tiếng nói | Nếu STT trả về văn bản rỗng hoặc quá ngắn (không có nội dung trả lời), hệ thống thông báo cho sinh viên kiểm tra lại microphone và cho phép ghi âm lại thay vì gửi đi chấm điểm. | Should |

### 3.6 Phân hệ Phân tích Ngữ nghĩa, Chấm điểm Tự động & Phản hồi AI (`EVAL`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-EVAL-01** | Tổng hợp ngữ cảnh chấm điểm | Khi sinh viên xác nhận transcript, Backend đóng gói payload gửi sang AI Service gồm: nội dung câu hỏi, đáp án tham chiếu, danh sách tiêu chí rubric + chỉ dẫn chấm điểm và `transcript_text`. | Must |
| **FR-EVAL-02** | Chấm điểm theo từng tiêu chí Rubric bằng LLM | AI Service gọi LLM (ví dụ: Gemini / GPT) với prompt chuẩn hóa và yêu cầu đầu ra JSON theo schema nghiêm ngặt: điểm từng tiêu chí (`0 <= score <= max_score`), dẫn chứng trích từ câu trả lời (`evidence`), nhận xét tiêu chí (`feedback`), và danh sách ý thiếu/sai (`missing_or_incorrect`). | Must |
| **FR-EVAL-03** | Tổng hợp nhận xét và gợi ý cải thiện | Ngoài điểm từng tiêu chí và tổng điểm, AI trả về: danh sách điểm mạnh (`strengths`), danh sách lỗi sai/điểm cần khắc phục và gợi ý cải thiện cụ thể về nội dung lẫn cách trình bày logic (`improvements`). | Must |
| **FR-EVAL-04** | Kiểm chứng đầu ra & Lưu lượt chạy đánh giá | Backend kiểm tra tính hợp lệ của JSON trả về (đủ số tiêu chí, điểm không âm, không vượt `max_score`, tổng điểm khớp tổng các tiêu chí), lưu vào `evaluation_runs` và `evaluation_criterion_scores` kèm `provider`, `model_version`, `prompt_version`, `processing_ms`. | Must |
| **FR-EVAL-05** | Gắn cờ cần rà soát thủ công | Nếu LLM trả về ghi chú không chắc chắn (`uncertainty_notes`) hoặc phát hiện transcript mơ hồ/lạc đề nghiêm trọng, hệ thống đặt `needs_human_review = true` và hiển thị khuyến nghị sinh viên trao đổi thêm với giảng viên. | Should |
| **FR-EVAL-06** | Hiển thị kết quả chi tiết cho sinh viên | Màn hình kết quả hiển thị rõ: Tổng điểm / Thang điểm tối đa, bảng điểm từng tiêu chí kèm giải thích và trích dẫn từ bài nói, danh sách lỗi sai, gợi ý cải thiện, cùng thông báo rõ đây là **kết quả hỗ trợ ôn luyện bằng AI**. | Must |

### 3.7 Phân hệ Lịch sử Luyện tập & Theo dõi Tiến bộ (`HIS`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-HIS-01** | Danh sách lịch sử luyện tập cá nhân | Sinh viên xem danh sách tất cả phiên luyện tập của chính mình (sắp xếp mới nhất trước), lọc theo học phần, câu hỏi hoặc trạng thái phiên. | Must |
| **FR-HIS-02** | Xem lại chi tiết phiên cũ | Khi chọn một phiên trong lịch sử, sinh viên xem lại đầy đủ: đề bài (đúng version đã làm), transcript đã xác nhận, điểm số theo từng tiêu chí, nhận xét và gợi ý cải thiện (và nghe lại audio nếu tệp chưa hết hạn lưu trữ). | Must |
| **FR-HIS-03** | So sánh tiến bộ qua nhiều lần luyện tập | Với cùng một câu hỏi đã luyện nhiều lần, hệ thống cho phép sinh viên xem biểu đồ/bảng so sánh điểm số giữa các lần thử để nhận biết sự cải thiện. | Should |

### 3.8 Phân hệ Đối soát Giảng viên, Đánh giá Thực nghiệm & Nghiên cứu (`RES`)

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-RES-01** | Quản lý đồng thuận tham gia nghiên cứu | Cung cấp giao diện để sinh viên chủ động đồng ý hoặc thu hồi đồng ý sử dụng dữ liệu phiên luyện tập (transcript, điểm số, có/không bao gồm audio) cho mục đích nghiên cứu NCKH (`research_consents`). Việc dùng phần mềm không mặc định là đồng ý nghiên cứu. | Must |
| **FR-RES-02** | Hàng đợi chấm mẫu độc lập cho giảng viên | Giảng viên/Nghiên cứu viên xem danh sách các phiên mẫu (thuộc học phần phụ trách và trong phạm vi cho phép) để thực hiện chấm điểm độc lập (`human_reviews`). Mặc định có tùy chọn ẩn điểm AI trong lúc giảng viên đang chấm để tránh thiên lệch (blind review). | Must |
| **FR-RES-03** | Nhập điểm đối chiếu theo cùng Rubric | Giảng viên nhập điểm theo đúng từng tiêu chí của `rubric_version` đã dùng trong phiên (`human_review_criterion_scores`) và ghi chú nhận xét tổng quát; hỗ trợ nhiều giảng viên chấm độc lập cùng một phiên. | Must |
| **FR-RES-04** | Thống kê đối soát độ chính xác (MAE) | Hệ thống tự động tính toán và hiển thị các chỉ số đối soát giữa điểm AI và điểm giảng viên trên tập mẫu đã chấm: **MAE** (Độ lệch trung bình tuyệt đối) trên tổng điểm và theo từng tiêu chí, sai số lớn nhất, số lượng mẫu đối chiếu. | Must |
| **FR-RES-05** | Xuất dữ liệu nghiên cứu đã khử định danh | Nghiên cứu viên có thể xuất dữ liệu thực nghiệm (CSV/JSON) phục vụ phân tích trong báo cáo NCKH. Dữ liệu xuất thay thế thông tin cá nhân bằng mã định danh giả (participant code), loại bỏ email/họ tên và chỉ bao gồm các phiên có trạng thái đồng thuận hợp lệ. | Should |

### 3.9 Phân hệ Tài liệu hóa & Kiểm thử Prompt chấm điểm (`PRM`)

*(Đáp ứng trực tiếp Nội dung nghiên cứu số 4 trong Thuyết minh đề tài)*

| Mã yêu cầu | Tên chức năng | Mô tả chi tiết & Quy tắc nghiệp vụ | Ưu tiên |
|---|---|---|---|
| **FR-PRM-01** | Quản lý phiên bản mẫu Prompt hệ thống | AI Service quản lý các mẫu prompt chấm điểm theo mã định danh phiên bản rõ ràng (`prompt_version`, ví dụ `v1.0`, `v1.1`) để có thể thử nghiệm A/B giữa các chiến lược viết prompt và đối chiếu MAE. | Must |
| **FR-PRM-02** | Thử nghiệm đánh giá lại trên tập mẫu (Batch Re-evaluation) | Cho phép nghiên cứu viên chạy lại đánh giá trên một tập transcript đã xác nhận với một `prompt_version` hoặc `model_version` mới (tạo `evaluation_run` mới, không ghi đè run cũ) để so sánh hiệu quả giữa các mô hình LLM. | Should |

---

## 4. Yêu cầu giao diện bên ngoài

### 4.1 Giao diện người dùng (UI Requirements)

Hệ thống cung cấp giao diện Web tiếng Việt trực quan, hỗ trợ tốt trên màn hình máy tính (Desktop/Laptop ≥ 1280×720) và tương thích cơ bản trên máy tính bảng:

1. **Màn hình Đăng nhập / Đăng ký:** Biểu mẫu rõ ràng, thông báo lỗi chi tiết theo từng trường dữ liệu.
2. **Không gian Sinh viên (Student Workspace):**
   - Bảng điều khiển học phần và danh sách câu hỏi có bộ lọc (chủ đề, độ khó).
   - Phòng luyện tập vấn đáp: hiển thị đề bài, bộ đếm thời gian (5–7 phút), nút ghi âm/dừng/nghe lại/ghi lại, thanh trạng thái tiến trình (Ghi âm → Nhận dạng giọng nói → Duyệt văn bản → Chấm điểm → Kết quả).
   - Màn hình duyệt & chỉnh sửa Transcript: ô văn bản dễ sửa, nút xác nhận rõ ràng.
   - Màn hình Kết quả đánh giá: thẻ tổng điểm nổi bật, bảng điểm từng tiêu chí, mục "Điểm mạnh", "Lỗi sai & Ý thiếu", "Gợi ý cải thiện" và nhãn cảnh báo AI hỗ trợ ôn luyện.
   - Màn hình Lịch sử luyện tập & Cài đặt đồng thuận nghiên cứu.
3. **Không gian Giảng viên (Instructor Workspace):**
   - Quản lý học phần, danh sách sinh viên ghi danh.
   - Trình soạn thảo Câu hỏi & Rubric: thêm/xóa/sắp xếp tiêu chí, tự động cộng tổng điểm theo thời gian thực, hiển thị số phiên bản hiện tại.
   - Giao diện Chấm đối chiếu mẫu (Blind Review): hiển thị câu hỏi, đáp án mẫu, transcript (và trình phát audio), bảng nhập điểm theo rubric.
4. **Không gian Nghiên cứu & Quản trị:**
   - Bảng thống kê đối soát MAE (AI vs. Giảng viên) theo học phần / model / prompt version.
   - Nút xuất dữ liệu nghiên cứu (CSV/JSON) đã khử định danh.

### 4.2 Giao diện phần mềm và API (Software Interfaces)

#### Hợp đồng API chính giữa Frontend và Backend (`/api/v1/...`)

| Nhóm API | Endpoint tiêu biểu | Phương thức | Vai trò được phép |
|---|---|---|---|
| **Xác thực** | `/api/auth/register`, `/api/auth/login`, `/api/auth/me` | `POST`, `GET` | Công khai / Đã đăng nhập |
| **Học phần** | `/api/courses`, `/api/courses/{id}`, `/api/courses/{id}/enrollments` | `GET`, `POST`, `PUT`, `PATCH` | `student` (GET), `instructor`, `admin` |
| **Câu hỏi & Rubric** | `/api/courses/{id}/questions`, `/api/questions/{id}/versions`, `/api/questions/{id}/rubrics` | `GET`, `POST`, `PUT`, `PATCH` | `student` (GET), `instructor` |
| **Phiên luyện tập** | `/api/practice-sessions`, `/api/practice-sessions/{id}`, `/api/practice-sessions/{id}/audio` | `GET`, `POST`, `PATCH` | `student` (chủ sở hữu) |
| **Transcript & Chấm điểm** | `/api/practice-sessions/{id}/transcribe`, `/api/practice-sessions/{id}/transcript/confirm`, `/api/practice-sessions/{id}/evaluate` | `POST`, `PUT` | `student` (chủ sở hữu) |
| **Đối soát & Nghiên cứu** | `/api/human-reviews`, `/api/research/metrics/mae`, `/api/research/export`, `/api/research/consents` | `GET`, `POST` | `instructor`, `researcher`, `student` (consent) |
| **Giám sát** | `/api/health` | `GET` | Công khai |

#### Hợp đồng nội bộ giữa Backend (Spring Boot) và AI Service (FastAPI)
- `GET /health`: Kiểm tra trạng thái sẵn sàng của AI Service và các adapter STT/LLM.
- `POST /internal/v1/stt/transcribe`: Nhận tệp audio (hoặc tham chiếu nội bộ) + ngôn ngữ (`vi`) → Trả về `{ raw_transcript, provider, model_version, processing_ms, language }`.
- `POST /internal/v1/evaluate`: Nhận JSON `{ question_prompt, reference_answer, rubric: { grading_instructions, total_score, criteria[] }, transcript_text, prompt_version }` → Trả về JSON có cấu trúc gồm điểm từng tiêu chí, `evidence`, `feedback`, `missing_or_incorrect`, `strengths`, `improvements`, `uncertainty_notes`, `needs_human_review`, `provider`, `model_version`, `prompt_version`, `processing_ms`.
- Bảo vệ giao tiếp nội bộ bằng khóa bí mật dịch vụ (`X-Internal-Service-Key`) và giới hạn mạng cục bộ/nội bộ.

### 4.3 Giao diện phần cứng

- **Microphone:** Bắt buộc đối với thiết bị của sinh viên khi thực hiện phiên luyện tập (tần số lấy mẫu tối thiểu 16 kHz để đảm bảo độ chính xác STT tiếng Việt).
- **Loa / Tai nghe:** Cần thiết để sinh viên nghe lại bản ghi âm trước khi nộp và giảng viên nghe lại khi chấm đối chiếu.

### 4.4 Giao diện truyền thông

- Giao thức truyền tải giữa Client và Backend: HTTPS (TLS 1.2+) trong môi trường triển khai thực tế; HTTP/REST trong môi trường phát triển cục bộ.
- Định dạng trao đổi dữ liệu: `application/json` (UTF-8) cho dữ liệu nghiệp vụ; `multipart/form-data` cho tải lên tệp âm thanh.
- Cơ chế xác thực: Header `Authorization: Bearer <accessToken>`.

---

## 5. Yêu cầu phi chức năng

### 5.1 Hiệu năng (Performance)

| Mã yêu cầu | Chỉ tiêu | Ngưỡng mục tiêu |
|---|---|---|
| **NFR-PERF-01** | Thời gian phản hồi API nghiệp vụ (CRUD danh sách học phần, câu hỏi, lịch sử) | ≤ 500 ms (ở phân vị p95) trong điều kiện tải thông thường. |
| **NFR-PERF-02** | Thời gian xử lý chuyển giọng nói thành văn bản (STT) | ≤ 45 giây cho bản ghi âm dài 5–7 phút (tùy thuộc provider STT được chọn). |
| **NFR-PERF-03** | Thời gian chấm điểm & sinh phản hồi LLM | ≤ 30 giây cho một câu trả lời (5–7 phút transcript) kể từ lúc sinh viên xác nhận transcript. |
| **NFR-PERF-04** | Khả năng chịu tải trong giai đoạn Pilot Test | Hỗ trợ đồng thời tối thiểu 20–30 sinh viên (tương đương một nhóm lớp thực hành tại QNU) truy cập và nộp bài mà không làm treo dịch vụ. |
| **NFR-PERF-05** | Xử lý bất đồng bộ / Timeout an toàn | Các tác vụ STT và LLM phải có cấu hình timeout rõ ràng (ví dụ: 120 giây) và cập nhật trạng thái phiên để không làm khóa kết nối người dùng. |

### 5.2 Độ chính xác và chất lượng AI (AI Quality & Reliability)

| Mã yêu cầu | Chỉ tiêu | Ngưỡng mục tiêu |
|---|---|---|
| **NFR-AI-01** | Chất lượng nhận dạng giọng nói tiếng Việt (STT) | Tỷ lệ lỗi từ (WER) ≤ 15% trong điều kiện phòng yên tĩnh, người nói rõ ràng (cho phép sinh viên chỉnh sửa thuật ngữ chuyên ngành ở bước duyệt transcript). |
| **NFR-AI-02** | Độ tương đồng chấm điểm với giảng viên | Độ lệch trung bình tuyệt đối (**MAE**) giữa điểm AI và điểm giảng viên trên tập mẫu thử nghiệm (thang điểm 10) phấn đấu ≤ 1.0 điểm; sai lệch lớn được phân tích nguyên nhân trong báo cáo NCKH. |
| **NFR-AI-03** | Tính hợp lệ của cấu trúc đầu ra LLM | ≥ 98% lượt gọi LLM trả về đúng định dạng JSON theo schema; tự động kích hoạt cơ chế phân tích lại/retry tối đa 1–2 lần nếu đầu ra sai định dạng. |
| **NFR-AI-04** | Độ ổn định chấm điểm (Consistency) | Chấm lặp lại cùng một transcript trên cùng `rubric_version` và `prompt_version` (với `temperature` thấp, ví dụ `0.0–0.2`) có độ lệch điểm ≤ 0.5 điểm trên thang 10. |

### 5.3 Bảo mật và Quyền riêng tư (Security & Privacy)

| Mã yêu cầu | Yêu cầu cụ thể |
|---|---|
| **NFR-SEC-01** | **Mã hóa mật khẩu & Bí mật:** Không lưu mật khẩu dạng văn bản thuần; toàn bộ API key AI, `JWT_SECRET`, thông tin kết nối DB phải nạp qua biến môi trường và tuyệt đối không commit vào mã nguồn Git. |
| **NFR-SEC-02** | **Cô lập quyền truy cập dữ liệu:** Sinh viên chỉ được đọc/ghi phiên luyện tập của chính mình; giảng viên chỉ được quản lý học phần phụ trách và chấm đối chiếu các phiên được phân quyền. |
| **NFR-SEC-03** | **Bảo vệ tệp âm thanh:** Tệp ghi âm giọng nói được lưu trong Object Storage riêng tư, không cấp URL công khai vĩnh viễn; chỉ truy cập thông qua Backend kiểm tra quyền hoặc signed URL ngắn hạn. |
| **NFR-SEC-04** | **Chính sách lưu giữ và xóa dữ liệu audio:** Mọi bản ghi âm có thời hạn lưu giữ (`expires_at`, ví dụ 90 ngày hoặc theo kế hoạch Pilot Test) và được dọn dẹp định kỳ bằng tác vụ nền sau khi hết hạn hoặc khi sinh viên yêu cầu xóa. |
| **NFR-SEC-05** | **Đạo đức nghiên cứu & Khử định danh:** Chỉ đưa vào tập dữ liệu nghiên cứu các phiên của người dùng đã xác nhận đồng thuận (`research_consents`); loại bỏ hoàn toàn thông tin định danh cá nhân (PII) trước khi xuất báo cáo. |

### 5.4 Tính khả dụng và Trải nghiệm người dùng (Usability)

| Mã yêu cầu | Yêu cầu cụ thể |
|---|---|
| **NFR-USA-01** | **Thao tác tinh gọn:** Sinh viên đã đăng nhập có thể chọn câu hỏi và bắt đầu ghi âm trong tối đa 3 thao tác nhấp chuột. |
| **NFR-USA-02** | **Phản hồi trạng thái rõ ràng:** Mọi bước xử lý kéo dài (upload, STT, chấm điểm) đều có chỉ báo tiến trình trực quan và thông điệp tiếng Việt dễ hiểu; khi có lỗi luôn kèm hướng dẫn khắc phục hoặc nút thử lại. |
| **NFR-USA-03** | **Minh bạch vai trò của AI:** Giao diện kết quả luôn hiển thị rõ điểm số là kết quả tham khảo từ AI nhằm hỗ trợ ôn luyện, không thay thế quyết định đánh giá chính thức của giảng viên. |

### 5.5 Khả năng bảo trì, mở rộng và tái lập (Maintainability & Reproducibility)

| Mã yêu cầu | Yêu cầu cụ thể |
|---|---|
| **NFR-MNT-01** | **Kiến trúc Adapter cho AI:** Thiết kế giao diện trừu tượng (Adapter Pattern) trong FastAPI AI Service cho cả STT (`WhisperAdapter`, `CloudSTTAdapter`) và LLM (`GeminiAdapter`, `OpenAIAdapter`) để chuyển đổi mô hình dễ dàng mà không sửa code nghiệp vụ Backend. |
| **NFR-MNT-02** | **Quản lý lược đồ CSDL có kiểm soát:** Sử dụng công cụ migration (Flyway) cho PostgreSQL và chế độ kiểm tra schema (`validate`) ở môi trường chạy ổn định. |
| **NFR-MNT-03** | **Truy vết đầy đủ phiên bản:** Không ghi đè dữ liệu lịch sử câu hỏi, rubric hay lượt chạy AI để mọi kết quả thực nghiệm đều có thể kiểm chứng và tái lập sau này. |

---

## 6. Mô hình dữ liệu và Ma trận truy vết

### 6.1 Sơ đồ thực thể – liên kết (ERD khái quát)

Mô hình dữ liệu đồng bộ với tài liệu thiết kế [POSTGRESQL_SCHEMA_PROPOSAL.md](POSTGRESQL_SCHEMA_PROPOSAL.md), trong đó Spring Boot + PostgreSQL là nguồn dữ liệu chuẩn duy nhất (Single Source of Truth):

```mermaid
erDiagram
  USERS ||--o{ USER_ROLES : has
  USERS ||--o{ COURSE_ENROLLMENTS : enrolls
  COURSES ||--o{ COURSE_ENROLLMENTS : contains
  USERS ||--o{ COURSE_INSTRUCTORS : teaches
  COURSES ||--o{ COURSE_INSTRUCTORS : assigned
  COURSES ||--o{ QUESTIONS : contains
  QUESTIONS ||--o{ QUESTION_VERSIONS : versions
  QUESTION_VERSIONS ||--o{ RUBRIC_VERSIONS : assessed_by
  RUBRIC_VERSIONS ||--|{ RUBRIC_CRITERIA : defines
  USERS ||--o{ PRACTICE_SESSIONS : owns
  QUESTION_VERSIONS ||--o{ PRACTICE_SESSIONS : answers
  RUBRIC_VERSIONS ||--o{ PRACTICE_SESSIONS : snapshots
  PRACTICE_SESSIONS ||--o{ AUDIO_ASSETS : references
  PRACTICE_SESSIONS ||--o{ TRANSCRIPTION_RUNS : transcribes
  PRACTICE_SESSIONS ||--o{ EVALUATION_RUNS : evaluates
  EVALUATION_RUNS ||--|{ EVALUATION_CRITERION_SCORES : contains
  PRACTICE_SESSIONS ||--o{ HUMAN_REVIEWS : reviewed
  HUMAN_REVIEWS ||--|{ HUMAN_REVIEW_CRITERION_SCORES : contains
  USERS ||--o{ HUMAN_REVIEWS : grades
  USERS ||--o{ RESEARCH_CONSENTS : grants
```

### 6.2 Ma trận truy vết yêu cầu theo Thuyết minh đề tài NCKH

Bảng dưới đây liên kết trực tiếp 8 nội dung nghiên cứu trong bản Thuyết minh đề tài với các yêu cầu trong SRS này:

| TT | Nội dung nghiên cứu (theo Thuyết minh) | Thành viên phụ trách chính | Mã yêu cầu SRS tương ứng | Sản phẩm kiểm chứng |
|---|---|---|---|---|
| 1 | Khảo sát, phân tích yêu cầu và thiết kế kiến trúc hệ thống | Trần Minh Vương, Trương Thị Thùy Trang, Nguyễn Hồ Thế Luân | Toàn bộ Mục 2, Mục 4, Mục 6, `NFR-MNT-01` | Tài liệu SRS (`docs/SRS.md`), kiến trúc 3-service, đề xuất schema DB |
| 2 | Xây dựng và chuẩn hóa CSDL (câu hỏi, đáp án mẫu). Xây dựng một số "Chỉ dẫn chấm điểm" mẫu | Trương Thị Uyên Trang, Trương Thị Thùy Trang, Hà Thị Minh Tâm | `FR-CRS-01..04`, `FR-QST-01..06`, Phụ lục A | Schema PostgreSQL, bộ dữ liệu câu hỏi + đáp án mẫu + Rubric học phần CNTT |
| 3 | Phát triển pipeline AI | Hà Thị Minh Tâm, Trương Thị Uyên Trang, Nguyễn Hồ Thế Luân, Trần Minh Vương | `FR-STT-01..04`, `FR-EVAL-01..05`, `NFR-AI-01..04`, `NFR-PERF-02..03` | FastAPI AI Service tích hợp STT tiếng Việt + LLM chấm điểm trả JSON chuẩn |
| 4 | Nghiên cứu và xây dựng tài liệu hướng dẫn viết prompt chấm điểm | Hà Thị Minh Tâm, Trương Thị Thùy Trang | `FR-PRM-01..02`, `FR-QST-03`, Phụ lục A | Tài liệu hướng dẫn viết Rubric/Prompt chấm điểm & các phiên bản `prompt_version` |
| 5 | Thiết kế và phát triển ứng dụng (Front-end) | Trương Thị Thùy Trang, Nguyễn Hồ Thế Luân, Trần Minh Vương | Mục 4.1, `FR-PRC-02..04`, `FR-STT-03`, `FR-EVAL-06`, `FR-HIS-01..03`, `NFR-USA-01..03` | Ứng dụng Web Angular 21 hoàn chỉnh theo vai trò |
| 6 | Thiết kế và phát triển ứng dụng (Back-end) | Trần Minh Vương, Trương Thị Thùy Trang, Trương Thị Uyên Trang | `FR-AUTH-01..05`, `FR-PRC-01`, `FR-PRC-05..06`, Mục 4.2, `NFR-SEC-01..05`, `NFR-MNT-02..03` | Spring Boot REST API, bảo mật JWT/RBAC, lưu trữ PostgreSQL & Object Storage |
| 7 | Xây dựng cơ chế đối chiếu, kiểm thử, đánh giá và hoàn thiện sản phẩm | Cả 5 thành viên | `FR-RES-01..05`, `NFR-AI-02`, `NFR-PERF-04` | Chức năng chấm đối chiếu giảng viên, báo cáo Pilot Test và chỉ số MAE |
| 8 | Viết báo cáo tổng kết đề tài | Trần Minh Vương, Trương Thị Uyên Trang, Trương Thị Thùy Trang, Hà Thị Minh Tâm | Toàn bộ SRS & kết quả thực nghiệm | Báo cáo tổng kết đề tài NCKH & tài liệu hướng dẫn sử dụng |

---

## 7. Phụ lục A: Ví dụ mẫu cấu trúc Chỉ dẫn chấm điểm (Rubric)

Nhằm minh họa cách chuẩn hóa đầu vào cho mô hình AI tạo sinh theo yêu cầu của Thuyết minh đề tài, dưới đây là một ví dụ mẫu thuộc học phần **Cơ sở dữ liệu** (Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn):

- **Học phần:** Cơ sở dữ liệu (`IT-DB101`)
- **Câu hỏi (`prompt`):** *“Hãy trình bày khái niệm Chuẩn hóa cơ sở dữ liệu (Normalization), nêu mục đích của việc chuẩn hóa và phân biệt dạng chuẩn 1NF, 2NF, 3NF kèm ví dụ ngắn gọn.”*
- **Thời lượng dự kiến (`time_limit_seconds`):** 360 giây (6 phút)
- **Thang điểm tối đa (`total_score`):** 10.00 điểm
- **Chỉ dẫn chấm điểm tổng quát (`grading_instructions`):**
  > Đánh giá dựa trên mức độ hiểu bản chất và tính logic của câu trả lời bằng tiếng Việt (chấp nhận thuật ngữ tiếng Anh chuyên ngành như Primary Key, Foreign Key, Partial Dependency, Transitive Dependency). Không trừ điểm quá nặng lỗi diễn đạt khẩu ngữ hoặc lỗi nhỏ do nhận dạng giọng nói nếu ý nghĩa chuyên môn vẫn rõ ràng. Yêu cầu trích dẫn nguyên văn đoạn sinh viên nói làm dẫn chứng cho từng tiêu chí và chỉ rõ các ý còn thiếu hoặc hiểu sai.

| Thứ tự | Tên tiêu chí | Điểm tối đa | Mô tả yêu cầu chấm điểm |
|---:|---|---:|---|
| 1 | Khái niệm & Mục đích chuẩn hóa | 2.00 | Nêu đúng bản chất tổ chức bảng/thuộc tính để giảm dư thừa dữ liệu (redundancy) và tránh các dị thường cập nhật (insert, update, delete anomalies). Thiếu phần dị thường cập nhật: tối đa 1.25 điểm. |
| 2 | Định nghĩa và điều kiện 1NF | 2.00 | Nêu đúng yêu cầu mỗi ô chỉ chứa giá trị nguyên tố (atomic), không có thuộc tính đa trị hay nhóm lặp. |
| 3 | Phân biệt 2NF và phụ thuộc hàm bộ phận | 2.50 | Nêu đúng điều kiện đạt 1NF và không còn phụ thuộc hàm bộ phận (partial dependency) vào một phần của khóa chính tổ hợp. |
| 4 | Phân biệt 3NF và phụ thuộc hàm bắc cầu | 2.50 | Nêu đúng điều kiện đạt 2NF và không còn phụ thuộc hàm bắc cầu (transitive dependency) giữa các thuộc tính không khóa. |
| 5 | Ví dụ minh họa & Tính mạch lạc | 1.00 | Đưa ra được ít nhất một ví dụ đúng bản chất (ví dụ tách bảng SinhVien – Lop hoặc HoaDon – SanPham) và trình bày có cấu trúc, dễ theo dõi. |
