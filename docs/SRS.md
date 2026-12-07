# TÀI LIỆU ĐẶC TẢ YÊU CẦU PHẦN MỀM
## (Software Requirements Specification – SRS)

**Tên đề tài NCKH:** Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo  
**Tên hệ thống:** AI Oral Exam Practice  
**Phiên bản:** 2.1 *(Cập nhật đồng bộ các tính năng mở rộng thực tế, lưu ý kiến trúc chuyển tiếp và đề xuất mở rộng theo bài toán)*  
**Đơn vị quản lý chuyên môn:** Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn  
**Thời gian thực hiện đề tài:** Từ ngày 01/06/2026 đến ngày 31/03/2027  
**Hướng dẫn bởi:** ThS. Vũ Sơn Lâm  
**Được soạn bởi:** Nhóm sinh viên nghiên cứu khoa học lớp Công nghệ thông tin 46C – Khóa 46  
**Địa điểm, thời gian:** Gia Lai, tháng 6, năm 2026  

---

## MỤC LỤC

- [DANH SÁCH THÀNH VIÊN](#danh-sách-thành-viên)
- [DANH MỤC HÌNH ẢNH, BẢNG BIỂU](#danh-mục-hình-ảnh-bảng-biểu)
  - [Danh mục bảng biểu](#danh-mục-bảng-biểu)
  - [Danh mục hình ảnh](#danh-mục-hình-ảnh)
- [1. GIỚI THIỆU](#1-giới-thiệu)
  - [1.1 Mục đích](#11-mục-đích)
  - [1.2 Product Positioning - Định vị sản phẩm](#12-product-positioning---định-vị-sản-phẩm)
  - [1.3 Mục tiêu nghiên cứu và triển khai SMART](#13-mục-tiêu-nghiên-cứu-và-triển-khai-smart)
  - [1.4 Phạm vi](#14-phạm-vi)
  - [1.5 Từ điển thuật ngữ](#15-từ-điển-thuật-ngữ)
  - [1.6 Tài liệu tham khảo](#16-tài-liệu-tham-khảo)
  - [1.7 Quy ước tài liệu](#17-quy-ước-tài-liệu)
  - [1.8 Tổng quan hệ thống](#18-tổng-quan-hệ-thống)
    - [1.8.1 Lưu ý kiến trúc triển khai thực tế và lộ trình chuẩn hóa](#181-lưu-ý-kiến-trúc-triển-khai-thực-tế-và-lộ-trình-chuẩn-hóa)
- [2. YÊU CẦU CHỨC NĂNG](#2-yêu-cầu-chức-năng)
  - [2.1 Các tác nhân](#21-các-tác-nhân)
  - [2.2 Các chức năng của hệ thống](#22-các-chức-năng-của-hệ-thống)
    - [2.2.1 Chức năng của Quản trị viên (Admin)](#221-chức-năng-của-quản-trị-viên-admin)
    - [2.2.2 Chức năng của Giảng viên (Instructor)](#222-chức-năng-của-giảng-viên-instructor)
    - [2.2.3 Chức năng của Sinh viên (Student)](#223-chức-năng-của-sinh-viên-student)
  - [2.3 Business Rules](#23-business-rules)
  - [2.4 Biểu đồ Use Case tổng quan](#24-biểu-đồ-use-case-tổng-quan)
  - [2.5 Biểu đồ Use Case phân rã](#25-biểu-đồ-use-case-phân-rã)
    - [2.5.1 Phân rã cho tác nhân Quản trị viên](#251-phân-rã-cho-tác-nhân-quản-trị-viên)
    - [2.5.2 Phân rã cho tác nhân Sinh viên](#252-phân-rã-cho-tác-nhân-sinh-viên)
    - [2.5.3 Phân rã cho tác nhân Giảng viên](#253-phân-rã-cho-tác-nhân-giảng-viên)
  - [2.6 Sơ đồ lớp](#26-sơ-đồ-lớp)
    - [2.6.1 Mô tả chi tiết các Lớp](#261-mô-tả-chi-tiết-các-lớp)
    - [2.6.2 Giải thích các mối quan hệ](#262-giải-thích-các-mối-quan-hệ)
  - [2.7 Wireframe / Mockup Giao diện](#27-wireframe--mockup-giao-diện)
  - [2.8 Quy trình nghiệp vụ (Activity Diagram)](#28-quy-trình-nghiệp-vụ-activity-diagram)
    - [2.8.1 Quy trình nghiệp vụ của tác nhân Sinh viên](#281-quy-trình-nghiệp-vụ-của-tác-nhân-sinh-viên)
    - [2.8.2 Quy trình nghiệp vụ của tác nhân Giảng viên](#282-quy-trình-nghiệp-vụ-của-tác-nhân-giảng-viên)
    - [2.8.3 Quy trình nghiệp vụ của tác nhân Quản trị viên](#283-quy-trình-nghiệp-vụ-của-tác-nhân-quản-trị-viên)
- [3. ĐẶC TẢ CHI TIẾT CÁC USE CASE](#3-đặc-tả-chi-tiết-các-use-case)
  - [3.1 Đặc tả chi tiết các Use Case cho tác nhân Sinh viên (Student)](#31-đặc-tả-chi-tiết-các-use-case-cho-tác-nhân-sinh-viên-student)
  - [3.2 Đặc tả chi tiết các Use Case cho tác nhân Giảng viên (Instructor)](#32-đặc-tả-chi-tiết-các-use-case-cho-tác-nhân-giảng-viên-instructor)
  - [3.3 Đặc tả chi tiết các Use Case cho tác nhân Quản trị viên (Admin)](#33-đặc-tả-chi-tiết-các-use-case-cho-tác-nhân-quản-trị-viên-admin)
- [4. YÊU CẦU PHI CHỨC NĂNG](#4-yêu-cầu-phi-chức-năng)
- [5. KẾT LUẬN](#5-kết-luận)
- [PHỤ LỤC A: MA TRẬN TRUY VẾT THEO THUYẾT MINH ĐỀ TÀI NCKH](#phụ-lục-a-ma-trận-truy-vết-theo-thuyết-minh-đề-tài-nckh)
- [PHỤ LỤC B: VÍ DỤ MẪU CHỈ DẪN CHẤM ĐIỂM (RUBRIC) VÀ ĐẦU RA JSON CỦA AI](#phụ-lục-b-ví-dụ-mẫu-chỉ-dẫn-chấm-điểm-rubric-và-đầu-ra-json-của-ai)

---

## DANH SÁCH THÀNH VIÊN

| STT | MSV | Họ và Tên | Lớp / Khóa | Email | Vai trò nhóm |
|---:|---|---|---|---|---|
| 1 | 4651050329 | Trần Minh Vương | Công nghệ thông tin 46C – K46 | vuong4651050329@st.qnu.edu.vn | Nhóm trưởng (x) |
| 2 | 4651050387 | Nguyễn Hồ Thế Luân | Công nghệ thông tin 46C – K46 | luan4651050387@st.qnu.edu.vn | Thành viên |
| 3 | 4651050284 | Trương Thị Uyên Trang | Công nghệ thông tin 46C – K46 | trang4651050284@st.qnu.edu.vn | Thành viên |
| 4 | 4651050283 | Trương Thị Thùy Trang | Công nghệ thông tin 46C – K46 | trang4651050283@st.qnu.edu.vn | Thành viên |
| 5 | 4651050232 | Hà Thị Minh Tâm | Công nghệ thông tin 46C – K46 | tam4651050232@st.qnu.edu.vn | Thành viên |

---

## DANH MỤC HÌNH ẢNH, BẢNG BIỂU

### Danh mục bảng biểu

| STT | Bảng | Mô tả |
|---:|---|---|
| 1 | Bảng 1.1 | Bảng phân tích cạnh tranh giữa các giải pháp ôn luyện thi vấn đáp |
| 2 | Bảng 1.2 | Phân khúc người dùng mục tiêu |
| 3 | Bảng 1.3 | Mục tiêu nghiên cứu và triển khai SMART |
| 4 | Bảng 1.4 | Từ điển thuật ngữ và các từ viết tắt trong hệ thống |
| 5 | Bảng 1.5 | So sánh kiến trúc triển khai giai đoạn Prototype và kiến trúc chuẩn hóa mục tiêu |
| 6 | Bảng 2.1 | Ma trận mô tả chi tiết vai trò và quyền hạn của các tác nhân |
| 7 | Bảng 2.2 | Danh mục yêu cầu chức năng của Quản trị viên (Admin) |
| 8 | Bảng 2.3 | Danh mục yêu cầu chức năng của Giảng viên (Instructor) |
| 9 | Bảng 2.4 | Danh mục yêu cầu chức năng của Sinh viên (Student) |
| 10 | Bảng 2.5 | Danh mục Quy tắc nghiệp vụ (Business Rules) |
| 11 | Bảng 4.1 | Danh mục yêu cầu phi chức năng (NFR) |
| 12 | Bảng A.1 | Ma trận truy vết 8 nội dung nghiên cứu trong Thuyết minh đề tài NCKH |
| 13 | Bảng B.1 | Ví dụ mẫu bộ tiêu chí Chỉ dẫn chấm điểm (Rubric) học phần Cơ sở dữ liệu |

### Danh mục hình ảnh

| STT | Hình | Mô tả |
|---:|---|---|
| 1 | Hình 1.1 | Sơ đồ kiến trúc tổng quan 3 dịch vụ của hệ thống |
| 2 | Hình 1.2 | Sơ đồ vòng đời trạng thái của một Phiên luyện tập vấn đáp |
| 3 | Hình 2.1 | Biểu đồ Use Case tổng quan |
| 4 | Hình 2.2 | Biểu đồ Use Case phân rã tác nhân Quản trị viên |
| 5 | Hình 2.3 | Biểu đồ Use Case phân rã tác nhân Sinh viên |
| 6 | Hình 2.4 | Biểu đồ Use Case phân rã tác nhân Giảng viên |
| 7 | Hình 2.5 | Sơ đồ lớp (Class Diagram) |
| 8 | Hình 2.6 | Wireframe – Màn hình Đăng nhập / Đăng ký |
| 9 | Hình 2.7 | Wireframe – Bảng điều khiển Sinh viên & Chọn Học phần / Câu hỏi |
| 10 | Hình 2.8 | Wireframe – Màn hình Phòng Luyện tập Vấn đáp & Ghi âm |
| 11 | Hình 2.9 | Wireframe – Màn hình Duyệt & Chỉnh sửa Transcript (STT Review) |
| 12 | Hình 2.10 | Wireframe – Màn hình Kết quả Chấm điểm Chi tiết & Phản hồi AI |
| 13 | Hình 2.11 | Wireframe – Màn hình Quản lý Ngân hàng Câu hỏi & Chỉ dẫn chấm điểm (Rubric) |
| 14 | Hình 2.12 | Wireframe – Màn hình Chấm đối chiếu & Thống kê độ lệch MAE (Giảng viên) |
| 15 | Hình 2.13 | Wireframe – Màn hình Quản trị Hệ thống & Giám sát AI Service (Admin) |
| 16 | Hình 2.14 | Activity Diagram – Luyện tập vấn đáp, Ghi âm và Chuyển đổi STT (Student) |
| 17 | Hình 2.15 | Activity Diagram – Duyệt Transcript, Chấm điểm AI và Xem phản hồi (Student) |
| 18 | Hình 2.16 | Activity Diagram – Quản lý Học phần và Ghi danh (Instructor) |
| 19 | Hình 2.17 | Activity Diagram – Quản lý Câu hỏi, Đáp án mẫu và Rubric (Instructor) |
| 20 | Hình 2.18 | Activity Diagram – Chấm đối chiếu độc lập và Thống kê MAE (Instructor) |
| 21 | Hình 2.19 | Activity Diagram – Quản lý Tài khoản và Phân quyền (Admin) |
| 22 | Hình 2.20 | Activity Diagram – Quản trị Học phần và Cấu hình AI Service (Admin) |
| 23 | Hình 2.21 | Activity Diagram – Báo cáo vận hành và Xuất dữ liệu nghiên cứu (Admin) |

---

## 1. GIỚI THIỆU

### 1.1 Mục đích

Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) này thiết lập hệ thống các tiêu chuẩn kỹ thuật, quy tắc nghiệp vụ, kiến trúc dữ liệu và ràng buộc kiểm chứng cho đề tài nghiên cứu khoa học sinh viên **"Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo"** thực hiện tại Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn (QNU). Tài liệu đóng vai trò là căn cứ thống nhất giữa nhóm sinh viên thực hiện đề tài (Phân tích nghiệp vụ, Thiết kế CSDL, Lập trình Front-end/Back-end, Kỹ sư Pipeline AI, Kiểm thử) và Giảng viên hướng dẫn (ThS. Vũ Sơn Lâm) trong suốt chu kỳ nghiên cứu từ 01/06/2026 đến 31/03/2027.

Hệ thống được xây dựng nhằm giải quyết triệt để hai điểm đau thực tiễn của hình thức đánh giá thi vấn đáp tại Trường Đại học Quy Nhơn:

- **Đối với Sinh viên:** Khắc phục tình trạng thiếu môi trường luyện tập vấn đáp chủ động và thiếu công cụ tự đánh giá chất lượng câu trả lời. Hệ thống cho phép sinh viên luyện tập trả lời câu hỏi vấn đáp bằng giọng nói tiếng Việt mọi lúc, mọi nơi; tự động chuyển đổi giọng nói thành văn bản (STT), chấm điểm theo tiêu chí của giảng viên và nhận phản hồi chi tiết về điểm mạnh, lỗi sai/ý thiếu cũng như hướng cải thiện cụ thể.
- **Đối với Giảng viên:** Chuẩn hóa quy trình mô tả đáp án mẫu và chỉ dẫn chấm điểm (Rubric), giảm áp lực về thời gian và công sức khi hướng dẫn sinh viên luyện tập ở các lớp học phần có sĩ số đông; đồng thời tạo tiền đề nghiên cứu cơ chế đối chiếu giữa điểm AI và điểm giảng viên (thông qua độ lệch trung bình tuyệt đối – MAE) nhằm nâng cao tính khách quan và nhất quán trong đánh giá vấn đáp.

Đối tượng sử dụng trực tiếp tài liệu này bao gồm: Giảng viên hướng dẫn, Hội đồng thẩm định/nghiệm thu NCKH, nhóm sinh viên thực hiện đề tài và các giảng viên chuyên môn tham gia giai đoạn thử nghiệm (Pilot Test).

### 1.2 Product Positioning - Định vị sản phẩm

**Tuyên bố định vị (Positioning Statement):**

Đối với sinh viên và giảng viên các học phần có hình thức đánh giá vấn đáp tại Trường Đại học Quy Nhơn (và mở rộng cho các cơ sở giáo dục đại học tại Việt Nam), **Phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo (AI Oral Exam Practice)** là nền tảng ứng dụng Web hỗ trợ luyện tập trả lời vấn đáp bằng giọng nói tiếng Việt, khác biệt với các hệ thống thi trắc nghiệm trực tuyến hay chatbot AI phổ thông ở khả năng kết hợp quy trình **chuyển đổi giọng nói thành văn bản (STT) có kiểm duyệt (Human-in-the-loop)** với **đánh giá ngữ nghĩa sâu bằng Mô hình ngôn ngữ lớn (LLM) bám sát Chỉ dẫn chấm điểm (Rubric) của giảng viên**, đồng thời tích hợp **cơ chế chấm đối chiếu định lượng (MAE)** phục vụ kiểm chứng khoa học.

**Phân tích cạnh tranh (Competitive Analysis):**

*Bảng 1.1: Bảng phân tích cạnh tranh giữa các giải pháp ôn luyện thi vấn đáp*

| Tính năng | Thi vấn đáp truyền thống (thủ công) | Chatbot AI phổ thông (ChatGPT / Gemini Web) | Nền tảng quốc tế (Socratic Mind / Speakology AI) | Hệ thống của chúng tôi (AI Oral Exam Practice) |
|---|---|---|---|---|
| Luyện tập chủ động 24/7 không phụ thuộc lịch giảng viên | Không | Có | Có | **Có** |
| Hỗ trợ thu âm giọng nói tiếng Việt (5–7 phút) + thuật ngữ CNTT | Không (trực tiếp) | Hạn chế (không quản lý phiên thi) | Chủ yếu tối ưu tiếng Anh | **Có, tối ưu tiếng Việt & thuật ngữ chuyên ngành CNTT** |
| Xem và hiệu chỉnh Transcript trước khi chấm (Human-in-the-loop) | Không áp dụng | Không có quy trình chuẩn hóa | Hạn chế | **Có, lưu tách biệt bản gốc (WER) và bản xác nhận** |
| Chấm điểm theo Chỉ dẫn chấm điểm (Rubric) có quản lý phiên bản của giảng viên | Có (thủ công, dễ thiếu nhất quán) | Không (phải nhập prompt thủ công mỗi lần) | Có (chi phí thương mại cao) | **Có, quản lý phiên bản câu hỏi/Rubric bất biến** |
| Trích dẫn bằng chứng từ câu trả lời & chỉ rõ lỗi sai/ý thiếu | Phụ thuộc ghi chép giảng viên | Không ổn định định dạng | Có | **Có, xuất JSON cấu trúc chặt chẽ theo từng tiêu chí** |
| Cơ chế chấm đối chiếu Giảng viên – AI (Blind Review & MAE) | Không áp dụng | Không | Không hỗ trợ mở cho NCKH | **Có, hỗ trợ đánh giá MAE và xuất dữ liệu khử định danh** |
| Chi phí triển khai phù hợp môi trường đại học Việt Nam | Tốn nhân lực lớn | Tốn công cấu hình | Phí bản quyền/API cao | **Tối ưu kinh phí NCKH thông qua kiến trúc AI Adapter linh hoạt** |

**Điểm khác biệt chính (Key Differentiators):**

1. **Quy trình đánh giá 2 bước tách biệt có kiểm soát (HITL):** Tách biệt rõ bước chuyển giọng nói thành văn bản (STT) và bước chấm điểm ngữ nghĩa (LLM), cho phép sinh viên rà soát/sửa lỗi nhận dạng thuật ngữ trước khi chấm, giúp tách bạch sai số STT (WER) khỏi sai số chấm điểm (MAE).
2. **Hiểu ngữ nghĩa sâu theo chuẩn sư phạm của giảng viên:** Không chỉ so khớp từ khóa đơn thuần mà phân tích chiều sâu kiến thức, tính logic lập luận bám sát *Đáp án tham chiếu* và *Chỉ dẫn chấm điểm (Rubric)* do giảng viên bộ môn biên soạn (có hỗ trợ nguồn giáo trình tham khảo bổ trợ).
3. **Tính tái lập và kiểm chứng khoa học:** Mọi phiên luyện tập lưu cố định phiên bản câu hỏi, phiên bản Rubric, mô hình STT, mô hình LLM và phiên bản Prompt; tích hợp sẵn công cụ chấm đối chiếu độc lập cho giảng viên để tính MAE.
4. **Kiến trúc 3 dịch vụ tách rời (Angular + Spring Boot + FastAPI):** Dễ dàng chuyển đổi giữa các mô hình AI mã nguồn mở và Cloud API (Whisper, Gemini, OpenAI) theo giới hạn kinh phí mà không ảnh hưởng nghiệp vụ lõi.

**Khách hàng / Đối tượng sử dụng mục tiêu (Target Segments):**

*Bảng 1.2: Phân khúc người dùng mục tiêu*

| Phân khúc | Mô tả | Nhu cầu chính |
|---|---|---|
| **Sinh viên Khoa CNTT – ĐH Quy Nhơn** | Đối tượng sử dụng chính trong giai đoạn nghiên cứu và thử nghiệm (Pilot Test) | Chủ động luyện trả lời câu hỏi vấn đáp bằng giọng nói tiếng Việt; nhận điểm theo tiêu chí, biết lỗi sai và cách cải thiện ngay lập tức |
| **Giảng viên các học phần vấn đáp** | Giảng viên Khoa CNTT cung cấp ngân hàng câu hỏi, đáp án mẫu, chỉ dẫn chấm điểm | Chuẩn hóa tiêu chí đánh giá (Rubric), giảm thời gian kèm luyện tập thủ công, thực hiện chấm đối chiếu để kiểm định chất lượng AI |
| **Nhóm nghiên cứu / Hội đồng NCKH** | Sinh viên thực hiện đề tài và Giảng viên hướng dẫn | Theo dõi sai số WER/MAE giữa các phiên bản Prompt/Model, xuất tập dữ liệu đã khử định danh phục vụ phân tích thực nghiệm |
| **Các khoa / cơ sở đào tạo ĐH khác** | Đối tượng mở rộng tiềm năng sau khi hoàn thành đề tài | Ứng dụng nhân rộng mô hình ôn luyện vấn đáp cho các học phần lý thuyết, ngoại ngữ, khoa học xã hội có thi vấn đáp |

### 1.3 Mục tiêu nghiên cứu và triển khai SMART

*Bảng 1.3: Mục tiêu nghiên cứu và triển khai SMART*

| Mã | Mục tiêu SMART |
|---|---|
| **GO-01** | Trong thời gian thực hiện đề tài (01/06/2026 – 31/03/2027), nhóm nghiên cứu SHALL xây dựng và triển khai hoàn chỉnh ứng dụng Web hỗ trợ ôn luyện thi vấn đáp gồm đầy đủ luồng nghiệp vụ: quản lý học phần/câu hỏi/Rubric → ghi âm tiếng Việt (5–7 phút) → chuyển đổi STT & duyệt Transcript → chấm điểm tự động bằng LLM → phản hồi chi tiết và lưu lịch sử. |
| **GO-02** | Trong giai đoạn thử nghiệm (Pilot Test) trên bộ dữ liệu âm thanh tiếng Việt ghi âm trong phòng học/phòng lab ít tạp âm, phân hệ STT SHOULD đạt tỷ lệ lỗi từ (WER) ≤ 15% trước khi sinh viên hiệu chỉnh thủ công. |
| **GO-03** | Khi đối soát kết quả chấm điểm của hệ thống AI với kết quả chấm độc lập của giảng viên trên cùng tập mẫu xác thực và cùng phiên bản Rubric (thang điểm 10.0), hệ thống SHOULD phấn đấu đạt độ lệch trung bình tuyệt đối (MAE) ≤ 1.0 điểm và 100% trường hợp lệch lớn (> 2.0 điểm) đều có dữ liệu truy vết để phân tích nguyên nhân. |
| **GO-04** | Đối với mỗi câu trả lời vấn đáp có thời lượng 5–7 phút, hệ thống SHOULD hoàn tất bước chuyển đổi STT trong vòng ≤ 45 giây và hoàn tất bước phân tích/chấm điểm LLM trả về JSON chuẩn hóa trong vòng ≤ 30 giây kể từ khi sinh viên xác nhận Transcript. |
| **GO-05** | Trong giai đoạn Pilot Test với nhóm sinh viên Khoa CNTT (tối thiểu 20–30 người dùng truy cập đồng thời), hệ thống SHALL đảm bảo không xảy ra lỗi sai phân quyền dữ liệu giữa các vai trò, không mất bản ghi âm đã tải lên và bảo toàn 100% tính bất biến của phiên bản câu hỏi/Rubric lịch sử. |
| **GO-06** | Trong đợt khảo sát đánh giá tính khả dụng (Usability Evaluation), tối thiểu 85% sinh viên tham gia thử nghiệm SHOULD hoàn tất thành công ít nhất một phiên luyện tập từ chọn câu hỏi đến xem kết quả phản hồi AI trong lần sử dụng đầu tiên mà không cần can thiệp kỹ thuật trực tiếp. |

### 1.4 Phạm vi

Hệ thống được định vị là một **ứng dụng Web (Web Application)** phục vụ mục đích **hỗ trợ ôn luyện thi vấn đáp** và **nghiên cứu đánh giá thực nghiệm** tại Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn.

#### Hạng mục nằm trong phạm vi (In-Scope)

1. **Dữ liệu và môi trường mục tiêu:**
   - Bộ câu hỏi vấn đáp, đáp án tham chiếu (hoặc tài liệu học tập), chỉ dẫn chấm điểm (Rubric) và mẫu câu trả lời thuộc một hoặc một số học phần của Khoa Công nghệ thông tin – ĐH Quy Nhơn.
   - Dữ liệu âm thanh là giọng nói tiếng Việt (có xen kẽ thuật ngữ chuyên ngành CNTT bằng tiếng Anh) ghi âm trong môi trường tương đối ổn định (phòng học, phòng lab, không gian ít tạp âm), thời lượng trung bình **5 đến 7 phút/câu trả lời**.
2. **Các phân hệ chức năng cốt lõi:**
   - Quản lý tài khoản, xác thực (JWT, tùy chọn Google OAuth2) và phân quyền theo vai trò (`student`, `instructor`, `admin`).
   - Quản lý học phần, ghi danh sinh viên, ngân hàng câu hỏi vấn đáp có quản lý phiên bản (`QuestionVersion`), đáp án tham chiếu, tài liệu giáo trình tham khảo và bộ chỉ dẫn chấm điểm (`RubricVersion`, `RubricCriterion`).
   - Phòng luyện tập vấn đáp: ghi âm trực tiếp qua trình duyệt (hoặc tải lên tệp âm thanh có sẵn để luyện tập/kiểm thử), đếm giờ, nghe lại, ghi lại, tải lên tệp âm thanh lưu trữ an toàn; hỗ trợ **Hộp gợi ý ôn tập đa cấp** (`keywords` / `outline`) sinh từ AI và kho giáo trình.
   - Chuyển đổi giọng nói thành văn bản tiếng Việt (STT – Whisper hoặc API tương đương), tích hợp bước **tự động hiệu đính chính tả & chuẩn hóa thuật ngữ chuyên ngành CNTT bằng LLM** theo ngữ cảnh đề bài, cho phép sinh viên kiểm tra, chỉnh sửa và xác nhận Transcript.
   - Kho tài liệu giáo trình tham khảo ứng dụng **Hybrid RAG (ChromaDB Dense + BM25 Sparse + RRF)** tích hợp nhận dạng quang học **OCR** (tiếng Việt/tiếng Anh), xem trước tài liệu, công cụ kiểm thử tìm kiếm và **đồng bộ tài liệu từ Google Drive**.
   - Phân tích nội dung ngữ nghĩa, chấm điểm tự động theo từng tiêu chí Rubric bằng LLM (Gemini / OpenAI GPT hoặc tương đương), trả về dẫn chứng, điểm mạnh, lỗi sai/ý thiếu kèm **trích dẫn đoạn giáo trình nguồn**, gợi ý cải thiện và hỗ trợ **đọc phản hồi bằng giọng nói (TTS)**.
   - Lưu lịch sử phiên luyện tập, theo dõi tiến bộ qua nhiều lần thử; cung cấp màn hình **Phân tích lỗ hổng kiến thức lớp học** cho giảng viên (câu hỏi yếu, tiêu chí đạt thấp, chủ đề yếu, ý thiếu phổ biến, nhận định sư phạm).
   - Chức năng đối soát nghiên cứu: quản lý đồng thuận nghiên cứu của sinh viên, hàng đợi chấm mẫu độc lập (Blind Review) của giảng viên, thống kê chỉ số độ lệch **MAE**, quản lý phiên bản Prompt và xuất dữ liệu nghiên cứu đã khử định danh.
   - Quản trị vận hành, giám sát trạng thái AI Service, **xoay vòng đa khóa API AI (Key Rotation & Failover)** để tối ưu hạn mức và nhật ký kiểm toán hệ thống.
3. **Các chức năng mở rộng đề xuất cho bài toán (Định hướng nâng cao / Phase 2):**
   - **Thi thử vấn đáp theo bộ đề nhiều câu hỏi (Mock Oral Exam):** Rút ngẫu nhiên liên tiếp 2–3 câu hỏi trong một ca thi hoàn chỉnh (tắt gợi ý) để mô phỏng sát kỳ thi kết thúc học phần.
   - **Câu hỏi phụ đào sâu kiểu Socratic (AI Follow-up Question):** Sinh 1–2 câu hỏi phụ đánh trực tiếp vào các ý sinh viên trả lời còn thiếu/mơ hồ (kế thừa phương pháp *Socratic Mind* [3]).
   - **Sinh câu hỏi & Rubric nháp từ giáo trình RAG:** Tự động khởi tạo bản nháp câu hỏi, đáp án mẫu và Rubric thang 10 ở trạng thái `ai_draft` chờ giảng viên phê duyệt (Human-in-the-loop).
   - **Từ điển thuật ngữ chuyên ngành học phần (Domain Glossary):** Cho phép giảng viên khai báo danh sách thuật ngữ CNTT trọng tâm của môn học để làm ngữ cảnh định hướng cho STT, giảm trực tiếp tỷ lệ lỗi từ `WER`.
   - **Lộ trình ôn tập cá nhân hóa (Spaced Repetition) & Đánh dấu câu hỏi (Bookmark/Note):** Tự động tổng hợp chủ đề/tiêu chí điểm thấp để đề xuất câu hỏi cần ôn lại theo chu kỳ, kèm đánh dấu câu hỏi khó và ghi chú cá nhân cho sinh viên.
   - **Giao bài tập ôn luyện có thời hạn & Xuất bộ đề/báo cáo lớp học:** Cho phép giảng viên giao bộ câu hỏi ôn luyện kèm hạn hoàn thành (deadline) cho lớp và xuất bộ đề/báo cáo lỗ hổng kiến thức.
   - **Kho phiên bản Prompt (Prompt Repository) & Giám sát AI Service nâng cao (AI Observability):** Cho phép quản trị viên quản lý/rollback phiên bản Prompt và theo dõi mức tiêu thụ token, độ trễ xử lý (`processing_ms`), trạng thái từng API Key theo thời gian thực.

#### Hạng mục nằm ngoài phạm vi (Out-of-Scope)

- Không sử dụng điểm AI để thay thế hoặc quyết định điểm thi kết thúc học phần chính thức; sản phẩm đóng vai trò công cụ ôn luyện và tiền đề nghiên cứu.
- Không tích hợp phân tích cảm xúc giọng nói, đánh giá ngữ điệu/tốc độ phát âm chuyên sâu (prosody), nhận diện khuôn mặt hay ghi hình video (được định hướng phát triển trong tương lai).
- Không triển khai nhận dạng giọng nói đa người nói (speaker diarization) hoặc xử lý môi trường nhiễu nặng ngoài phòng học/phòng lab.
- Không bao gồm các phân hệ thương mại ngoài đề tài: lớp học trực tuyến (Video Call/Livestream), cổng thanh toán/thu học phí, điểm danh sinh trắc học hoặc ứng dụng di động native (iOS/Android).

#### Ràng buộc biên giới đặc thù

- Hệ thống áp dụng cơ chế bảo mật sau màn hình đăng nhập: mọi tài nguyên học phần, câu hỏi, bản ghi âm, transcript và báo cáo đánh giá chỉ hiển thị sau khi người dùng được xác thực JWT hợp lệ và kiểm tra quyền truy cập tại Backend.
- Trình duyệt (Frontend) chỉ giao tiếp duy nhất với Spring Boot Backend (`/api/**`), tuyệt đối không gọi trực tiếp tới FastAPI AI Service hoặc nhà cung cấp LLM/STT bên ngoài và không lưu API Key phía Client.
- Mọi dữ liệu sử dụng để phân tích và công bố nghiên cứu đều phải có sự đồng thuận tường minh của người học và được khử định danh cá nhân (PII) trước khi trích xuất.

### 1.5 Từ điển thuật ngữ

*Bảng 1.4: Từ điển thuật ngữ và các từ viết tắt trong hệ thống*

| Thuật ngữ / Viết tắt | Ý nghĩa |
|---|---|
| **SRS** | Software Requirements Specification – Tài liệu đặc tả yêu cầu phần mềm |
| **UML** | Unified Modeling Language – Ngôn ngữ mô hình hóa thống nhất |
| **AI** | Artificial Intelligence – Trí tuệ nhân tạo |
| **STT** | Speech-to-Text – Công nghệ chuyển đổi giọng nói thành văn bản (ví dụ: Whisper, faster-whisper, Groq Whisper) |
| **LLM** | Large Language Model – Mô hình ngôn ngữ lớn (ví dụ: Google Gemini, OpenAI GPT) dùng để phân tích ngữ nghĩa và chấm điểm |
| **Rubric** | Chỉ dẫn chấm điểm có cấu trúc gồm hướng dẫn chung và các tiêu chí kèm thang điểm tối đa do giảng viên thiết lập |
| **Transcript** | Văn bản được chuyển đổi từ bản ghi âm câu trả lời vấn đáp của sinh viên |
| **HITL** | Human-in-the-loop – Cơ chế có con người tham gia kiểm duyệt trong vòng lặp AI (sinh viên duyệt Transcript; giảng viên duyệt Rubric và chấm đối chiếu) |
| **RAG** | Retrieval-Augmented Generation – Kỹ thuật truy xuất ngữ cảnh từ giáo trình môn học hỗ trợ đối chiếu kiến thức bổ sung |
| **RRF** | Reciprocal Rank Fusion – Công thức dung hợp thứ hạng kết hợp tìm kiếm ngữ nghĩa (Dense Vector) và từ khóa (BM25) trong Hybrid RAG |
| **OCR** | Optical Character Recognition – Nhận dạng ký tự quang học (Tesseract hỗ trợ tiếng Việt `vie` và tiếng Anh `eng`) để trích xuất văn bản từ giáo trình dạng ảnh scan |
| **TTS** | Text-to-Speech – Công nghệ chuyển đổi văn bản thành giọng nói để đọc phản hồi đánh giá AI cho sinh viên |
| **Socratic Follow-up** | Kỹ thuật hỏi đáp dẫn dắt đặt câu hỏi phụ đào sâu vào phần sinh viên trả lời còn thiếu hoặc chưa rõ |
| **Key Rotation / Failover** | Cơ chế xoay vòng đa khóa API (Round-Robin) và tự động chuyển khóa dự phòng kèm thời gian chờ (Cooldown) khi gặp lỗi giới hạn hạn mức (`429`) |
| **Audit Log** | Nhật ký kiểm toán ghi nhận lịch sử thao tác quản trị và thay đổi cấu hình mô hình/Prompt AI |
| **MAE** | Mean Absolute Error – Độ lệch trung bình tuyệt đối giữa điểm AI chấm và điểm giảng viên chấm, dùng để kiểm chứng độ chính xác |
| **WER / CER** | Word Error Rate / Character Error Rate – Tỷ lệ lỗi từ / lỗi ký tự của bước nhận dạng giọng nói tiếng Việt |
| **Blind Review** | Chấm mù / Chấm đối chiếu độc lập – Chế độ ẩn điểm AI khi giảng viên chấm mẫu để tránh thiên lệch chủ quan |
| **JWT** | JSON Web Token – Chuẩn mã thông báo xác thực phiên đăng nhập qua HTTP |
| **RBAC / ACL** | Role-Based Access Control / Access Control List – Kiểm soát truy cập dựa trên vai trò và quyền sở hữu dữ liệu |
| **OAuth2 / SSO** | Cơ chế xác thực đăng nhập một lần bằng tài khoản bên thứ ba (Google) |
| **PII** | Personally Identifiable Information – Thông tin định danh cá nhân (họ tên, email, mã sinh viên) cần loại bỏ khi xuất dữ liệu nghiên cứu |
| **CSDL** | Cơ sở dữ liệu quan hệ (PostgreSQL) |
| **CCU** | Concurrent Users – Số người dùng truy cập đồng thời |
| **MVP** | Minimum Viable Product – Phiên bản sản phẩm khả dụng tối thiểu cho giai đoạn thử nghiệm |
| **RTO / RPO** | Recovery Time Objective / Recovery Point Objective – Thời gian phục hồi mục tiêu và điểm khôi phục mục tiêu |
| **OWASP** | Open Web Application Security Project – Tổ chức và bộ tiêu chuẩn bảo mật ứng dụng Web |
| **QNU** | Quy Nhon University – Trường Đại học Quy Nhơn |

### 1.6 Tài liệu tham khảo

1. **Tiêu chuẩn kỹ nghệ yêu cầu:**
   - IEEE Std 830-1998: *IEEE Recommended Practice for Software Requirements Specifications* (và bản cập nhật ISO/IEC/IEEE 29148).
   - Khung quy chuẩn Kỹ nghệ Yêu cầu quốc tế: IREB (*International Requirements Engineering Board*).
2. **Tài liệu nguồn của đề tài:**
   - *Thuyết minh đề tài Nghiên cứu khoa học của sinh viên:* "Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo", Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn (2026).
   - Tài liệu thiết kế nội bộ dự án: `README.md`, `KE_HOACH_DO_AN_NCKH.md`, `docs/POSTGRESQL_SCHEMA_PROPOSAL.md`, `plan/PHAN_TICH_CHUC_NANG_HE_THONG.md`.
3. **Tài liệu khoa học tham khảo (theo Thuyết minh đề tài):**
   - [1] Burrows, S., Gurevych, I., & Stein, B. (2015). *The Eras and Trends of Automatic Short Answer Grading*. International Journal of Artificial Intelligence in Education. https://link.springer.com/article/10.1007/s40593-014-0026-8
   - [2] Gan, W., Qi, Z., Wu, J., & Lin, J. C.-W. (2023). *Large Language Models in Education: Vision and Opportunities*. arXiv preprint arXiv:2311.13160. https://arxiv.org/abs/2311.13160
   - [3] Hung, J. T., et al. (2024). *Socratic Mind: Scalable Oral Assessment Powered By AI*. Proceedings of the Eleventh ACM Conference on Learning @ Scale. https://doi.org/10.1145/3657604.3664661
   - [4] Ipeirotis, P. (2025). *Fighting Fire with Fire: Scalable Personalized Oral Exams with an ElevenLabs Voice AI Agent*. https://www.behind-the-enemy-lines.com/2025/12/fighting-fire-with-fire-scalable-oral.html
   - [5] Speakology AI (2025). *AI-powered oral exams*. https://speakology.ai/features/oral-exams
   - [6] Võ, T. T. C., et al. (2025). *Ứng dụng trí tuệ nhân tạo để xây dựng hệ thống thi cử*. FIT-IUH. https://ssrc.fit.iuh.edu.vn/conf/article/view/191

### 1.7 Quy ước tài liệu

#### 1.7.1 Quy ước định dạng văn bản

- Các yêu cầu chức năng (`FR`) và phi chức năng (`NFR`) được trình bày theo dạng bảng chuẩn hóa; mỗi yêu cầu sở hữu một mã định danh duy nhất phục vụ truy vết và kiểm thử.
- Các quy tắc nghiệp vụ (`BR`) được đánh số thứ tự và phân loại rõ ràng theo nhóm: *Ràng buộc*, *Quy trình*, *Bảo mật*, *Đạo đức nghiên cứu*.
- Mỗi đặc tả Use Case trong Chương 3 gồm đầy đủ 06 thành phần: Tên Use Case, Tác nhân chính, Tiền điều kiện, Luồng sự kiện chính, Luồng thay thế / Luồng lỗi và Hậu điều kiện.
- Các từ khóa **SHALL**, **WILL**, **SHOULD** được sử dụng theo chuẩn IEEE 830 để biểu đạt mức độ bắt buộc (SHALL: bắt buộc tuyệt đối; SHOULD: khuyến nghị mạnh/mục tiêu phấn đấu; WILL: mô tả hành vi tất yếu/cam kết).

#### 1.7.2 Quy ước đặt Mã định danh

- **Mục tiêu nghiên cứu & triển khai (GO):** `GO-xx` (ví dụ: `GO-01`)
- **Yêu cầu chức năng (FR):**
  - `FR-A-xx`: dành cho tác nhân Quản trị viên (Admin)
  - `FR-I-xx`: dành cho tác nhân Giảng viên (Instructor)
  - `FR-S-xx`: dành cho tác nhân Sinh viên (Student)
- **Quy tắc nghiệp vụ (BR):** `BR-xx` (ví dụ: `BR-01`)
- **Use Case (UC):** `UC_<Mã vai trò>_<Số thứ tự>`, trong đó `A` = Admin, `I` = Instructor, `S` = Student (ví dụ: `UC_S_01`, `UC_I_06`, `UC_A_04`)
- **Yêu cầu phi chức năng (NFR):** `NFR-xx` (ví dụ: `NFR-01`)

#### 1.7.3 Quy ước Đặc tả câu mẫu

Câu đặc tả yêu cầu tuân theo cấu trúc chuẩn:  
> **"Khi [tác nhân / sự kiện kích hoạt] thực hiện [hành động], hệ thống SHALL/WILL/SHOULD [thực hiện chức năng] [đối tượng] [điều kiện / ràng buộc]."**

*Ví dụ:* "Khi sinh viên xác nhận bản Transcript hợp lệ và nhấn gửi chấm điểm, hệ thống SHALL chuyển ngữ cảnh câu hỏi, đáp án mẫu và Rubric sang Dịch vụ AI để chấm điểm theo từng tiêu chí và trả về kết quả trong vòng ≤ 30 giây."

### 1.8 Tổng quan hệ thống

Hệ thống vận hành theo kiến trúc hướng dịch vụ gồm **03 thành phần độc lập** nhằm tách bạch rõ trách nhiệm lưu trữ dữ liệu nghiệp vụ với pipeline xử lý AI (STT và LLM):

1. **Front-end Web App (Angular):** Cung cấp giao diện trực quan theo từng vai trò (Sinh viên, Giảng viên, Quản trị viên); tích hợp Web Audio API / MediaRecorder API để ghi âm trực tiếp câu trả lời tiếng Việt, hiển thị tiến trình xử lý, hỗ trợ duyệt/sửa Transcript, xem phản hồi AI chi tiết và thực hiện chấm đối chiếu mẫu.
2. **Back-end Core API (Spring Boot – Java 21):** Là cổng API duy nhất mà trình duyệt gọi tới (`/api/**`). Chịu trách nhiệm xác thực JWT, kiểm soát phân quyền RBAC, quản lý học phần, phiên bản câu hỏi/Rubric, vòng đời phiên luyện tập, lưu dữ liệu quan hệ vào **PostgreSQL**, lưu tệp ghi âm vào **Private Object Storage** và điều phối giao tiếp nội bộ sang AI Service.
3. **AI Service (Python FastAPI):** Dịch vụ nội bộ chuyên trách xử lý AI theo mẫu thiết kế **Adapter Pattern**, bao gồm:
   - *Pipeline STT:* Chuyển đổi giọng nói tiếng Việt thành văn bản (sử dụng Whisper / faster-whisper / Groq Whisper API hoặc giải pháp tương đương).
   - *Pipeline Đánh giá ngữ nghĩa (LLM Grading):* Sử dụng Mô hình ngôn ngữ lớn (Gemini / OpenAI GPT hoặc tương đương) kết hợp Đáp án mẫu, Chỉ dẫn chấm điểm (Rubric) và ngữ cảnh giáo trình bổ trợ (Hybrid RAG) để chấm điểm theo tiêu chí, trích dẫn bằng chứng, chỉ ra lỗi sai/ý thiếu và sinh gợi ý cải thiện theo định dạng JSON chuẩn hóa.

```mermaid
flowchart LR
  User["Trình duyệt người dùng (Mic / Loa)"] --> FE["Angular Frontend (:4200)"]
  FE -->|"HTTPS / REST (/api)"| BE["Spring Boot Backend (:8080)"]
  BE --> DB[("PostgreSQL (Dữ liệu nghiệp vụ & lịch sử)")]
  BE --> OBJ[("Private Object Storage (Tệp âm thanh)")]
  BE -->|"HTTP nội bộ + Service Key"| AI["FastAPI AI Service (:8000)"]
  AI --> STT["STT Adapter (Whisper / API)"]
  AI --> LLM["LLM Adapter (Gemini / OpenAI)"]
  AI --> RAG["Kho giáo trình tham khảo (Hybrid RAG)"]
```

*[Hình 1.1: Sơ đồ kiến trúc tổng quan 3 dịch vụ của hệ thống]*

Để đảm bảo mọi lỗi đường truyền hoặc lỗi mô hình AI đều có thể phục hồi mà không làm mất bản ghi âm hay tạo trùng lặp kết quả, mỗi phiên luyện tập tuân theo máy trạng thái (State Machine) chặt chẽ như Hình 1.2:

```mermaid
stateDiagram-v2
  [*] --> draft: Sinh viên khởi tạo phiên
  draft --> recording: Bắt đầu ghi âm
  recording --> uploaded: Tải tệp âm thanh thành công
  uploaded --> transcribing: Gửi sang AI Service chạy STT
  transcribing --> transcript_review: Nhận dạng STT thành công
  transcribing --> transcription_failed: STT thất bại hoặc audio rỗng
  transcription_failed --> transcribing: Thử lại STT
  transcript_review --> grading: Sinh viên xác nhận Transcript
  grading --> completed: LLM chấm điểm và kiểm chứng JSON hợp lệ
  grading --> grading_failed: LLM lỗi hoặc JSON sai cấu trúc
  grading_failed --> grading: Thử lại chấm điểm AI
  draft --> cancelled: Hủy phiên
  recording --> cancelled: Hủy phiên
  transcript_review --> cancelled: Hủy phiên
  completed --> [*]
  cancelled --> [*]
```

*[Hình 1.2: Sơ đồ vòng đời trạng thái của một Phiên luyện tập vấn đáp]*

#### 1.8.1 Lưu ý kiến trúc triển khai thực tế và lộ trình chuẩn hóa

Trong quá trình phát triển cuốn chiếu theo phương pháp **Agile** (nêu tại mục Cách tiếp cận nghiên cứu của Thuyết minh), hệ thống được phân định rõ giữa **Kiến trúc giai đoạn Prototype / Thử nghiệm nhanh** và **Kiến trúc chuẩn hóa mục tiêu cho Pilot Test / Triển khai chính thức** nhằm tối ưu tốc độ kiểm thử thuật toán AI nhưng vẫn đảm bảo tính toàn vẹn, bảo mật và tái lập khoa học:

*Bảng 1.5: So sánh kiến trúc triển khai giai đoạn Prototype và kiến trúc chuẩn hóa mục tiêu*

| Khía cạnh kiến trúc | Giai đoạn Prototype / Phát triển cuốn chiếu | Giai đoạn Chuẩn hóa Pilot Test / Production (Mục tiêu SRS) |
|---|---|---|
| **Ranh giới giao tiếp AI Service** | Frontend Angular được phép gọi trực tiếp một số endpoint nội bộ của FastAPI (`:8000` qua cấu hình CORS cục bộ như `/ai/transcriptions/*`, `/ai/evaluations`, `/ai/rag/*`, `/ai/config`) để tăng tốc thử nghiệm độc lập pipeline STT/RAG/LLM. | Toàn bộ lưu lượng từ trình duyệt đi **100% qua Spring Boot Backend (`/api/**`)**; Backend kiểm tra JWT/RBAC rồi chuyển tiếp sang FastAPI nội bộ kèm khóa dịch vụ `X-Internal-Service-Key` (`NFR-11`). |
| **Lược đồ lưu trữ phiên luyện tập** | Lưu gọn trên bảng `practice_records` (gồm `transcript`, `audio_url`, `total_score`, `evaluation_json`, `instructor_score`, `instructor_notes`) để hoàn thiện nhanh luồng đầu–cuối. | Tách đầy đủ các bảng chuẩn hóa (`practice_sessions`, `audio_assets`, `transcription_runs`, `evaluation_runs`, `evaluation_criterion_scores`, `human_reviews`, `human_review_criterion_scores`, `research_consents`) để tính tự động `WER`, `MAE` theo từng tiêu chí và tái lập nhiều lần chạy (`NFR-20`). |
| **Lưu trữ tệp âm thanh** | Lưu tệp cục bộ tại thư mục riêng tư `data/audio/` của Backend và kiểm soát stream qua JWT (`/api/practice-records/audio/{fileName}`). | Lưu tại Private Object Storage (MinIO / S3-compatible hoặc phân vùng lưu trữ riêng) kèm mã băm `SHA-256` và tác vụ nền tự xóa theo `expires_at` (`NFR-13`). |
| **Quản lý hạn mức API AI** | Hỗ trợ xoay vòng đa khóa `GEMINI_API_KEYS` (Round-Robin + Cooldown 60s/300s khi gặp lỗi `429 / RESOURCE_EXHAUSTED`) trong `ai-service` để tiết kiệm kinh phí NCKH. | Tiếp tục duy trì cơ chế đa khóa kèm ghi nhật ký mức tiêu thụ token/lượt gọi và cảnh báo ngưỡng chi phí trên giao diện quản trị (`FR-A-17`, `NFR-21`). |
| **Kho giáo trình tham khảo (Hybrid RAG)** | Tích hợp hoàn chỉnh ChromaDB (Dense Vector) + BM25 (Sparse) + công thức dung hợp thứ hạng RRF (k = 60), OCR Tesseract (`vie` + `eng`) và đồng bộ từ Google Drive (`/api/drive/upload`). | Chuẩn hóa kiểm soát quyền truy cập kho tài liệu theo từng học phần và khóa cứng nguyên tắc ưu tiên Đáp án mẫu + Rubric giảng viên cao hơn ngữ cảnh RAG (`BR-16`). |

---

## 2. YÊU CẦU CHỨC NĂNG

### 2.1 Các tác nhân

Hệ thống phân định cấu trúc người dùng thành **03 tác nhân con người chính** trực tiếp vận hành phần mềm (Quản trị viên, Giảng viên, Sinh viên), cùng với tác nhân **Khách** (chưa đăng nhập) và tác nhân hệ thống bên ngoài là **Dịch vụ AI (STT & LLM)**. Một tài khoản có thể đảm nhiệm nhiều vai trò thông qua bảng `user_roles` (ví dụ: Giảng viên đồng thời đảm nhận vai trò đánh giá thực nghiệm NCKH). Sự tương tác vào mọi chức năng nghiệp vụ đều bị ràng buộc bởi điều kiện bắt buộc đăng nhập và kiểm tra phân quyền tại Backend.

*Bảng 2.1: Ma trận mô tả chi tiết vai trò và quyền hạn của các tác nhân*

| STT | Tác nhân | Vai trò hệ thống | Phạm vi quyền hạn tối đa |
|---:|---|---|---|
| 1 | **Quản trị viên (Admin)** | Quản trị hạ tầng vận hành phần mềm, phân quyền tài khoản, giám sát cấu hình AI Service và trích xuất dữ liệu nghiên cứu | Tạo/khóa/mở khóa/phân quyền tài khoản; quản trị toàn bộ danh mục học phần và phân công giảng viên; giám sát trạng thái AI Service và chọn mô hình LLM/phiên bản Prompt mặc định; xem báo cáo vận hành, xuất dữ liệu nghiên cứu khử định danh và gửi thông báo toàn hệ thống |
| 2 | **Giảng viên (Instructor)** | Quản lý công tác chuyên môn sư phạm, xây dựng ngân hàng câu hỏi, chỉ dẫn chấm điểm (Rubric) và thực hiện chấm đối chiếu NCKH | Tạo/chỉnh sửa/đóng học phần phụ trách và quản lý sinh viên ghi danh; biên soạn câu hỏi, đáp án mẫu, giáo trình tham khảo và thiết lập Rubric theo phiên bản; xem lịch sử phiên luyện tập trong học phần; chấm đối chiếu độc lập (Blind Review), xem thống kê sai lệch MAE và chạy thử nghiệm đánh giá lại theo Prompt mới |
| 3 | **Sinh viên (Student)** | Chủ thể trung tâm rèn luyện kỹ năng trả lời thi vấn đáp bằng giọng nói tiếng Việt | Đăng ký/đăng nhập, quản lý hồ sơ và đồng thuận tham gia nghiên cứu; xem học phần đã ghi danh, chọn hoặc rút ngẫu nhiên câu hỏi; ghi âm trả lời (5–7 phút), nghe lại, nộp audio; xem/chỉnh sửa/xác nhận Transcript; nhận điểm AI theo từng tiêu chí, lỗi sai và hướng cải thiện; theo dõi lịch sử và tiến bộ cá nhân |
| 4 | **Dịch vụ AI (Tác nhân hệ thống)** | Hệ thống xử lý trí tuệ nhân tạo nội bộ (FastAPI + Whisper STT + Gemini/OpenAI LLM + Hybrid RAG) | Tiếp nhận yêu cầu từ Backend để chuyển đổi giọng nói tiếng Việt sang văn bản (STT), trích xuất ngữ cảnh giáo trình tham khảo, phân tích ngữ nghĩa câu trả lời theo Rubric và trả về kết quả chấm điểm dạng JSON có cấu trúc |

### 2.2 Các chức năng của hệ thống

#### 2.2.1 Chức năng của Quản trị viên (Admin)

*Bảng 2.2: Danh mục yêu cầu chức năng của Quản trị viên (Admin)*

| STT | ID | Nhóm chức năng | Tên chức năng | Đặc tả yêu cầu chức năng |
|---:|---|---|---|---|
| 1 | **FR-A-01** | Xác thực | Đăng nhập tài khoản | Khi quản trị viên nhập email và mật khẩu hợp lệ, hệ thống SHALL xác thực bằng mật khẩu đã băm bảo mật (BCrypt), cấp phát JWT và điều hướng tới giao diện quản trị mà không yêu cầu mã OTP trung gian. |
| 2 | **FR-A-02** | Quản lý tài khoản | Xem danh sách tài khoản | Khi quản trị viên truy cập mục Quản lý tài khoản, hệ thống SHALL hiển thị danh sách toàn bộ tài khoản trong hệ thống kèm họ tên, email, mã sinh viên/khoa, danh sách vai trò, trạng thái hoạt động (`Đang hoạt động`/`Bị khóa`) cùng bộ lọc tìm kiếm và các nút thao tác tương ứng. |
| 3 | **FR-A-03** | Quản lý tài khoản | Tạo tài khoản mới | Khi quản trị viên chọn tạo tài khoản mới và nhập đầy đủ các trường bắt buộc (họ tên, email duy nhất, mật khẩu ban đầu, vai trò), hệ thống SHALL tạo tài khoản mới với trạng thái `HOAT_DONG` và lưu mật khẩu ở dạng băm an toàn. |
| 4 | **FR-A-04** | Quản lý tài khoản | Phân quyền người dùng | Khi quản trị viên cập nhật vai trò của một tài khoản tại mục Quản lý tài khoản, hệ thống SHALL cho phép gán hoặc thu hồi các vai trò (`admin`, `instructor`, `student`) và áp dụng ngay ở lần xác thực tiếp theo. |
| 5 | **FR-A-05** | Quản lý tài khoản | Khóa tài khoản | Khi quản trị viên xác nhận khóa một tài khoản sinh viên hoặc giảng viên, hệ thống SHALL cập nhật trạng thái tài khoản sang `BI_KHOA`, ngăn không cho đăng nhập mới nhưng vẫn bảo toàn toàn bộ lịch sử luyện tập và dữ liệu nghiên cứu liên quan. |
| 6 | **FR-A-06** | Quản lý tài khoản | Mở khóa tài khoản | Khi quản trị viên xác nhận mở khóa một tài khoản đang ở trạng thái `BI_KHOA`, hệ thống SHALL khôi phục trạng thái tài khoản về `HOAT_DONG` để người dùng có thể đăng nhập lại. |
| 7 | **FR-A-07** | Quản lý tài khoản | Chỉnh sửa thông tin cá nhân | Khi quản trị viên cập nhật thông tin cá nhân của chính mình (họ tên, khoa/đơn vị, ảnh đại diện, đổi mật khẩu), hệ thống SHALL kiểm tra tính hợp lệ và lưu thay đổi vào CSDL; hệ thống SHALL không cho phép quản trị viên sửa trái phép thông tin cá nhân của tài khoản khác. |
| 8 | **FR-A-08** | Quản trị học phần | Xem danh sách toàn bộ học phần | Khi quản trị viên truy cập mục Quản lý học phần, hệ thống SHALL hiển thị toàn bộ học phần trong hệ thống kèm mã học phần, tên học phần, học kỳ, khoa/bộ môn, giảng viên phụ trách, số lượng câu hỏi, số sinh viên ghi danh và trạng thái hoạt động. |
| 9 | **FR-A-09** | Quản trị học phần | Tạo / Chỉnh sửa học phần và phân công giảng viên | Khi quản trị viên tạo mới hoặc chọn chỉnh sửa một học phần, hệ thống SHALL cho phép cập nhật mã học phần, tên, mô tả, học kỳ, khoa/bộ môn và gán một hoặc nhiều giảng viên phụ trách học phần đó. |
| 10 | **FR-A-10** | Quản trị học phần | Đóng / Ẩn học phần | Khi quản trị viên xác nhận đóng một học phần không còn sử dụng, hệ thống SHALL thực hiện khóa mềm (`is_active = false`) để ngừng tạo phiên luyện tập mới mà không xóa vật lý các câu hỏi, Rubric và dữ liệu phiên cũ. |
| 11 | **FR-A-11** | Giám sát & Cấu hình AI | Kiểm tra trạng thái AI Service | Khi quản trị viên truy cập Bảng điều khiển quản trị, hệ thống SHALL truy vấn endpoint sức khỏe của FastAPI AI Service để hiển thị trạng thái kết nối (Online/Offline), nhà cung cấp STT mặc định, mô hình LLM hiện hành, trạng thái cấu hình API Key và tình trạng kho tài liệu giáo trình tham khảo. |
| 12 | **FR-A-12** | Giám sát & Cấu hình AI | Cấu hình mô hình LLM và phiên bản Prompt mặc định | Khi quản trị viên chọn mô hình LLM hoặc phiên bản Prompt chấm điểm mặc định mới trên giao diện quản trị và nhấn lưu, hệ thống SHALL cập nhật cấu hình vận hành của AI Service và ghi nhận nhật ký thay đổi phục vụ tái lập thực nghiệm. |
| 13 | **FR-A-13** | Báo cáo & Dữ liệu nghiên cứu | Xem thống kê tổng quan hệ thống | Khi quản trị viên truy cập trang Báo cáo vận hành, hệ thống SHALL hiển thị tổng số người dùng theo từng vai trò, tổng số học phần đang hoạt động, tổng số phiên luyện tập theo trạng thái (hoàn tất, lỗi STT, lỗi chấm điểm) và tỷ lệ đồng thuận nghiên cứu. |
| 14 | **FR-A-14** | Báo cáo & Dữ liệu nghiên cứu | Xem biểu đồ hoạt động theo mốc thời gian | Khi quản trị viên chọn khoảng thời gian (tháng/năm hoặc đợt Pilot Test) trên trang báo cáo, hệ thống SHALL lọc dữ liệu và trực quan hóa số lượng phiên luyện tập, độ trễ trung bình STT/LLM và số tài khoản hoạt động dưới dạng biểu đồ cột/đường. |
| 15 | **FR-A-15** | Báo cáo & Dữ liệu nghiên cứu | Xuất báo cáo thống kê & Dữ liệu nghiên cứu khử định danh | Khi quản trị viên yêu cầu kết xuất dữ liệu phục vụ báo cáo NCKH, hệ thống SHALL xuất tệp CSV/JSON/Excel chỉ bao gồm các phiên có trạng thái đồng thuận hợp lệ (`research_consents`), đồng thời thay thế mọi thông tin định danh cá nhân (PII) bằng mã giả danh (`participant_code`). |
| 16 | **FR-A-16** | Hỗ trợ vận hành | Phát thông báo hệ thống & Tiếp nhận phản ánh lỗi | Khi quản trị viên truy cập mục Hỗ trợ vận hành, hệ thống SHALL hiển thị cảnh báo lỗi vận hành/sao lưu hoặc yêu cầu hỗ trợ từ người dùng, cho phép phản hồi trực tiếp và biên soạn gửi thông báo hệ thống đến toàn bộ tài khoản đang hoạt động. |
| 17 | **FR-A-17** | Giám sát & Cấu hình AI | Quản lý đa khóa API AI & Hạn mức sử dụng *(Mở rộng đã tích hợp)* | Khi hệ thống vận hành AI Service với nhiều API Key dự phòng (`GEMINI_API_KEYS`), hệ thống SHALL tự động phân phối xoay vòng (Round-Robin), kích hoạt chuyển khóa dự phòng kèm thời gian nghỉ (Cooldown) khi gặp lỗi quá hạn mức (`429 / RESOURCE_EXHAUSTED`) và hiển thị trạng thái số khóa đang cấu hình trên trang quản trị mà không lộ giá trị khóa. |
| 18 | **FR-A-18** | Giám sát & An toàn | Xem nhật ký kiểm toán hệ thống (Audit Log) *(Đề xuất mở rộng)* | Khi quản trị viên truy cập mục Nhật ký kiểm toán, hệ thống SHOULD hiển thị lịch sử các thao tác quan trọng (phân quyền, khóa tài khoản, đổi mô hình LLM, đổi phiên bản Prompt, xuất dữ liệu nghiên cứu) kèm người thực hiện và dấu thời gian phục vụ truy vết thực nghiệm. |
| 19 | **FR-A-19** | Giám sát & Cấu hình AI | Quản lý kho phiên bản Prompt (Prompt Repository) *(Đề xuất mở rộng)* | Khi quản trị viên truy cập mục Quản lý Prompt, hệ thống SHOULD cho phép xem danh sách các phiên bản Prompt chấm điểm và hiệu đính (`prompt_version`), tạo phiên bản mới, kích hoạt làm mặc định hoặc khôi phục (rollback) về phiên bản trước đó và ghi nhận vào Audit Log. |
| 20 | **FR-A-20** | Giám sát & Cấu hình AI | Giám sát hạn mức Token, Chi phí & Hiệu năng AI (AI Observability) *(Đề xuất mở rộng)* | Khi quản trị viên truy cập bảng điều khiển giám sát AI nâng cao, hệ thống SHOULD thống kê số lượt gọi STT/LLM, lượng token tiêu thụ theo ngày/học phần, độ trễ xử lý trung bình (`processing_ms`) và trạng thái chi tiết từng API Key trong pool xoay vòng (`Active` / `Cooldown` / `Exhausted`). |

#### 2.2.2 Chức năng của Giảng viên (Instructor)

*Bảng 2.3: Danh mục yêu cầu chức năng của Giảng viên (Instructor)*

| STT | ID | Nhóm chức năng | Tên chức năng | Đặc tả yêu cầu chức năng |
|---:|---|---|---|---|
| 1 | **FR-I-01** | Xác thực | Đăng nhập tài khoản | Khi giảng viên nhập email và mật khẩu hợp lệ (hoặc đăng nhập Google OAuth2 `@qnu.edu.vn`), hệ thống SHALL xác thực tài khoản và điều hướng tới không gian làm việc của giảng viên. |
| 2 | **FR-I-02** | Quản lý học phần | Tạo học phần | Khi giảng viên nhập đầy đủ thông tin học phần mới (mã học phần, tên học phần, mô tả, học kỳ, khoa/bộ môn), hệ thống SHALL kiểm tra tính hợp lệ, lưu học phần và tự động phân công giảng viên đó làm người phụ trách. |
| 3 | **FR-I-03** | Quản lý học phần | Chỉnh sửa thông tin học phần | Khi giảng viên cập nhật thông tin học phần mình phụ trách, hệ thống SHALL kiểm tra tính hợp lệ của dữ liệu và lưu các thay đổi vào CSDL. |
| 4 | **FR-I-04** | Quản lý học phần | Đóng / Ẩn học phần phụ trách | Khi giảng viên xác nhận đóng một học phần phụ trách, hệ thống SHALL chuyển trạng thái học phần sang ngừng hoạt động (`is_active = false`) để chặn phiên luyện tập mới nhưng vẫn giữ nguyên dữ liệu lịch sử để tra cứu. |
| 5 | **FR-I-05** | Quản lý học phần | Quản lý danh sách sinh viên ghi danh | Khi giảng viên thao tác tại mục Sinh viên của học phần phụ trách, hệ thống SHALL cho phép thêm lẻ sinh viên theo email/mã sinh viên, nhập danh sách hàng loạt hoặc gỡ sinh viên khỏi học phần (không trùng lặp ghi danh). |
| 6 | **FR-I-06** | Quản lý câu hỏi & học liệu | Tạo câu hỏi vấn đáp và đáp án tham chiếu | Khi giảng viên nhập thông tin câu hỏi thuộc học phần phụ trách (tiêu đề, nội dung câu hỏi, chủ đề, độ khó, thời lượng gợi ý 300–420 giây tương ứng 5–7 phút, thẻ từ khóa và đáp án tham chiếu/các ý chính), hệ thống SHALL tạo câu hỏi kèm `QuestionVersion` phiên bản 1. |
| 7 | **FR-I-07** | Quản lý câu hỏi & học liệu | Chỉnh sửa câu hỏi theo cơ chế phiên bản | Khi giảng viên chỉnh sửa nội dung câu hỏi đã từng phát sinh phiên luyện tập, hệ thống SHALL tự động tạo một `QuestionVersion` mới (`version_no + 1`) thay vì ghi đè bản cũ nhằm bảo toàn tính nhất quán lịch sử. |
| 8 | **FR-I-08** | Quản lý câu hỏi & học liệu | Bật/tắt và tìm kiếm câu hỏi | Khi giảng viên truy cập ngân hàng câu hỏi học phần, hệ thống SHALL cho phép bật/tắt trạng thái hiển thị (`is_active`) của câu hỏi và tìm kiếm/lọc theo chủ đề, độ khó hoặc từ khóa. |
| 9 | **FR-I-09** | Quản lý câu hỏi & học liệu | Quản lý tài liệu giáo trình tham khảo | Khi giảng viên tải lên tệp giáo trình/bài giảng (PDF/DOCX/TXT) cho học phần, hệ thống SHALL chuyển tài liệu sang AI Service để lập chỉ mục kho tri thức tham khảo (Hybrid RAG) và cho phép giảng viên kiểm thử truy xuất hoặc xóa tài liệu không phù hợp. |
| 10 | **FR-I-10** | Quản lý câu hỏi & học liệu | Nhập câu hỏi hàng loạt và duyệt bản nháp | Khi giảng viên tải lên tệp ngân hàng câu hỏi (Word/Excel), hệ thống SHALL bóc tách danh sách câu hỏi, khởi tạo bản nháp đáp án/Rubric (nếu được yêu cầu) để giảng viên kiểm duyệt, hiệu đính và phê duyệt lưu chính thức vào học phần. |
| 11 | **FR-I-11** | Quản lý Rubric | Thiết lập Chỉ dẫn chấm điểm (Rubric) | Khi giảng viên tạo Rubric cho một phiên bản câu hỏi, hệ thống SHALL cho phép nhập chỉ dẫn chấm điểm tổng quát (`grading_instructions`) và danh sách các tiêu chí gồm thứ tự, tên tiêu chí, mô tả yêu cầu đạt điểm và điểm tối đa (`max_score`). |
| 12 | **FR-I-12** | Quản lý Rubric | Cập nhật Rubric theo phiên bản và kiểm tra tổng điểm | Khi giảng viên lưu hoặc cập nhật Rubric, hệ thống SHALL xác thực có tối thiểu 01 tiêu chí, mọi `max_score > 0`, tổng điểm bằng đúng tổng điểm các tiêu chí (ví dụ 10.00); nếu Rubric cũ đã được phiên luyện tập sử dụng, hệ thống SHALL tạo `RubricVersion` mới (`version_no + 1`). |
| 13 | **FR-I-13** | Quản lý Rubric | Xem trước cấu trúc chấm điểm gửi AI | Khi giảng viên chọn chức năng Xem trước Rubric, hệ thống SHALL hiển thị đầy đủ cấu trúc câu hỏi, đáp án tham chiếu và bảng tiêu chí Rubric sẽ được đóng gói gửi sang LLM để giảng viên rà soát trước khi kích hoạt. |
| 14 | **FR-I-14** | Theo dõi & Chấm đối chiếu | Xem danh sách phiên luyện tập của học phần | Khi giảng viên truy cập mục Lịch sử luyện tập của học phần phụ trách, hệ thống SHALL hiển thị danh sách các phiên luyện tập (của các phiên hợp lệ trong phạm vi cho phép), hỗ trợ lọc theo câu hỏi, trạng thái, điểm AI và cờ `needs_human_review`. |
| 15 | **FR-I-15** | Theo dõi & Chấm đối chiếu | Xem chi tiết bài làm của sinh viên | Khi giảng viên chọn một phiên luyện tập cụ thể, hệ thống SHALL hiển thị câu hỏi (đúng phiên bản), trình phát lại tệp âm thanh (nếu còn thời hạn lưu trữ), Transcript gốc (STT), Transcript sinh viên đã xác nhận và bảng điểm/nhận xét chi tiết của AI. |
| 16 | **FR-I-16** | Theo dõi & Chấm đối chiếu | Chấm điểm đối chiếu độc lập (Blind Review) và gắn nhận xét | Khi giảng viên thực hiện chấm mẫu cho một phiên luyện tập, hệ thống SHALL cung cấp tùy chọn ẩn điểm AI (Blind Review), cho phép giảng viên nhập điểm theo đúng từng tiêu chí của `RubricVersion` đã dùng kèm nhận xét chuyên môn và lưu bản ghi `DanhGiaDoiChieuGiangVien`. |
| 17 | **FR-I-17** | Đánh giá thực nghiệm (NCKH) | Xem thống kê đối soát AI – Giảng viên (MAE) | Khi giảng viên truy cập màn hình Phân tích đối soát của học phần, hệ thống SHALL tự động tính và hiển thị số lượng mẫu đã đối chiếu, độ lệch trung bình tuyệt đối (**MAE**) tổng điểm và theo từng tiêu chí, sai lệch lớn nhất và danh sách các trường hợp chênh lệch cao để phân tích nguyên nhân. |
| 18 | **FR-I-18** | Đánh giá thực nghiệm (NCKH) | Thử nghiệm đánh giá lại theo phiên bản Prompt/Model mới | Khi giảng viên/nghiên cứu viên chọn một tập phiên mẫu đã xác nhận Transcript và chọn `prompt_version` hoặc `model_version` mới, hệ thống SHALL kích hoạt lượt chạy đánh giá mới (`LuotDanhGiaAI` mới, không ghi đè lượt cũ) để so sánh sự cải thiện của chỉ số MAE. |
| 19 | **FR-I-19** | Quản lý câu hỏi & học liệu | Đồng bộ giáo trình Google Drive & OCR tài liệu scan *(Mở rộng đã tích hợp)* | Khi giảng viên đồng bộ tệp giáo trình từ Google Drive hoặc tải lên tệp PDF/ảnh scan, hệ thống SHALL tự động nhận dạng văn bản bằng OCR (Tesseract tiếng Việt `vie` và tiếng Anh `eng`), lập chỉ mục vào kho Hybrid RAG (ChromaDB + BM25 + RRF) và cho phép xem trước tài liệu. |
| 20 | **FR-I-20** | Phân tích sư phạm | Phân tích lỗ hổng kiến thức lớp học *(Mở rộng đã tích hợp)* | Khi giảng viên truy cập trang Phân tích học tập của học phần phụ trách, hệ thống SHALL tổng hợp dữ liệu các phiên luyện tập để hiển thị top câu hỏi có điểm thấp nhất, tiêu chí Rubric đạt thấp, chủ đề yếu, các ý thiếu lặp lại nhiều nhất và sinh nhận định gợi ý giảng dạy. |
| 21 | **FR-I-21** | Quản lý câu hỏi & học liệu | Sinh câu hỏi vấn đáp & bản nháp Rubric từ giáo trình RAG *(Đề xuất mở rộng)* | Khi giảng viên chọn một chương hoặc chủ đề trong kho giáo trình của học phần và yêu cầu sinh đề, hệ thống SHOULD ứng dụng Hybrid RAG và LLM để khởi tạo bản nháp câu hỏi vấn đáp, đáp án tham chiếu và Rubric thang 10 ở trạng thái `ai_draft` chờ giảng viên kiểm duyệt và phê duyệt. |
| 22 | **FR-I-22** | Quản lý câu hỏi & học liệu | Quản lý từ điển thuật ngữ chuyên ngành học phần *(Đề xuất mở rộng)* | Khi giảng viên khai báo danh sách thuật ngữ chuyên ngành trọng tâm của học phần (ví dụ: *Normalization, ACID, Deadlock, B-Tree*), hệ thống SHOULD nạp bộ từ điển này làm ngữ cảnh gợi ý cho pipeline STT và bước hiệu đính chính tả AI nhằm giảm tỷ lệ lỗi từ (`WER`). |
| 23 | **FR-I-23** | Quản lý lớp & Giao bài | Giao bài tập ôn luyện có thời hạn (Practice Assignment) *(Đề xuất mở rộng)* | Khi giảng viên chọn một tập câu hỏi trong học phần phụ trách và thiết lập hạn hoàn thành (`deadline`), hệ thống SHOULD tạo nhiệm vụ ôn luyện cho sinh viên đã ghi danh trong học phần và hiển thị bảng theo dõi tỷ lệ hoàn thành của từng sinh viên. |
| 24 | **FR-I-24** | Báo cáo & Học liệu | Xuất bộ đề vấn đáp & Báo cáo lỗ hổng kiến thức lớp học *(Đề xuất mở rộng)* | Khi giảng viên yêu cầu kết xuất tài liệu giảng dạy từ học phần phụ trách, hệ thống SHOULD cho phép xuất ngân hàng câu hỏi kèm đáp án tham chiếu/Rubric (Word/PDF/Excel) hoặc xuất báo cáo tổng kết lỗ hổng kiến thức của lớp. |

#### 2.2.3 Chức năng của Sinh viên (Student)

*Bảng 2.4: Danh mục yêu cầu chức năng của Sinh viên (Student)*

| STT | ID | Nhóm chức năng | Tên chức năng | Đặc tả yêu cầu chức năng |
|---:|---|---|---|---|
| 1 | **FR-S-01** | Quản lý tài khoản | Đăng ký tài khoản mới | Khi sinh viên truy cập trang đăng ký, hệ thống SHALL cho phép tạo tài khoản bằng họ tên, email duy nhất (ưu tiên `@st.qnu.edu.vn`), mã sinh viên và mật khẩu (tối thiểu 8 ký tự), hoặc đăng nhập nhanh qua Google OAuth2. |
| 2 | **FR-S-02** | Quản lý tài khoản | Đăng nhập tài khoản | Khi sinh viên nhập email và mật khẩu hợp lệ trên trang đăng nhập, hệ thống SHALL xác thực, cấp JWT và chuyển hướng đến Bảng điều khiển sinh viên mà không yêu cầu mã OTP. |
| 3 | **FR-S-03** | Quản lý tài khoản & Riêng tư | Cập nhật hồ sơ và Quản lý đồng thuận nghiên cứu | Khi sinh viên truy cập trang Hồ sơ cá nhân, hệ thống SHALL cho phép cập nhật thông tin cá nhân, đổi mật khẩu và chủ động cấp hoặc thu hồi đồng thuận (`research_consents`) cho phép sử dụng dữ liệu luyện tập (transcript, điểm, có/không bao gồm audio) cho mục đích NCKH. |
| 4 | **FR-S-04** | Quản lý học phần & Câu hỏi | Xem danh sách học phần đã ghi danh | Sau khi đăng nhập thành công, hệ thống SHALL hiển thị danh sách các học phần đang mở mà sinh viên đã được ghi danh kèm thống kê số câu hỏi hiện có và các phiên luyện tập gần nhất. |
| 5 | **FR-S-05** | Quản lý học phần & Câu hỏi | Lọc và chọn câu hỏi ôn luyện | Khi sinh viên truy cập một học phần đã ghi danh, hệ thống SHALL hiển thị danh sách các câu hỏi đang mở (`is_active = true`), cho phép tìm kiếm/lọc theo chủ đề, độ khó hoặc bấm nút "Rút câu hỏi ngẫu nhiên" để mô phỏng bốc thăm đề vấn đáp thực tế. |
| 6 | **FR-S-06** | Luyện tập & Ghi âm | Khởi tạo phiên luyện tập vấn đáp | Khi sinh viên chọn một câu hỏi hợp lệ và nhấn "Bắt đầu luyện tập", hệ thống SHALL tạo một phiên luyện tập mới ở trạng thái `draft`, chụp cố định `question_version_id` và `rubric_version_id` hiện hành; chặn tạo phiên nếu câu hỏi chưa có Rubric hợp lệ. |
| 7 | **FR-S-07** | Luyện tập & Ghi âm | Kiểm tra Microphone, Ghi âm hoặc Chọn tệp âm thanh có sẵn | Khi sinh viên vào phòng luyện tập, hệ thống SHALL yêu cầu quyền truy cập Microphone của trình duyệt, hỗ trợ thao tác Bắt đầu, Tạm dừng/Tiếp tục và Dừng ghi âm giọng nói tiếng Việt kèm đồng hồ đếm thời gian trực tiếp và cảnh báo nhẹ khi gần đạt khung thời lượng gợi ý 5–7 phút; đồng thời cho phép tải lên tệp âm thanh ghi sẵn hợp lệ để luyện tập/kiểm thử. |
| 8 | **FR-S-08** | Luyện tập & Ghi âm | Nghe lại, Ghi lại hoặc Hủy phiên | Sau khi dừng ghi âm, hệ thống SHALL cho phép sinh viên phát lại bản ghi âm để tự kiểm tra chất lượng âm thanh, chọn "Ghi lại" nếu chưa đạt yêu cầu hoặc "Hủy phiên" (`cancelled`) trước khi gửi lên máy chủ. |
| 9 | **FR-S-09** | Luyện tập & Ghi âm | Tải lên tệp âm thanh an toàn | Khi sinh viên nhấn "Gửi bài ghi âm", hệ thống SHALL kiểm tra định dạng (`webm`, `wav`, `mp3`, `m4a`, `ogg`), dung lượng (≤ 25 MB) và thời lượng hợp lệ (> 3 giây và ≤ 10 phút), tính mã băm SHA-256, lưu vào vùng lưu trữ riêng tư, chuyển phiên sang `uploaded` và hỗ trợ thử lại nếu gián đoạn mạng. |
| 10 | **FR-S-10** | Chuyển đổi STT | Tự động chuyển giọng nói tiếng Việt sang văn bản | Ngay sau khi tệp âm thanh được lưu thành công, hệ thống SHALL chuyển trạng thái phiên sang `transcribing`, gọi Dịch vụ AI (STT Whisper/API) để nhận dạng giọng nói tiếng Việt, lưu kết quả vào `LuotChuyenDoiSTT` (giữ nguyên `raw_transcript`) và cho phép thử lại nếu xảy ra lỗi STT. |
| 11 | **FR-S-11** | Chuyển đổi STT | Xem, chỉnh sửa và xác nhận Transcript | Khi bước STT hoàn tất (`transcript_review`), hệ thống SHALL hiển thị văn bản nhận dạng để sinh viên đọc lại, chỉnh sửa lỗi chính tả hoặc thuật ngữ chuyên ngành CNTT và nhấn "Xác nhận & Chấm điểm"; hệ thống SHALL cảnh báo và chặn gửi chấm nếu văn bản rỗng hoặc quá ngắn. |
| 12 | **FR-S-12** | Chấm điểm & Phản hồi AI | Chấm điểm tự động theo Rubric bằng LLM | Khi sinh viên xác nhận Transcript, hệ thống SHALL chuyển phiên sang `grading`, gửi câu hỏi, đáp án mẫu, Rubric và `transcript_text` sang Dịch vụ AI để chấm điểm ngữ nghĩa, kiểm chứng tính hợp lệ của JSON trả về (điểm tiêu chí không âm, không vượt `max_score`, khớp tổng điểm) và lưu kết quả vào `LuotDanhGiaAI`. |
| 13 | **FR-S-13** | Chấm điểm & Phản hồi AI | Xem kết quả chấm điểm chi tiết và gợi ý cải thiện | Khi phiên luyện tập đạt trạng thái `completed`, hệ thống SHALL hiển thị tổng điểm trên thang điểm tối đa, bảng điểm từng tiêu chí kèm dẫn chứng trích trực tiếp từ câu trả lời, danh sách điểm mạnh, lỗi sai/ý thiếu, đề xuất hướng cải thiện cụ thể và nhãn thông báo đây là kết quả tham khảo hỗ trợ ôn luyện. |
| 14 | **FR-S-14** | Lịch sử & Tiến bộ | Xem danh sách lịch sử luyện tập cá nhân | Khi sinh viên truy cập mục Lịch sử luyện tập, hệ thống SHALL hiển thị toàn bộ các phiên luyện tập của chính sinh viên đó (sắp xếp mới nhất trước) kèm bộ lọc theo học phần, câu hỏi và trạng thái phiên. |
| 15 | **FR-S-15** | Lịch sử & Tiến bộ | Xem lại chi tiết phiên luyện tập cũ | Khi sinh viên chọn một phiên đã hoàn tất trong lịch sử, hệ thống SHALL hiển thị đầy đủ đề bài đúng phiên bản lúc làm, Transcript đã xác nhận, phản hồi chi tiết của AI, nhận xét đối chiếu của giảng viên (nếu có) và trình phát audio (nếu tệp chưa hết hạn lưu trữ). |
| 16 | **FR-S-16** | Lịch sử & Tiến bộ | So sánh tiến bộ qua nhiều lần thử và Luyện lại | Khi sinh viên xem lại một câu hỏi đã luyện tập nhiều lần, hệ thống SHALL hiển thị bảng/biểu đồ xu hướng điểm số qua các lần thử theo thời gian và cung cấp nút "Luyện lại câu hỏi này" để khởi tạo nhanh phiên mới. |
| 17 | **FR-S-17** | Chuyển đổi STT | Tự động hiệu đính chính tả & chuẩn hóa thuật ngữ CNTT *(Mở rộng đã tích hợp)* | Sau khi STT tạo văn bản thô hoặc khi sinh viên nhấn "Hiệu đính bằng AI" tại màn hình duyệt Transcript, hệ thống SHALL gọi LLM chuẩn hóa chính tả và thuật ngữ chuyên ngành CNTT dựa theo ngữ cảnh câu hỏi và Rubric, đồng thời giữ nguyên bản `raw_transcript` gốc để so sánh đối chiếu. |
| 18 | **FR-S-18** | Luyện tập & Hỗ trợ | Xem gợi ý ôn tập đa cấp (Hint Box) *(Mở rộng đã tích hợp)* | Khi sinh viên đang chuẩn bị trả lời ở chế độ ôn luyện thông thường và mở Hộp gợi ý, hệ thống SHALL cung cấp gợi ý phân cấp gồm Mức 1 (Từ khóa trọng tâm – `keywords`) và Mức 2 (Dàn ý các bước trình bày – `outline`) sinh từ AI và giáo trình mà không tiết lộ nguyên văn đáp án mẫu. |
| 19 | **FR-S-19** | Chấm điểm & Phản hồi AI | Nghe phản hồi AI bằng giọng nói (TTS) & Xem trích dẫn giáo trình *(Mở rộng đã tích hợp)* | Tại màn hình Kết quả đánh giá, hệ thống SHALL cung cấp nút đọc to nhận xét/gợi ý cải thiện bằng giọng nói (TTS) và hiển thị các đoạn trích dẫn giáo trình nguồn (`rag_references`) gắn trực tiếp với từng lỗi sai hoặc ý thiếu để sinh viên ôn lại đúng phần kiến thức gốc. |
| 20 | **FR-S-20** | Mô phỏng thi thật | Thi thử vấn đáp theo bộ đề nhiều câu hỏi *(Đề xuất mở rộng)* | Khi sinh viên chọn chế độ "Thi thử mô phỏng (Mock Exam)" của một học phần, hệ thống SHOULD rút ngẫu nhiên bộ 2–3 câu hỏi liên tiếp, tắt hoàn toàn Hộp gợi ý, giới hạn tổng thời gian làm bài và tổng hợp bảng điểm chung của cả ca thi sau khi hoàn tất. |
| 21 | **FR-S-21** | Tương tác Socratic | Trả lời câu hỏi phụ đào sâu (Socratic Follow-up) *(Đề xuất mở rộng)* | Sau khi AI hoàn tất chấm câu trả lời chính và phát hiện các ý còn thiếu hoặc giải thích chưa rõ, hệ thống SHOULD cho phép sinh viên chọn "Trả lời câu hỏi phụ" do AI tự sinh theo phương pháp Socratic để rèn phản xạ trước câu hỏi vấn đáp mở rộng của giảng viên. |
| 22 | **FR-S-22** | Lịch sử & Tiến bộ | Lộ trình ôn tập cá nhân hóa & Nhắc ôn tập ngắt quãng *(Đề xuất mở rộng)* | Dựa trên lịch sử điểm số theo từng chủ đề và tiêu chí Rubric của sinh viên, hệ thống SHOULD hiển thị biểu đồ năng lực theo chủ đề và đề xuất danh sách câu hỏi có điểm yếu cần ôn lại theo chu kỳ lặp lại ngắt quãng (Spaced Repetition). |
| 23 | **FR-S-23** | Luyện tập & Hỗ trợ | Đánh dấu câu hỏi khó (Bookmark) & Ghi chú cá nhân *(Đề xuất mở rộng)* | Khi sinh viên xem câu hỏi hoặc kết quả phiên luyện tập, hệ thống SHOULD cho phép gắn cờ đánh dấu "Cần ôn lại" và lưu ghi chú cá nhân riêng tư gắn với câu hỏi đó để tra cứu nhanh ở các lần ôn tiếp theo. |

### 2.3 Business Rules

*Bảng 2.5: Danh mục Quy tắc nghiệp vụ (Business Rules)*

| ID | Quy tắc nghiệp vụ | Loại |
|---|---|---|
| **BR-01** | Một câu hỏi chỉ được mở cho sinh viên luyện tập khi câu hỏi đó ở trạng thái `is_active = true`, thuộc học phần đang mở và đã có ít nhất một phiên bản Rubric hợp lệ. | Ràng buộc |
| **BR-02** | Phiên bản câu hỏi (`QuestionVersion`) và phiên bản Rubric (`RubricVersion`) đã được ít nhất một phiên luyện tập tham chiếu là **bất biến** (không được sửa đè); mọi cập nhật của giảng viên đều tạo phiên bản mới (`version_no + 1`). | Quy trình |
| **BR-03** | Mỗi Rubric bắt buộc có tối thiểu 01 tiêu chí, mọi điểm tối đa tiêu chí `max_score > 0`, và `total_score` phải bằng chính xác tổng `max_score` của tất cả tiêu chí trong Rubric đó. | Ràng buộc |
| **BR-04** | Quá trình đánh giá tuân theo luồng tuần tự 2 bước bắt buộc: **Ghi âm/Tải lên → Chuyển đổi STT → Sinh viên duyệt & xác nhận Transcript → Chấm điểm LLM**. Chỉ Transcript đã được xác nhận và khác rỗng mới được gửi sang bước chấm điểm. | Quy trình |
| **BR-05** | Hệ thống luôn lưu tách biệt `raw_transcript` (đầu ra thô của máy STT) và `transcript_text` (bản sinh viên đã chỉnh sửa/xác nhận) để phục vụ tính tỷ lệ lỗi từ (WER) và đánh giá ảnh hưởng của STT trong NCKH. Sau khi đã gửi chấm, `transcript_text` bị khóa không cho sửa âm thầm. | Quy trình |
| **BR-06** | Kết quả JSON từ LLM bắt buộc phải vượt qua bước kiểm chứng tại Backend (`0 <= score <= max_score` cho từng tiêu chí, đầy đủ tiêu chí của Rubric, tổng điểm bằng tổng các tiêu chí) trước khi lưu như một kết quả hợp lệ; nếu sai định dạng, chuyển trạng thái `grading_failed` và cho phép thử lại. | Ràng buộc |
| **BR-07** | Tệp âm thanh tải lên chỉ chấp nhận các định dạng `audio/webm`, `audio/wav`, `audio/mp3`, `audio/m4a`; dung lượng tối đa 25 MB; thời lượng hợp lệ từ > 3 giây đến ≤ 10 phút (khung tối ưu thiết kế theo thuyết minh là 5–7 phút). | Ràng buộc |
| **BR-08** | Mỗi lần thử lại STT hoặc chấm điểm AI đều tạo một bản ghi lượt chạy mới (`LuotChuyenDoiSTT` / `LuotDanhGiaAI`) kèm metadata (`provider`, `model_version`, `prompt_version`, `processing_ms`), tuyệt đối không ghi đè lượt chạy trước đó. | Quy trình |
| **BR-09** | Điểm số và nhận xét do AI sinh ra chỉ mang tính chất **hỗ trợ ôn luyện và tham khảo**, không thay thế quyết định đánh giá chính thức của giảng viên hay điểm thi kết thúc học phần. | Quy trình |
| **BR-10** | Sinh viên chỉ được xem học phần mình đã ghi danh và chỉ được đọc/ghi các phiên luyện tập, tệp âm thanh, kết quả của chính mình (cô lập dữ liệu tuyệt đối). | Bảo mật |
| **BR-11** | Giảng viên chỉ được quản lý câu hỏi, Rubric và xem/chấm đối chiếu các phiên luyện tập thuộc học phần mình được phân công phụ trách. | Bảo mật |
| **BR-12** | Không cho phép xóa vật lý (hard delete) tài khoản, học phần hoặc câu hỏi đã có phiên luyện tập tham chiếu; áp dụng cơ chế khóa mềm (`is_active = false`) để bảo toàn toàn vẹn dữ liệu lịch sử. | Ràng buộc |
| **BR-13** | Việc sử dụng phần mềm ôn luyện không mặc nhiên đồng nghĩa với việc đồng ý tham gia nghiên cứu; dữ liệu chỉ được đưa vào gói xuất phân tích NCKH khi có bản ghi đồng thuận hợp lệ (`research_consents = GRANTED`) và đã được khử định danh hoàn toàn (thay bằng `participant_code`). | Đạo đức nghiên cứu |
| **BR-14** | Tệp âm thanh của sinh viên được lưu trong vùng lưu trữ riêng tư (Private Object Storage), không cấp đường dẫn công khai vĩnh viễn và tự động bị dọn dẹp sau khi hết thời hạn lưu trữ (`expires_at`, mặc định 90 ngày hoặc theo kế hoạch Pilot Test). | Bảo mật |
| **BR-15** | Người dùng chỉ được chỉnh sửa thông tin cá nhân của chính mình; sau 5 lần nhập sai mật khẩu liên tiếp, tài khoản bị tạm khóa đăng nhập trong 30 giây nhằm chống tấn công vét cạn (Brute-force). | Bảo mật |
| **BR-16** | Khi chấm điểm có kết hợp tài liệu giáo trình tham khảo (RAG), **Đáp án mẫu và Chỉ dẫn chấm điểm (Rubric) của giảng viên luôn có trọng số ưu tiên cao nhất**; đoạn trích RAG chỉ đóng vai trò bổ trợ nếu sinh viên diễn đạt mở rộng hợp lệ và bị bỏ qua nếu mâu thuẫn với đáp án giảng viên. | Quy trình |
| **BR-17** | Khi áp dụng bước hiệu đính chính tả & thuật ngữ CNTT bằng AI sau STT, hệ thống luôn lưu tách biệt `raw_transcript` (đầu ra thô STT), `corrected_transcript` (sau AI hiệu đính) và `transcript_text` (sau sinh viên xác nhận) để đo chính xác tác động của bước hiệu đính lên WER/MAE. | Quy trình |
| **BR-18** | Hộp gợi ý ôn tập (Hint Box) chỉ cung cấp từ khóa hoặc dàn ý gợi mở, không tiết lộ nguyên văn đáp án mẫu; khi sinh viên bật chế độ "Thi thử mô phỏng (Mock Exam)", Hộp gợi ý bị khóa hoàn toàn. | Quy trình |
| **BR-19** | Mọi câu hỏi và Rubric được AI khởi tạo tự động từ kho giáo trình RAG hoặc tệp nhập hàng loạt phải mang trạng thái bản nháp (`ai_draft`) và chỉ hiển thị cho sinh viên sau khi giảng viên kiểm duyệt, hiệu đính và phê duyệt chính thức (Human-in-the-loop). | Ràng buộc |
| **BR-20** | Cơ chế đa khóa API AI (Round-Robin + Cooldown) phải tự động cô lập tạm thời khóa gặp lỗi hạn mức (`429 / RESOURCE_EXHAUSTED`) hoặc lỗi xác thực và chuyển sang khóa dự phòng để không làm gián đoạn phiên luyện tập của sinh viên. | Quy trình |
| **BR-21** | Các phiên bản Prompt chấm điểm và hiệu đính (`prompt_version`) đã từng được dùng trong một lượt chạy `LuotDanhGiaAI` hoặc `LuotChuyenDoiSTT` là bất biến; mọi thay đổi cấu hình Prompt đều tạo phiên bản mới và ghi nhận vào Audit Log để bảo toàn tính tái lập thực nghiệm. | Quy trình |
| **BR-22** | Ghi chú ôn tập cá nhân và danh sách câu hỏi đánh dấu (Bookmark) của sinh viên là dữ liệu riêng tư tuyệt đối, chỉ chủ sở hữu được xem/chỉnh sửa và không đưa vào dữ liệu xuất nghiên cứu NCKH. | Bảo mật |

### 2.4 Biểu đồ Use Case tổng quan

```mermaid
flowchart LR
  Guest(["Khách"])
  Student(["Sinh viên"])
  Instructor(["Giảng viên"])
  Admin(["Quản trị viên"])
  AI(["Dịch vụ AI (STT & LLM)"])

  subgraph System["Tổng quan Hệ thống hỗ trợ ôn luyện thi vấn đáp sử dụng AI"]
    UC_AUTH["Đăng ký / Đăng nhập tài khoản"]
    UC_S1["Xem học phần & Chọn câu hỏi vấn đáp"]
    UC_S2["Luyện tập ghi âm & Duyệt Transcript (STT)"]
    UC_S3["Nhận chấm điểm tự động & Phản hồi AI"]
    UC_S4["Xem lịch sử, tiến bộ & Đồng thuận nghiên cứu"]

    UC_I1["Quản lý học phần & Ghi danh sinh viên"]
    UC_I2["Quản lý câu hỏi, Đáp án mẫu & Rubric"]
    UC_I3["Chấm đối chiếu độc lập & Thống kê MAE"]

    UC_A1["Quản lý tài khoản & Phân quyền"]
    UC_A2["Quản trị học phần & Cấu hình AI Service"]
    UC_A3["Quản lý báo cáo & Xuất dữ liệu nghiên cứu"]
  end

  Guest --- UC_AUTH
  Student -.->|"Kế thừa"| Guest
  Instructor -.->|"Kế thừa"| Guest
  Admin -.->|"Kế thừa"| Guest

  Student --- UC_S1
  Student --- UC_S2
  Student --- UC_S3
  Student --- UC_S4

  Instructor --- UC_I1
  Instructor --- UC_I2
  Instructor --- UC_I3

  Admin --- UC_A1
  Admin --- UC_A2
  Admin --- UC_A3

  UC_S2 --- AI
  UC_S3 --- AI
  UC_I2 --- AI
  UC_I3 --- AI
  UC_A2 --- AI
```

*[Hình 2.1: Biểu đồ Use Case tổng quan]*

### 2.5 Biểu đồ Use Case phân rã

#### 2.5.1 Phân rã cho tác nhân Quản trị viên

```mermaid
flowchart LR
  Admin(["Quản trị viên"])
  AI(["Dịch vụ AI"])

  subgraph AdminSystem["Phân rã Use Case cho tác nhân Quản trị viên (Admin)"]
    A01["UC_A_01: Đăng nhập tài khoản"]

    A_ACC["Quản lý tài khoản"]
    A02["UC_A_02: Xem danh sách tài khoản"]
    A03["UC_A_03: Tạo tài khoản mới"]
    A04["UC_A_04: Phân quyền người dùng"]
    A05["UC_A_05: Khóa tài khoản"]
    A06["UC_A_06: Mở khóa tài khoản"]
    A07["UC_A_07: Chỉnh sửa thông tin cá nhân"]

    A_CRS["Quản trị học phần"]
    A08["UC_A_08: Xem danh sách học phần"]
    A09["UC_A_09: Tạo/Sửa học phần & Phân công GV"]
    A10["UC_A_10: Đóng/Ẩn học phần"]

    A_AI["Giám sát & Cấu hình AI"]
    A11["UC_A_11: Kiểm tra trạng thái AI Service"]
    A12["UC_A_12: Cấu hình LLM & Prompt mặc định"]
    A17["UC_A_17: Quản lý đa khóa API AI & Hạn mức"]
    A19["UC_A_19: Quản lý kho phiên bản Prompt"]
    A20["UC_A_20: Giám sát Token, Chi phí & Hiệu năng AI"]

    A_RPT["Báo cáo & Hỗ trợ vận hành"]
    A13["UC_A_13: Xem thống kê tổng quan"]
    A14["UC_A_14: Xem biểu đồ theo mốc thời gian"]
    A15["UC_A_15: Xuất báo cáo & Dữ liệu NCKH khử định danh"]
    A16["UC_A_16: Phát thông báo & Xử lý phản ánh lỗi"]
    A18["UC_A_18: Xem nhật ký kiểm toán hệ thống"]
  end

  Admin --- A01
  Admin --- A_ACC
  Admin --- A_CRS
  Admin --- A_AI
  Admin --- A_RPT

  A02 --> A_ACC
  A03 --> A_ACC
  A04 --> A_ACC
  A05 --> A_ACC
  A06 --> A_ACC
  A07 --> A_ACC

  A08 --> A_CRS
  A09 --> A_CRS
  A10 --> A_CRS

  A11 --> A_AI
  A12 --> A_AI
  A17 --> A_AI
  A19 --> A_AI
  A20 --> A_AI
  A11 --- AI
  A12 --- AI
  A17 --- AI
  A19 --- AI
  A20 --- AI

  A13 --> A_RPT
  A14 -.->|"extend"| A13
  A15 -.->|"extend"| A_RPT
  A16 --> A_RPT
  A18 --> A_RPT
```

*[Hình 2.2: Biểu đồ Use Case phân rã tác nhân Quản trị viên]*

#### 2.5.2 Phân rã cho tác nhân Sinh viên

```mermaid
flowchart LR
  Student(["Sinh viên"])
  AI(["Dịch vụ AI (STT & LLM)"])

  subgraph StudentSystem["Phân rã Use Case cho tác nhân Sinh viên (Student)"]
    S01["UC_S_01: Đăng ký tài khoản mới"]
    S02["UC_S_02: Đăng nhập tài khoản"]
    S03["UC_S_03: Cập nhật hồ sơ & Đồng thuận NCKH"]

    S04["UC_S_04: Xem danh sách học phần đã ghi danh"]
    S05["UC_S_05: Lọc / Rút ngẫu nhiên câu hỏi"]

    S06["UC_S_06: Khởi tạo phiên luyện tập"]
    S07["UC_S_07: Ghi âm / Chọn tệp âm thanh trả lời"]
    S08["UC_S_08: Nghe lại, Ghi lại hoặc Hủy phiên"]
    S09["UC_S_09: Tải lên tệp âm thanh"]
    S18["UC_S_18: Xem gợi ý ôn tập đa cấp (Hint Box)"]
    S20["UC_S_20: Thi thử theo bộ đề nhiều câu (Mock Exam)"]

    S10["UC_S_10: Chuyển giọng nói sang văn bản (STT)"]
    S17["UC_S_17: Hiệu đính chính tả & Thuật ngữ CNTT (AI)"]
    S11["UC_S_11: Xem, chỉnh sửa & xác nhận Transcript"]

    S12["UC_S_12: Chấm điểm tự động theo Rubric (LLM)"]
    S13["UC_S_13: Xem điểm chi tiết, lỗi sai & gợi ý"]
    S19["UC_S_19: Nghe phản hồi TTS & Xem trích dẫn RAG"]
    S21["UC_S_21: Trả lời câu hỏi phụ Socratic"]

    S14["UC_S_14: Xem danh sách lịch sử luyện tập"]
    S15["UC_S_15: Xem lại chi tiết phiên cũ"]
    S16["UC_S_16: So sánh tiến bộ & Luyện lại"]
    S22["UC_S_22: Lộ trình ôn tập & Spaced Repetition"]
    S23["UC_S_23: Đánh dấu câu hỏi & Ghi chú cá nhân"]
  end

  Student --- S01
  Student --- S02
  Student --- S03
  Student --- S04
  Student --- S06
  Student --- S20
  Student --- S11
  Student --- S14
  Student --- S22
  Student --- S23

  S05 -.->|"extend"| S04
  S06 -.->|"include"| S07
  S08 -.->|"extend"| S07
  S18 -.->|"extend"| S07
  S07 -.->|"include"| S09
  S09 -.->|"include"| S10
  S17 -.->|"extend"| S11
  S11 -.->|"include"| S12
  S12 -.->|"include"| S13
  S19 -.->|"extend"| S13
  S21 -.->|"extend"| S13
  S15 -.->|"extend"| S14
  S16 -.->|"extend"| S15

  S10 --- AI
  S17 --- AI
  S18 --- AI
  S12 --- AI
  S21 --- AI
```

*[Hình 2.3: Biểu đồ Use Case phân rã tác nhân Sinh viên]*

#### 2.5.3 Phân rã cho tác nhân Giảng viên

```mermaid
flowchart LR
  Instructor(["Giảng viên"])
  AI(["Dịch vụ AI"])

  subgraph InstructorSystem["Phân rã Use Case cho tác nhân Giảng viên (Instructor)"]
    I01["UC_I_01: Đăng nhập tài khoản"]

    I_CRS["Quản lý học phần"]
    I02["UC_I_02: Tạo học phần"]
    I03["UC_I_03: Chỉnh sửa học phần"]
    I04["UC_I_04: Đóng/Ẩn học phần"]
    I05["UC_I_05: Quản lý sinh viên ghi danh"]
    I23["UC_I_23: Giao bài tập ôn luyện có thời hạn"]

    I_QST["Quản lý câu hỏi & Học liệu"]
    I06["UC_I_06: Tạo câu hỏi & Đáp án mẫu"]
    I07["UC_I_07: Sửa câu hỏi theo phiên bản"]
    I08["UC_I_08: Bật/tắt & Tìm kiếm câu hỏi"]
    I09["UC_I_09: Quản lý giáo trình tham khảo (RAG)"]
    I10["UC_I_10: Nhập hàng loạt câu hỏi & Duyệt nháp"]
    I19["UC_I_19: Đồng bộ Google Drive & OCR giáo trình"]
    I21["UC_I_21: Sinh câu hỏi & Rubric nháp từ RAG"]
    I22["UC_I_22: Quản lý từ điển thuật ngữ học phần"]

    I_RUB["Quản lý Chỉ dẫn chấm điểm (Rubric)"]
    I11["UC_I_11: Thiết lập Rubric theo tiêu chí"]
    I12["UC_I_12: Cập nhật Rubric theo phiên bản"]
    I13["UC_I_13: Xem trước cấu trúc gửi AI"]

    I_REV["Theo dõi, Phân tích & Đối soát NCKH"]
    I14["UC_I_14: Xem danh sách phiên luyện tập"]
    I15["UC_I_15: Xem chi tiết bài làm sinh viên"]
    I16["UC_I_16: Chấm đối chiếu độc lập (Blind Review)"]
    I17["UC_I_17: Xem thống kê đối soát MAE"]
    I18["UC_I_18: Chạy đánh giá lại theo Prompt/Model mới"]
    I20["UC_I_20: Phân tích lỗ hổng kiến thức lớp học"]
    I24["UC_I_24: Xuất bộ đề & Báo cáo lớp học"]
  end

  Instructor --- I01
  Instructor --- I_CRS
  Instructor --- I_QST
  Instructor --- I_RUB
  Instructor --- I_REV

  I02 --> I_CRS
  I03 --> I_CRS
  I04 --> I_CRS
  I05 --> I_CRS
  I23 --> I_CRS

  I06 --> I_QST
  I07 --> I_QST
  I08 --> I_QST
  I09 --> I_QST
  I10 --> I_QST
  I19 -.->|"extend"| I09
  I21 --> I_QST
  I22 --> I_QST

  I11 --> I_RUB
  I12 --> I_RUB
  I13 -.->|"extend"| I_RUB

  I14 --> I_REV
  I15 -.->|"extend"| I14
  I16 -.->|"extend"| I15
  I17 --> I_REV
  I18 -.->|"extend"| I17
  I20 --> I_REV
  I24 --> I_REV

  I09 --- AI
  I10 --- AI
  I18 --- AI
  I19 --- AI
  I21 --- AI
```

*[Hình 2.4: Biểu đồ Use Case phân rã tác nhân Giảng viên]*

### 2.6 Sơ đồ lớp

```mermaid
classDiagram
  direction TB

  class VaiTro {
    <<enumeration>>
    ADMIN
    INSTRUCTOR
    STUDENT
  }

  class TrangThaiTaiKhoan {
    <<enumeration>>
    HOAT_DONG
    BI_KHOA
  }

  class TrangThaiPhien {
    <<enumeration>>
    DRAFT
    RECORDING
    UPLOADED
    TRANSCRIBING
    TRANSCRIPT_REVIEW
    GRADING
    COMPLETED
    TRANSCRIPTION_FAILED
    GRADING_FAILED
    CANCELLED
  }

  class DoKhoCauHoi {
    <<enumeration>>
    DE
    TRUNG_BINH
    KHO
  }

  class NguoiDung {
    <<abstract>>
    -UUID id
    -String email
    -String hoTen
    -String maHoaMatKhau
    -String duongDanAnhDaiDien
    -Set~VaiTro~ danhSachVaiTro
    -TrangThaiTaiKhoan trangThai
    -Instant ngayTao
    -Instant ngayCapNhat
    +xacThucMatKhau(matKhauGoc: String) boolean
    +doiMatKhau(matKhauMoi: String) void
    +capNhatHoSo(hoTen: String, anhDaiDien: String) void
  }

  class QuanTriVien {
    -String capDoQuanTri
    +khoaTaiKhoan(userId: UUID) void
    +moKhoaTaiKhoan(userId: UUID) void
    +phanQuyenNguoiDung(userId: UUID, vaiTro: Set~VaiTro~) void
    +cauHinhMoHinhAI(modelName: String, promptVersion: String) void
  }

  class GiangVien {
    -String khoaBoMon
    -String hocVi
    +danhSachHocPhanPhuTrach() List~HocPhan~
    +chamDoiChieuPhien(phien: PhienLuyenTap) DanhGiaDoiChieu
  }

  class SinhVien {
    -String maSinhVien
    -String lopHanhChinh
    -String khoa
    +danhSachHocPhanGhiDanh() List~GhiDanhHocPhan~
    +danhSachLichSuLuyenTap() List~PhienLuyenTap~
  }

  class DongThuanNghienCuu {
    -UUID id
    -String mucDich
    -String phienBanDieuKhoan
    -boolean daDongY
    -boolean choPhepAudio
    -Instant thoiDiemCapQuyen
    -Instant thoiDiemThuHoi
    +thuHoiDongThuan() void
  }

  class HocPhan {
    -UUID id
    -String maHocPhan
    -String tenHocPhan
    -String moTa
    -String hocKy
    -String khoaBoMon
    -boolean dangHoatDong
    -Instant ngayTao
    +themSinhVien(sinhVien: SinhVien) GhiDanhHocPhan
    +dongHocPhan() void
    +danhSachCauHoiDangMo() List~CauHoi~
  }

  class GhiDanhHocPhan {
    -UUID id
    -Instant thoiDiemGhiDanh
    -String trangThaiGhiDanh
    +dangHoatDong() boolean
  }

  class CauHoi {
    -UUID id
    -String chuDe
    -boolean dangHoatDong
    -Instant ngayTao
    +layPhienBanMoiNhat() PhienBanCauHoi
    +taoPhienBanMoi(tieuDe: String, noiDung: String) PhienBanCauHoi
  }

  class PhienBanCauHoi {
    -UUID id
    -int soPhienBan
    -String tieuDe
    -String noiDungCauHoi
    -String dapAnThamChieu
    -DoKhoCauHoi doKho
    -int thoiLuongGioiHanGiay
    -List~String~ theTuKhoa
    -Instant ngayTao
    +layRubricMoiNhat() PhienBanRubric
  }

  class PhienBanRubric {
    -UUID id
    -int soPhienBan
    -BigDecimal tongDiemToiDa
    -String chiDanChamDiem
    -Instant ngayTao
    +kiemTraHopLeTongDiem() boolean
    +themTieuChi(tieuChi: TieuChiRubric) void
  }

  class TieuChiRubric {
    -UUID id
    -int thuTu
    -String tenTieuChi
    -String moTaYeuCau
    -BigDecimal diemToiDa
  }

  class PhienLuyenTap {
    -UUID id
    -TrangThaiPhien trangThai
    -String transcriptDaXacNhan
    -Instant thoiDiemXacNhanTranscript
    -Instant ngayTao
    -Instant thoiDiemHoanTat
    +chuyenTrangThai(trangThaiMoi: TrangThaiPhien) void
    +xacNhanTranscript(noiDung: String) void
    +huyPhien() void
  }

  class TepAmThanh {
    -UUID id
    -String objectKey
    -String mimeType
    -long kichThuocByte
    -int thoiLuongGiay
    -String maBamSha256
    -Instant thoiDiemTaiLen
    -Instant thoiDiemHetHan
    -Instant thoiDiemDaXoa
    +kiemTraDinhDangHopLe() boolean
    +daHetHanLuuTru() boolean
  }

  class LuotChuyenDoiSTT {
    -UUID id
    -String trangThai
    -String nhaCungCap
    -String phienBanMoHinh
    -String ngonNgu
    -String rawTranscript
    -long thoiGianXuLyMs
    -String maLoi
    -Instant thoiDiemBatDau
    -Instant thoiDiemHoanTat
    +tinhTyLeLoiTu(banHieuChinh: String) double
  }

  class LuotDanhGiaAI {
    -UUID id
    -String trangThai
    -String nhaCungCap
    -String phienBanMoHinh
    -String phienBanPrompt
    -BigDecimal tongDiem
    -BigDecimal diemToiDa
    -List~String~ diemManh
    -List~String~ goiYCaiThien
    -List~String~ ghiChuKhongChacChan
    -boolean canGiangVienRaSoat
    -long thoiGianXuLyMs
    -Instant thoiDiemHoanTat
    +kiemChungDauRaJson() boolean
  }

  class DiemTieuChiAI {
    -UUID id
    -BigDecimal diemDatDuoc
    -BigDecimal diemToiDa
    -String danChungTrichDan
    -String nhanXetChiTiet
    -List~String~ yThieuHoacSai
  }

  class DanhGiaDoiChieu {
    -UUID id
    -BigDecimal tongDiemGiangVien
    -String nhanXetChuyenMon
    -boolean cheDoAnDiemAI
    -Instant thoiDiemCham
    +tinhDoLechTuyetDoi(luotAI: LuotDanhGiaAI) BigDecimal
  }

  class DiemTieuChiGiangVien {
    -UUID id
    -BigDecimal diemGiangVien
    -String ghiChuTieuChi
  }

  class TaiLieuGiaoTrinh {
    -UUID id
    -String tenTep
    -String nguonTaiLen
    -boolean daChayOCR
    -int soLuongChunk
    -Instant ngayLapChiMuc
  }

  class TuDienThuatNgu {
    -UUID id
    -String thuatNguChuan
    -List~String~ cachDocBienThe
    -String moTaNgan
  }

  class CauHoiPhuSocratic {
    -UUID id
    -String noiDungCauHoiPhu
    -String lyDoSinhCauHoi
    -String transcriptTraLoiPhu
    -String nhanXetBoSung
  }

  class NhatKyKiemToan {
    -UUID id
    -UUID nguoiThucHienId
    -String hanhDong
    -String chiTietThayDoi
    -Instant thoiDiem
  }

  NguoiDung <|-- QuanTriVien
  NguoiDung <|-- GiangVien
  NguoiDung <|-- SinhVien

  SinhVien "1" *-- "0..*" DongThuanNghienCuu
  SinhVien "1" *-- "0..*" PhienLuyenTap

  GiangVien "1..*" o-- "0..*" HocPhan
  HocPhan "1" o-- "0..*" GhiDanhHocPhan
  HocPhan "1" o-- "0..*" TaiLieuGiaoTrinh
  HocPhan "1" o-- "0..*" TuDienThuatNgu
  GhiDanhHocPhan "0..*" --> "1" SinhVien

  HocPhan "1" o-- "0..*" CauHoi
  CauHoi "1" *-- "1..*" PhienBanCauHoi
  PhienBanCauHoi "1" *-- "0..*" PhienBanRubric
  PhienBanRubric "1" *-- "1..*" TieuChiRubric

  PhienLuyenTap "0..*" --> "1" PhienBanCauHoi
  PhienLuyenTap "0..*" --> "1" PhienBanRubric
  PhienLuyenTap "1" *-- "0..*" TepAmThanh
  PhienLuyenTap "1" *-- "0..*" LuotChuyenDoiSTT
  PhienLuyenTap "1" *-- "0..*" LuotDanhGiaAI
  PhienLuyenTap "1" *-- "0..*" DanhGiaDoiChieu
  PhienLuyenTap "1" *-- "0..*" CauHoiPhuSocratic
  QuanTriVien "1" --> "0..*" NhatKyKiemToan

  LuotChuyenDoiSTT "0..*" --> "1" TepAmThanh
  LuotDanhGiaAI "1" *-- "1..*" DiemTieuChiAI
  DiemTieuChiAI "0..*" --> "1" TieuChiRubric

  DanhGiaDoiChieu "0..*" --> "1" GiangVien
  DanhGiaDoiChieu "1" *-- "1..*" DiemTieuChiGiangVien
  DiemTieuChiGiangVien "0..*" --> "1" TieuChiRubric

  NguoiDung ..> VaiTro
  NguoiDung ..> TrangThaiTaiKhoan
  PhienBanCauHoi ..> DoKhoCauHoi
  PhienLuyenTap ..> TrangThaiPhien
```

*[Hình 2.5: Sơ đồ lớp (Class Diagram)]*

#### 2.6.1 Mô tả chi tiết các Lớp

- **Lớp trừu tượng `NguoiDung` (Người dùng – ánh xạ bảng `users`, `user_roles`)**
  - *Thuộc tính:* `id: UUID`, `email: String`, `hoTen: String`, `maHoaMatKhau: String`, `duongDanAnhDaiDien: String`, `danhSachVaiTro: Set<VaiTro>`, `trangThai: TrangThaiTaiKhoan`, `ngayTao: Instant`, `ngayCapNhat: Instant`.
  - *Phương thức:* `xacThucMatKhau(matKhauGoc: String): boolean`, `doiMatKhau(matKhauMoi: String): void`, `capNhatHoSo(hoTen: String, anhDaiDien: String): void`.

- **Lớp `QuanTriVien` (Quản trị viên – Kế thừa từ `NguoiDung`)**
  - *Thuộc tính:* `capDoQuanTri: String`.
  - *Phương thức:* `khoaTaiKhoan(userId: UUID): void`, `moKhoaTaiKhoan(userId: UUID): void`, `phanQuyenNguoiDung(userId: UUID, vaiTro: Set<VaiTro>): void`, `cauHinhMoHinhAI(modelName: String, promptVersion: String): void`.

- **Lớp `GiangVien` (Giảng viên – Kế thừa từ `NguoiDung`)**
  - *Thuộc tính:* `khoaBoMon: String`, `hocVi: String`.
  - *Phương thức:* `danhSachHocPhanPhuTrach(): List<HocPhan>`, `chamDoiChieuPhien(phien: PhienLuyenTap): DanhGiaDoiChieu`.

- **Lớp `SinhVien` (Sinh viên – Kế thừa từ `NguoiDung`)**
  - *Thuộc tính:* `maSinhVien: String`, `lopHanhChinh: String`, `khoa: String`.
  - *Phương thức:* `danhSachHocPhanGhiDanh(): List<GhiDanhHocPhan>`, `danhSachLichSuLuyenTap(): List<PhienLuyenTap>`.

- **Lớp `DongThuanNghienCuu` (Đồng thuận nghiên cứu – bảng `research_consents`)**
  - *Thuộc tính:* `id: UUID`, `mucDich: String`, `phienBanDieuKhoan: String`, `daDongY: boolean`, `choPhepAudio: boolean`, `thoiDiemCapQuyen: Instant`, `thoiDiemThuHoi: Instant`.
  - *Phương thức:* `thuHoiDongThuan(): void`.

- **Lớp `HocPhan` (Học phần – bảng `courses`)**
  - *Thuộc tính:* `id: UUID`, `maHocPhan: String`, `tenHocPhan: String`, `moTa: String`, `hocKy: String`, `khoaBoMon: String`, `dangHoatDong: boolean`, `ngayTao: Instant`.
  - *Phương thức:* `themSinhVien(sinhVien: SinhVien): GhiDanhHocPhan`, `dongHocPhan(): void`, `danhSachCauHoiDangMo(): List<CauHoi>`.

- **Lớp `GhiDanhHocPhan` (Ghi danh học phần – bảng `course_enrollments`)**
  - *Thuộc tính:* `id: UUID`, `thoiDiemGhiDanh: Instant`, `trangThaiGhiDanh: String`.
  - *Phương thức:* `dangHoatDong(): boolean`.

- **Lớp `CauHoi` (Câu hỏi gốc – bảng `questions`)**
  - *Thuộc tính:* `id: UUID`, `chuDe: String`, `dangHoatDong: boolean`, `ngayTao: Instant`.
  - *Phương thức:* `layPhienBanMoiNhat(): PhienBanCauHoi`, `taoPhienBanMoi(tieuDe: String, noiDung: String): PhienBanCauHoi`.

- **Lớp `PhienBanCauHoi` (Phiên bản câu hỏi – bảng `question_versions`)**
  - *Thuộc tính:* `id: UUID`, `soPhienBan: int`, `tieuDe: String`, `noiDungCauHoi: String`, `dapAnThamChieu: String`, `doKho: DoKhoCauHoi`, `thoiLuongGioiHanGiay: int` (mặc định 360 giây), `theTuKhoa: List<String>`, `ngayTao: Instant`.
  - *Phương thức:* `layRubricMoiNhat(): PhienBanRubric`.

- **Lớp `PhienBanRubric` (Phiên bản Chỉ dẫn chấm điểm – bảng `rubric_versions`)**
  - *Thuộc tính:* `id: UUID`, `soPhienBan: int`, `tongDiemToiDa: BigDecimal`, `chiDanChamDiem: String`, `ngayTao: Instant`.
  - *Phương thức:* `kiemTraHopLeTongDiem(): boolean`, `themTieuChi(tieuChi: TieuChiRubric): void`.

- **Lớp `TieuChiRubric` (Tiêu chí Rubric – bảng `rubric_criteria`)**
  - *Thuộc tính:* `id: UUID`, `thuTu: int`, `tenTieuChi: String`, `moTaYeuCau: String`, `diemToiDa: BigDecimal`.

- **Lớp `PhienLuyenTap` (Phiên luyện tập – bảng `practice_sessions` / `practice_records`)**
  - *Thuộc tính:* `id: UUID`, `trangThai: TrangThaiPhien`, `transcriptDaXacNhan: String`, `thoiDiemXacNhanTranscript: Instant`, `ngayTao: Instant`, `thoiDiemHoanTat: Instant`.
  - *Phương thức:* `chuyenTrangThai(trangThaiMoi: TrangThaiPhien): void`, `xacNhanTranscript(noiDung: String): void`, `huyPhien(): void`.

- **Lớp `TepAmThanh` (Tệp ghi âm – bảng `audio_assets`)**
  - *Thuộc tính:* `id: UUID`, `objectKey: String`, `mimeType: String`, `kichThuocByte: long`, `thoiLuongGiay: int`, `maBamSha256: String`, `thoiDiemTaiLen: Instant`, `thoiDiemHetHan: Instant`, `thoiDiemDaXoa: Instant`.
  - *Phương thức:* `kiemTraDinhDangHopLe(): boolean`, `daHetHanLuuTru(): boolean`.

- **Lớp `LuotChuyenDoiSTT` (Lượt chuyển đổi giọng nói – bảng `transcription_runs`)**
  - *Thuộc tính:* `id: UUID`, `trangThai: String`, `nhaCungCap: String`, `phienBanMoHinh: String`, `ngonNgu: String`, `rawTranscript: String`, `correctedTranscript: String`, `thoiGianXuLyMs: long`, `maLoi: String`, `thoiDiemBatDau: Instant`, `thoiDiemHoanTat: Instant`.
  - *Phương thức:* `tinhTyLeLoiTu(banHieuChinh: String): double`.

- **Lớp `LuotDanhGiaAI` (Lượt chấm điểm AI – bảng `evaluation_runs`)**
  - *Thuộc tính:* `id: UUID`, `trangThai: String`, `nhaCungCap: String`, `phienBanMoHinh: String`, `phienBanPrompt: String`, `tongDiem: BigDecimal`, `diemToiDa: BigDecimal`, `diemManh: List<String>`, `goiYCaiThien: List<String>`, `ghiChuKhongChacChan: List<String>`, `trichDanGiaoTrinhRAG: List<String>`, `canGiangVienRaSoat: boolean`, `thoiGianXuLyMs: long`, `thoiDiemHoanTat: Instant`.
  - *Phương thức:* `kiemChungDauRaJson(): boolean`.

- **Lớp `DiemTieuChiAI` (Điểm từng tiêu chí do AI chấm – bảng `evaluation_criterion_scores`)**
  - *Thuộc tính:* `id: UUID`, `diemDatDuoc: BigDecimal`, `diemToiDa: BigDecimal`, `danChungTrichDan: String`, `nhanXetChiTiet: String`, `yThieuHoacSai: List<String>`.

- **Lớp `DanhGiaDoiChieu` (Chấm đối chiếu của giảng viên – bảng `human_reviews`)**
  - *Thuộc tính:* `id: UUID`, `tongDiemGiangVien: BigDecimal`, `nhanXetChuyenMon: String`, `cheDoAnDiemAI: boolean`, `thoiDiemCham: Instant`.
  - *Phương thức:* `tinhDoLechTuyetDoi(luotAI: LuotDanhGiaAI): BigDecimal`.

- **Lớp `DiemTieuChiGiangVien` (Điểm tiêu chí giảng viên chấm – bảng `human_review_criterion_scores`)**
  - *Thuộc tính:* `id: UUID`, `diemGiangVien: BigDecimal`, `ghiChuTieuChi: String`.

- **Lớp `TaiLieuGiaoTrinh` (Kho tài liệu giáo trình Hybrid RAG – thư mục & chỉ mục theo học phần)**
  - *Thuộc tính:* `id: UUID`, `tenTep: String`, `nguonTaiLen: String` (`upload`/`google_drive`), `daChayOCR: boolean`, `soLuongChunk: int`, `ngayLapChiMuc: Instant`.

- **Lớp `TuDienThuatNgu` (Từ điển thuật ngữ chuyên ngành học phần – hỗ trợ giảm WER)**
  - *Thuộc tính:* `id: UUID`, `thuatNguChuan: String`, `cachDocBienThe: List<String>`, `moTaNgan: String`.

- **Lớp `CauHoiPhuSocratic` (Câu hỏi phụ đào sâu theo phương pháp Socratic)**
  - *Thuộc tính:* `id: UUID`, `noiDungCauHoiPhu: String`, `lyDoSinhCauHoi: String`, `transcriptTraLoiPhu: String`, `nhanXetBoSung: String`.

- **Lớp `NhatKyKiemToan` (Nhật ký kiểm toán quản trị & cấu hình AI – bảng `audit_logs`)**
  - *Thuộc tính:* `id: UUID`, `nguoiThucHienId: UUID`, `hanhDong: String`, `chiTietThayDoi: String`, `thoiDiem: Instant`.

#### 2.6.2 Giải thích các mối quan hệ

1. **Quan hệ Kế thừa (Inheritance / Generalization):**
   - `QuanTriVien`, `GiangVien`, `SinhVien` kế thừa từ lớp trừu tượng `NguoiDung`.
   - *Ý nghĩa:* Chuẩn hóa thuộc tính định danh, cơ chế băm mật khẩu, quản lý trạng thái tài khoản và hỗ trợ đa vai trò (`Set<VaiTro>`) trên cùng một thực thể người dùng.
2. **Quan hệ Hợp thành (Composition – hình thoi đặc):**
   - `CauHoi 1 *-- 1..* PhienBanCauHoi` và `PhienBanCauHoi 1 *-- 0..* PhienBanRubric`: Phiên bản câu hỏi và Rubric chỉ có ý nghĩa khi gắn chặt với câu hỏi gốc.
   - `PhienBanRubric 1 *-- 1..* TieuChiRubric`: Các tiêu chí chấm điểm cấu thành nên một phiên bản Rubric hoàn chỉnh.
   - `SinhVien 1 *-- 0..* PhienLuyenTap` và `SinhVien 1 *-- 0..* DongThuanNghienCuu`: Phiên luyện tập và bản ghi đồng thuận thuộc quyền sở hữu trực tiếp của sinh viên.
   - `PhienLuyenTap 1 *-- 0..* TepAmThanh / LuotChuyenDoiSTT / LuotDanhGiaAI / DanhGiaDoiChieu`: Mọi bản ghi âm, lượt chạy STT, lượt chấm AI và bản chấm đối chiếu đều gắn liền vòng đời với một phiên luyện tập cụ thể.
   - `LuotDanhGiaAI 1 *-- 1..* DiemTieuChiAI` và `DanhGiaDoiChieu 1 *-- 1..* DiemTieuChiGiangVien`: Chi tiết điểm từng tiêu chí thuộc trọn vẹn về từng lượt chấm tương ứng.
3. **Quan hệ Tập hợp (Aggregation – hình thoi rỗng):**
   - `GiangVien 1..* o-- 0..* HocPhan`: Một học phần có thể do một hoặc nhiều giảng viên cùng phụ trách; khi thay đổi giảng viên, học phần và dữ liệu vẫn tồn tại độc lập.
   - `HocPhan 1 o-- 0..* GhiDanhHocPhan` và `HocPhan 1 o-- 0..* CauHoi`: Học phần tập hợp danh sách ghi danh và ngân hàng câu hỏi để dễ dàng chuyển giao hoặc khóa mềm.
4. **Quan hệ Liên kết (Association – đường thẳng liền nét):**
   - `PhienLuyenTap 0..* --> 1 PhienBanCauHoi` và `PhienLuyenTap 0..* --> 1 PhienBanRubric`: Chụp cố định đúng phiên bản câu hỏi và Rubric tại thời điểm sinh viên bắt đầu luyện tập, đảm bảo tính tái lập khoa học.
   - `LuotChuyenDoiSTT 0..* --> 1 TepAmThanh`: Liên kết mỗi lượt STT với đúng tệp âm thanh đầu vào.
   - `DiemTieuChiAI 0..* --> 1 TieuChiRubric` và `DiemTieuChiGiangVien 0..* --> 1 TieuChiRubric`: Ánh xạ song song điểm của AI và điểm của giảng viên trên cùng một tiêu chí Rubric để tính chính xác chỉ số MAE theo từng tiêu chí.
5. **Quan hệ Phụ thuộc (Dependency – đường mũi tên nét đứt):**
   - Các lớp nghiệp vụ phụ thuộc vào các kiểu liệt kê (`VaiTro`, `TrangThaiTaiKhoan`, `DoKhoCauHoi`, `TrangThaiPhien`) để ràng buộc tập giá trị hợp lệ tại tầng ứng dụng và cơ sở dữ liệu.

### 2.7 Wireframe / Mockup Giao diện

#### 2.7.1 Màn hình Đăng nhập / Đăng ký

```text
+-------------------------------------------------------------------+
|                   AI ORAL EXAM PRACTICE (QNU)                     |
|          Phần mềm hỗ trợ ôn luyện thi vấn đáp bằng AI             |
|                                                                   |
|   +-----------------------------------------------------------+   |
|   |                        ĐĂNG NHẬP                          |   |
|   |                                                           |   |
|   |  Email trường / Tài khoản                                 |   |
|   |  [ vuong4651050329@st.qnu.edu.vn                       ]  |   |
|   |                                                           |   |
|   |  Mật khẩu                                                 |   |
|   |  [ ••••••••••••                                    (o) ]  |   |
|   |                                                           |   |
|   |  [                    Đăng nhập                        ]  |   |
|   |                                                           |   |
|   |  -------------------- hoặc ---------------------------    |   |
|   |  [        G  Đăng nhập với Google (@qnu.edu.vn)        ]  |   |
|   |                                                           |   |
|   |  Chưa có tài khoản? [ Đăng ký tài khoản mới ]             |   |
|   +-----------------------------------------------------------+   |
|         Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn        |
+-------------------------------------------------------------------+
```

*[Hình 2.6: Wireframe – Màn hình Đăng nhập / Đăng ký]*

**Mô tả:** Cung cấp biểu mẫu xác thực bằng Email/Mật khẩu (hỗ trợ ẩn/hiện mật khẩu, thông báo lỗi rõ theo từng trường) và nút đăng nhập nhanh Google OAuth2 ưu tiên tên miền `@st.qnu.edu.vn` / `@qnu.edu.vn` (đáp ứng `FR-S-01`, `FR-S-02`, `FR-I-01`, `FR-A-01`).

#### 2.7.2 Bảng điều khiển Sinh viên & Chọn Học phần / Câu hỏi

```text
+-----------------------------------------------------------------------------+
| [LOGO] AI Oral Exam | Học phần | Lịch sử | Hồ sơ & Đồng thuận  | [SV] (v)  |
+-------------------+---------------------------------------------------------+
| Học phần của tôi  |  Xin chào, Trần Minh Vương (CNTT 46C)                   |
| > Cơ sở dữ liệu   |  -----------------------------------------------------  |
|   Mạng máy tính   |  [Tổng phiên: 12] [Điểm TB AI: 7.8/10] [Gần nhất: 8.5]  |
|   Công nghệ PM    |                                                         |
|                   |  Ngân hàng câu hỏi: Cơ sở dữ liệu (IT-DB101)            |
| Lọc theo chủ đề:  |  [Tìm kiếm câu hỏi... ] [Độ khó: Tất cả v] [Rút ngẫu nhiên]
| [x] Chuẩn hóa     |  +---------------------------------------------------+  |
| [x] SQL & Index   |  | Q01 | Chuẩn hóa 1NF, 2NF, 3NF    | TB  | 6 phút   |  |
| [ ] Giao dịch     |  |     | Rubric v2 (5 tiêu chí/10đ) | [Luyện ngay >] |  |
|                   |  +---------------------------------------------------+  |
|                   |  | Q02 | Tính chất ACID giao dịch   | Khó | 7 phút   |  |
|                   |  |     | Rubric v1 (4 tiêu chí/10đ) | [Luyện ngay >] |  |
|                   |  +---------------------------------------------------+  |
+-------------------+---------------------------------------------------------+
```

*[Hình 2.7: Wireframe – Bảng điều khiển Sinh viên & Chọn Học phần / Câu hỏi]*

**Mô tả:** Hiển thị học phần sinh viên đã ghi danh, thẻ thống kê tiến độ cá nhân, bộ lọc theo chủ đề/độ khó, nút "Rút ngẫu nhiên" mô phỏng bốc thăm đề thi vấn đáp và nút "Luyện ngay" để khởi tạo phiên (`FR-S-04`, `FR-S-05`, `FR-S-06`).

#### 2.7.3 Màn hình Phòng Luyện tập Vấn đáp & Ghi âm Giọng nói

```text
+-----------------------------------------------------------------------------+
| <- Quay lại   | PHÒNG LUYỆN TẬP VẤN ĐÁP: Cơ sở dữ liệu (IT-DB101)  | [Hủy]  |
+-----------------------------------------------------------------------------+
| Tiến trình: [1. Ghi âm *] -> [2. Nhận dạng STT] -> [3. Duyệt] -> [4. Kết quả]
+-----------------------------------------------------------------------------+
| CÂU HỎI (Phiên bản v2 | Độ khó: Trung bình | Gợi ý: 05:00 – 07:00):         |
| "Hãy trình bày khái niệm Chuẩn hóa cơ sở dữ liệu (Normalization), nêu mục   |
|  đích chuẩn hóa và phân biệt 1NF, 2NF, 3NF kèm ví dụ minh họa."             |
+-----------------------------------------------------------------------------+
|                   TRẠNG THÁI MICROPHONE: Sẵn sàng (16kHz)                   |
|                                                                             |
|                            (  ( (  MIC  ) )  )                              |
|                             Thời lượng: 04:18                               |
|                     [=========●---------------] 07:00                       |
|                                                                             |
|       [ || Tạm dừng ]       [ ■ Dừng ghi âm ]       [ ↻ Ghi lại ]          |
|                                                                             |
|  Nghe lại bản ghi:  |> [========●------] 04:18  (audio/webm · 3.8 MB)       |
|                                                                             |
|  Lưu ý: Trả lời rõ ràng bằng tiếng Việt trong không gian ít tạp âm.         |
|                                               [ Gửi bài & Chuyển văn bản > ]|
+-----------------------------------------------------------------------------+
```

*[Hình 2.8: Wireframe – Màn hình Phòng Luyện tập Vấn đáp & Ghi âm]*

**Mô tả:** Thanh tiến trình 4 bước rõ ràng, hiển thị nội dung câu hỏi, trạng thái Microphone, đồng hồ đếm thời lượng (cảnh báo nhẹ khi gần giới hạn 5–7 phút), các nút Tạm dừng/Dừng/Nghe lại/Ghi lại và nút Gửi tệp âm thanh (`FR-S-07`, `FR-S-08`, `FR-S-09`).

#### 2.7.4 Màn hình Duyệt & Chỉnh sửa Transcript (STT Review)

```text
+-----------------------------------------------------------------------------+
| <- Quay lại   | DUYỆT & XÁC NHẬN VĂN BẢN (TRANSCRIPT)              | [Hủy]  |
+-----------------------------------------------------------------------------+
| Tiến trình: [1. Ghi âm v] -> [2. STT v (12.4s)] -> [3. Duyệt *] -> [4. Chấm]|
+-----------------------------------------------------------------------------+
| Trình phát lại audio: |> [============●----] 04:18      [↻ Chạy lại STT]    |
| Thông tin STT: Provider: Whisper-large-v3 | Ngôn ngữ: vi (Tiếng Việt)       |
+-----------------------------------------------------------------------------+
| Nội dung câu trả lời nhận dạng được (bạn có thể sửa lỗi thuật ngữ CNTT):    |
| +-------------------------------------------------------------------------+ |
| | Thưa thầy, chuẩn hóa cơ sở dữ liệu là quá trình tổ chức lại các bảng và | |
| | thuộc tính nhằm giảm dư thừa dữ liệu và tránh các dị thường cập nhật    | |
| | như dị thường thêm, sửa, xóa. Dạng chuẩn 1NF yêu cầu mỗi ô chỉ chứa giá | |
| | trị nguyên tố (atomic)...                                               | |
| +-------------------------------------------------------------------------+ |
| * Bản gốc của máy STT vẫn được lưu riêng để phục vụ nghiên cứu WER.         |
|                                                                             |
| [ Ghi âm lại từ đầu ]                      [ Xác nhận & Gửi AI chấm điểm > ]|
+-----------------------------------------------------------------------------+
```

*[Hình 2.9: Wireframe – Màn hình Duyệt & Chỉnh sửa Transcript (STT Review)]*

**Mô tả:** Cho phép sinh viên nghe đối chiếu bản ghi âm với văn bản nhận dạng từ Whisper, hiệu chỉnh thuật ngữ tiếng Anh chuyên ngành CNTT trước khi nhấn xác nhận gửi chấm điểm (`FR-S-10`, `FR-S-11`, `BR-04`, `BR-05`).

#### 2.7.5 Màn hình Kết quả Chấm điểm Chi tiết & Phản hồi AI

```text
+-----------------------------------------------------------------------------+
| <- Lịch sử luyện tập | KẾT QUẢ ĐÁNH GIÁ AI (Rubric v2 | Prompt v1.2)        |
+-----------------------------------------------------------------------------+
| [!] Lưu ý: Điểm số và phản hồi do AI tạo ra chỉ mang tính hỗ trợ ôn luyện,  |
|     không thay thế điểm đánh giá chính thức của giảng viên.                 |
+----------------------+------------------------------------------------------+
|   TỔNG ĐIỂM AI       |  ĐIỂM MẠNH:                                          |
|                      |  + Nêu đúng mục đích giảm dư thừa & dị thường.       |
|      8.25 / 10       |  + Phân biệt rõ phụ thuộc bộ phận ở 2NF.             |
|                      |  LỖI SAI / Ý THIẾU & GỢI Ý CẢI THIỆN:                |
|  Thời gian chấm: 9s  |  - Thiếu ví dụ cụ thể về phụ thuộc bắc cầu ở 3NF.    |
|  Model: Gemini-2.5   |  -> Nên bổ sung ví dụ tách bảng SinhVien – Khoa.     |
+----------------------+------------------------------------------------------+
| CHI TIẾT CHẤM ĐIỂM THEO TIÊU CHÍ RUBRIC:                                    |
| +-----------------------------------+---------+---------------------------+ |
| | Tiêu chí                          | Điểm    | Dẫn chứng & Nhận xét      | |
| +-----------------------------------+---------+---------------------------+ |
| | 1. Khái niệm & Mục đích chuẩn hóa | 2.0/2.0 | Trích: "giảm dư thừa..."  | |
| | 2. Định nghĩa & Điều kiện 1NF     | 1.75/2.0| Trích: "giá trị nguyên tố"| |
| | 3. Phân biệt 2NF                  | 2.25/2.5| Nêu đúng phụ thuộc bộ phận| |
| | 4. Phân biệt 3NF                  | 1.75/2.5| Thiếu ví dụ bắc cầu       | |
| | 5. Ví dụ minh họa & Mạch lạc      | 0.5/1.0 | Trình bày rõ, thiếu ví dụ | |
| +-----------------------------------+---------+---------------------------+ |
| [ Xem Transcript đã nộp ]   [ So sánh các lần thử ]    [ ↻ Luyện lại câu này]|
+-----------------------------------------------------------------------------+
```

*[Hình 2.10: Wireframe – Màn hình Kết quả Chấm điểm Chi tiết & Phản hồi AI]*

**Mô tả:** Trình bày tổng điểm, nhãn minh bạch vai trò AI, danh sách điểm mạnh, lỗi sai/ý thiếu, gợi ý cải thiện và bảng điểm chi tiết từng tiêu chí kèm trích dẫn bằng chứng nguyên văn từ câu trả lời (`FR-S-12`, `FR-S-13`, `FR-S-16`).

#### 2.7.6 Màn hình Quản lý Ngân hàng Câu hỏi & Chỉ dẫn chấm điểm (Rubric) – Giảng viên

```text
+-----------------------------------------------------------------------------+
| [LOGO] Giảng viên | Học phần | Ngân hàng câu hỏi | Tài liệu RAG | Đối soát  |
+-----------------------------------------------------------------------------+
| SOẠN THẢO CÂU HỎI & CHỈ DẪN CHẤM ĐIỂM (RUBRIC)        [Nhập Word/Excel]     |
| Học phần: Cơ sở dữ liệu (IT-DB101)  | Câu hỏi: Q01 (Đang tạo Phiên bản v3)  |
+-----------------------------------------------------------------------------+
| Tiêu đề: [ Chuẩn hóa cơ sở dữ liệu 1NF, 2NF, 3NF                         ]  |
| Chủ đề:  [ Thiết kế CSDL ]  Độ khó: [ Trung bình v ]  Thời lượng: [360] giây|
| Nội dung câu hỏi:                                                           |
| [ Hãy trình bày khái niệm Chuẩn hóa cơ sở dữ liệu...                      ] |
| Đáp án tham chiếu (Các ý chính bắt buộc):                                   |
| [ 1. Định nghĩa & mục đích... 2. Điều kiện 1NF, 2NF, 3NF...               ] |
+-----------------------------------------------------------------------------+
| CHỈ DẪN CHẤM ĐIỂM (RUBRIC) - Tổng điểm tự động: [ 10.00 / 10.00 ] (Hợp lệ)  |
| Chỉ dẫn chung cho AI: [ Đánh giá theo bản chất, chấp nhận thuật ngữ Anh...] |
| +----+-----------------------------+--------+-----------------------------+ |
| | TT | Tên tiêu chí                | Điểm   | Mô tả yêu cầu đạt điểm      | |
| +----+-----------------------------+--------+-----------------------------+ |
| | 1  | Khái niệm & Mục đích        | [2.00] | Nêu đúng giảm dư thừa... [x]| |
| | 2  | Điều kiện 1NF               | [2.00] | Giá trị nguyên tố...     [x]| |
| | 3  | Phân biệt 2NF               | [2.50] | Không phụ thuộc bộ phận  [x]| |
| | 4  | Phân biệt 3NF               | [2.50] | Không phụ thuộc bắc cầu  [x]| |
| | 5  | Ví dụ & Trình bày           | [1.00] | Có ví dụ cụ thể, mạch lạc[x]| |
| +----+-----------------------------+--------+-----------------------------+ |
| [+ Thêm tiêu chí]       [ Xem trước gói gửi AI ]      [ Lưu phiên bản mới ] |
+-----------------------------------------------------------------------------+
```

*[Hình 2.11: Wireframe – Màn hình Quản lý Ngân hàng Câu hỏi & Chỉ dẫn chấm điểm (Rubric)]*

**Mô tả:** Trình soạn thảo cho giảng viên cập nhật câu hỏi, đáp án tham chiếu và thiết lập bảng tiêu chí Rubric kèm kiểm tra tự động tổng điểm theo thời gian thực và xem trước dữ liệu gửi AI (`FR-I-06`, `FR-I-07`, `FR-I-10`, `FR-I-11`, `FR-I-12`, `FR-I-13`).

#### 2.7.7 Màn hình Chấm đối chiếu & Thống kê độ lệch MAE (Giảng viên)

```text
+-----------------------------------------------------------------------------+
| ĐỐI SOÁT CHẤM ĐIỂM GIẢNG VIÊN – AI (PILOT TEST NCKH)     [Chạy lại Prompt]  |
+-----------------------------------------------------------------------------+
| [Số mẫu đã đối chiếu: 42] [MAE Tổng: 0.68 đ] [Lệch tối đa: 1.75 đ] [WER:9%] |
+------------------------------------+----------------------------------------+
| DANH SÁCH PHIÊN CHỜ CHẤM MẪU       | CHI TIẾT CHẤM MẪU (#SS-014 · Rubric v2)|
| [x] Bật chế độ Ẩn điểm AI (Blind)  | Trình phát Audio: |> [====●----] 05:12 |
|                                    | Transcript đã xác nhận:                |
| > #SS-014 | Q01 | [!] Cần rà soát  | "Chuẩn hóa CSDL giúp giảm dư thừa..."  |
|   #SS-015 | Q02 | Chưa đối chiếu   |                                        |
|   #SS-016 | Q01 | Đã chấm (Lệch .5)| Nhập điểm Giảng viên theo tiêu chí:    |
|   #SS-017 | Q03 | Đã chấm (Lệch .2)|  1. Khái niệm (max 2.0):  [ 2.00 ]     |
|                                    |  2. 1NF (max 2.0):        [ 1.50 ]     |
|                                    |  3. 2NF (max 2.5):        [ 2.00 ]     |
|                                    |  4. 3NF (max 2.5):        [ 2.00 ]     |
|                                    |  5. Ví dụ (max 1.0):      [ 0.50 ]     |
|                                    | Tổng điểm GV: 8.00 | (AI: Đang ẩn)     |
|                                    | Nhận xét: [ Thiếu ví dụ 3NF rõ ràng ]  |
|                                    |             [ Lưu kết quả đối chiếu ]  |
+------------------------------------+----------------------------------------+
```

*[Hình 2.12: Wireframe – Màn hình Chấm đối chiếu & Thống kê độ lệch MAE (Giảng viên)]*

**Mô tả:** Hỗ trợ chế độ chấm mù (Blind Review) để giảng viên chấm độc lập từng tiêu chí trên cùng phiên bản Rubric mà không bị ảnh hưởng bởi điểm AI; sau khi lưu sẽ tự động cập nhật chỉ số MAE tổng và MAE theo tiêu chí (`FR-I-14`, `FR-I-15`, `FR-I-16`, `FR-I-17`, `FR-I-18`).

#### 2.7.8 Màn hình Quản trị Hệ thống & Giám sát AI Service (Admin)

```text
+-----------------------------------------------------------------------------+
| [LOGO] Quản trị viên | Tài khoản | Học phần | Giám sát AI | Báo cáo & NCKH  |
+-----------------------------------------------------------------------------+
| TỔNG QUAN HỆ THỐNG & TRẠNG THÁI AI SERVICE          [↻ Kiểm tra trạng thái] |
| +-------------------------------------------------------------------------+ |
| | [OK] FastAPI AI Service v1.2 đang hoạt động ổn định (Latency: 120ms)    | |
| +-------------------------------------------------------------------------+ |
| +------------------------+------------------------+-----------------------+ |
| | STT Engine             | LLM Engine             | Kho giáo trình RAG    | |
| | Provider: Whisper-v3   | Model: gemini-2.5-flash| Học phần: 3           | |
| | API Key: Đã cấu hình   | Prompt: v1.2 (Active)  | Tài liệu: 12 / 840 ch | |
| | WER TB: 10.4%          | [Chọn Model v] [Lưu]   | Trạng thái: Sẵn sàng  | |
| +------------------------+------------------------+-----------------------+ |
| THỐNG KÊ HOẠT ĐỘNG & XUẤT DỮ LIỆU NGHIÊN CỨU   [Lọc: 01/11 - 30/11/2026 v]  |
| [Người dùng: 156] [Học phần: 5] [Phiên hoàn tất: 412] [Đồng thuận NCKH: 91%]|
|                                                                             |
| [ Xuất báo cáo vận hành (PDF/XLSX) ]  [ Xuất tập dữ liệu khử định danh CSV ]|
+-----------------------------------------------------------------------------+
```

*[Hình 2.13: Wireframe – Màn hình Quản trị Hệ thống & Giám sát AI Service (Admin)]*

**Mô tả:** Hiển thị trạng thái sức khỏe của AI Service (STT, LLM, kho RAG), cho phép chuyển đổi cấu hình mô hình LLM / phiên bản Prompt mặc định, xem thống kê hoạt động theo thời gian và xuất tập dữ liệu nghiên cứu đã khử định danh (`FR-A-11`, `FR-A-12`, `FR-A-13`, `FR-A-14`, `FR-A-15`).

### 2.8 Quy trình nghiệp vụ (Activity Diagram)

#### 2.8.1 Quy trình nghiệp vụ của tác nhân Sinh viên

##### 2.8.1.1 Quy trình Luyện tập vấn đáp, Ghi âm và Chuyển đổi giọng nói thành văn bản (STT)

```mermaid
flowchart TD
  subgraph SV["Sinh viên"]
    S_START((Bắt đầu)) --> S1["Chọn học phần & câu hỏi vấn đáp"]
    S2["Cấp quyền Microphone & Bắt đầu ghi âm (5-7 phút)"]
    S3["Dừng ghi âm & Nghe lại bản ghi"]
    S_DEC{"Hài lòng với bản ghi?"}
    S4["Nhấn Gửi bài & Chuyển văn bản"]
    S_ERR_MIC["Xem hướng dẫn bật Microphone"]
  end

  subgraph SYS["Hệ thống (Frontend + Backend)"]
    B1["Tạo phiên luyện tập (draft) & khóa Question/Rubric Version"]
    B_MIC{"Trình duyệt có quyền Mic?"}
    B2["Kiểm tra định dạng, dung lượng <= 25MB, thời lượng 3s-10p"]
    B_VAL{"Tệp audio hợp lệ?"}
    B3["Tính SHA-256, lưu Private Object Storage (uploaded)"]
    B4["Chuyển trạng thái transcribing & gửi sang AI Service"]
    B5["Lưu LuotChuyenDoiSTT (raw_transcript) & chuyển transcript_review"]
    B_FAIL["Chuyển transcription_failed & hiển thị nút Thử lại STT"]
    B_ERR_FILE["Thông báo lỗi tệp âm thanh không hợp lệ"]
  end

  subgraph AI["Dịch vụ AI (STT Adapter)"]
    A1["Chạy mô hình STT tiếng Việt (Whisper/API)"]
    A_OK{"Nhận dạng thành công & khác rỗng?"}
  end

  S1 --> B1 --> B_MIC
  B_MIC -->|Không| S_ERR_MIC --> S_END((Kết thúc))
  B_MIC -->|Có| S2 --> S3 --> S_DEC
  S_DEC -->|Ghi lại| S2
  S_DEC -->|Đồng ý gửi| S4 --> B2 --> B_VAL
  B_VAL -->|Không| B_ERR_FILE --> S3
  B_VAL -->|Có| B3 --> B4 --> A1 --> A_OK
  A_OK -->|Thất bại / Rỗng| B_FAIL --> S_END
  A_OK -->|Thành công| B5 --> S_END
```

*[Hình 2.14: Activity Diagram – Luyện tập vấn đáp, Ghi âm và Chuyển đổi STT (Student)]*

##### 2.8.1.2 Quy trình Duyệt Transcript, Chấm điểm tự động bằng AI và Xem phản hồi

```mermaid
flowchart TD
  subgraph SV["Sinh viên"]
    T_START((Bắt đầu)) --> T1["Đọc Transcript & nghe đối chiếu bản ghi"]
    T2["Chỉnh sửa lỗi nhận dạng thuật ngữ CNTT (nếu có)"]
    T3["Nhấn Xác nhận & Gửi chấm điểm"]
    T4["Xem điểm từng tiêu chí, dẫn chứng, lỗi sai & gợi ý cải thiện"]
    T5["Chọn Luyện lại hoặc Lưu vào lịch sử"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    SYS1["Kiểm tra Transcript khác rỗng & đủ nội dung tối thiểu"]
    SYS_V{"Transcript hợp lệ?"}
    SYS2["Lưu transcript_text, khóa chỉnh sửa, chuyển trạng thái grading"]
    SYS3["Đóng gói Câu hỏi + Đáp án mẫu + RubricVersion + Transcript"]
    SYS4["Kiểm chứng JSON trả về (0 <= score <= max_score, khớp tổng điểm)"]
    SYS_J{"JSON & điểm hợp lệ?"}
    SYS5["Lưu LuotDanhGiaAI & DiemTieuChiAI, chuyển completed"]
    SYS_F["Chuyển grading_failed & hiển thị nút Thử lại chấm điểm"]
    SYS_EMPTY["Cảnh báo văn bản quá ngắn/rỗng, yêu cầu kiểm tra lại"]
  end

  subgraph AI["Dịch vụ AI (LLM & Hybrid RAG)"]
    AI1["Truy xuất ngữ cảnh giáo trình bổ trợ (nếu có)"]
    AI2["Gọi LLM (Gemini/OpenAI) phân tích ngữ nghĩa & chấm theo Rubric"]
    AI3["Trả về kết quả JSON cấu trúc + metadata model/prompt"]
  end

  T1 --> T2 --> T3 --> SYS1 --> SYS_V
  SYS_V -->|Không| SYS_EMPTY --> T2
  SYS_V -->|Có| SYS2 --> SYS3 --> AI1 --> AI2 --> AI3 --> SYS4 --> SYS_J
  SYS_J -->|Không hợp lệ| SYS_F --> T_END((Kết thúc))
  SYS_J -->|Hợp lệ| SYS5 --> T4 --> T5 --> T_END
```

*[Hình 2.15: Activity Diagram – Duyệt Transcript, Chấm điểm AI và Xem phản hồi (Student)]*

#### 2.8.2 Quy trình nghiệp vụ của tác nhân Giảng viên

##### 2.8.2.1 Quy trình Quản lý Học phần và Ghi danh sinh viên

```mermaid
flowchart TD
  subgraph GV["Giảng viên"]
    C_START((Bắt đầu)) --> C1["Chọn quản lý Học phần phụ trách"]
    C2{"Chọn thao tác"}
    C3["Nhập thông tin học phần mới (Mã, Tên, Học kỳ, Khoa)"]
    C4["Chọn học phần & thêm sinh viên (Email/MSV hoặc danh sách)"]
    C5["Xác nhận đóng học phần (Soft-delete)"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    CB1["Kiểm tra mã học phần duy nhất & dữ liệu hợp lệ"]
    CB_OK1{"Hợp lệ?"}
    CB2["Lưu học phần & gán giảng viên phụ trách"]
    CB_ERR1["Thông báo lỗi thông tin học phần"]
    CB3["Kiểm tra tài khoản sinh viên & chống trùng ghi danh"]
    CB_OK2{"Hợp lệ & chưa ghi danh?"}
    CB4["Lưu GhiDanhHocPhan & cập nhật danh sách lớp"]
    CB_ERR2["Thông báo sinh viên đã có trong học phần hoặc không tồn tại"]
    CB5["Cập nhật is_active = false (bảo toàn phiên cũ)"]
  end

  C1 --> C2
  C2 -->|Tạo học phần| C3 --> CB1 --> CB_OK1
  CB_OK1 -->|Không| CB_ERR1 --> C3
  CB_OK1 -->|Có| CB2 --> C_END((Kết thúc))

  C2 -->|Ghi danh SV| C4 --> CB3 --> CB_OK2
  CB_OK2 -->|Không| CB_ERR2 --> C4
  CB_OK2 -->|Có| CB4 --> C_END

  C2 -->|Đóng học phần| C5 --> CB5 --> C_END
```

*[Hình 2.16: Activity Diagram – Quản lý Học phần và Ghi danh (Instructor)]*

##### 2.8.2.2 Quy trình Quản lý Câu hỏi, Đáp án mẫu và Chỉ dẫn chấm điểm (Rubric)

```mermaid
flowchart TD
  subgraph GV["Giảng viên"]
    Q_START((Bắt đầu)) --> Q1["Chọn học phần & Tạo / Chỉnh sửa câu hỏi"]
    Q2["Nhập nội dung câu hỏi, đáp án tham chiếu, độ khó, thời lượng 5-7p"]
    Q3["Thiết lập Chỉ dẫn chấm điểm (Rubric) & danh sách tiêu chí"]
    Q4["Xem trước gói dữ liệu gửi AI & nhấn Lưu"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    QB1["Kiểm tra câu hỏi đã có phiên luyện tập tham chiếu chưa"]
    QB_V{"Đã được sử dụng?"}
    QB2["Tạo PhienBanCauHoi mới (version_no + 1)"]
    QB3["Cập nhật phiên bản câu hỏi hiện tại"]
    QB4["Kiểm tra Rubric: >= 1 tiêu chí, max_score > 0, khớp tổng điểm"]
    QB_R{"Rubric hợp lệ?"}
    QB_ERR["Báo lỗi tổng điểm / tiêu chí không hợp lệ"]
    QB5["Lưu PhienBanRubric (tạo version mới nếu đã sử dụng) & TieuChiRubric"]
    QB6["Kích hoạt câu hỏi sẵn sàng cho sinh viên ôn luyện"]
  end

  Q1 --> Q2 --> Q3 --> Q4 --> QB4 --> QB_R
  QB_R -->|Không| QB_ERR --> Q3
  QB_R -->|Có| QB1 --> QB_V
  QB_V -->|Có| QB2 --> QB5 --> QB6 --> Q_END((Kết thúc))
  QB_V -->|Chưa| QB3 --> QB5
```

*[Hình 2.17: Activity Diagram – Quản lý Câu hỏi, Đáp án mẫu và Rubric (Instructor)]*

##### 2.8.2.3 Quy trình Chấm đối chiếu độc lập (Blind Review) và Thống kê MAE

```mermaid
flowchart TD
  subgraph GV["Giảng viên"]
    R_START((Bắt đầu)) --> R1["Mở hàng đợi chấm đối chiếu của học phần"]
    R2["Chọn phiên luyện tập mẫu (bật chế độ Ẩn điểm AI)"]
    R3["Nghe audio / đọc Transcript đã xác nhận của sinh viên"]
    R4["Nhập điểm từng tiêu chí theo đúng RubricVersion & nhận xét"]
    R5["Xác nhận lưu kết quả chấm đối chiếu"]
    R6["Xem bảng thống kê độ lệch MAE & phân tích ca lệch lớn"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    RB1["Tải câu hỏi, đáp án mẫu, RubricVersion gốc và ẩn điểm AI"]
    RB2["Kiểm tra điểm nhập 0 <= score <= max_score từng tiêu chí"]
    RB_OK{"Điểm hợp lệ?"}
    RB_ERR["Thông báo lỗi vượt thang điểm tiêu chí"]
    RB3["Lưu DanhGiaDoiChieu & DiemTieuChiGiangVien"]
    RB4["Mở khóa hiển thị điểm AI bên cạnh điểm Giảng viên"]
    RB5["Tự động tính lại MAE tổng, MAE theo tiêu chí & sai lệch tối đa"]
  end

  R1 --> R2 --> RB1 --> R3 --> R4 --> R5 --> RB2 --> RB_OK
  RB_OK -->|Không| RB_ERR --> R4
  RB_OK -->|Có| RB3 --> RB4 --> RB5 --> R6 --> R_END((Kết thúc))
```

*[Hình 2.18: Activity Diagram – Chấm đối chiếu độc lập và Thống kê MAE (Instructor)]*

#### 2.8.3 Quy trình nghiệp vụ của tác nhân Quản trị viên

##### 2.8.3.1 Quy trình Quản lý Tài khoản và Phân quyền

```mermaid
flowchart TD
  subgraph AD["Quản trị viên"]
    U_START((Bắt đầu)) --> U1["Đăng nhập & mở Quản lý tài khoản"]
    U2["Tìm kiếm / chọn tài khoản hoặc chọn Tạo tài khoản mới"]
    U3{"Chọn thao tác"}
    U4["Nhập thông tin tài khoản mới & xác nhận"]
    U5["Chọn vai trò mới (Admin/Instructor/Student) & nhấn Lưu"]
    U6["Nhấn Khóa / Mở khóa tài khoản & xác nhận"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    UB1["Kiểm tra email duy nhất & mật khẩu >= 8 ký tự"]
    UB_OK1{"Hợp lệ?"}
    UB2["Băm mật khẩu (BCrypt), tạo tài khoản HOAT_DONG"]
    UB_ERR1["Thông báo email trùng hoặc dữ liệu sai"]
    UB3["Kiểm tra ràng buộc vai trò & cập nhật bảng user_roles"]
    UB4["Kiểm tra không tự khóa chính tài khoản Admin đang đăng nhập"]
    UB_OK2{"Hợp lệ?"}
    UB5["Đổi trạng thái HOAT_DONG <-> BI_KHOA (giữ lịch sử)"]
    UB_ERR2["Thông báo không thể khóa tài khoản quản trị hiện tại"]
  end

  U1 --> U2 --> U3
  U3 -->|Tạo mới| U4 --> UB1 --> UB_OK1
  UB_OK1 -->|Không| UB_ERR1 --> U4
  UB_OK1 -->|Có| UB2 --> U_END((Kết thúc))

  U3 -->|Phân quyền| U5 --> UB3 --> U_END

  U3 -->|Khóa / Mở khóa| U6 --> UB4 --> UB_OK2
  UB_OK2 -->|Không| UB_ERR2 --> U_END
  UB_OK2 -->|Có| UB5 --> U_END
```

*[Hình 2.19: Activity Diagram – Quản lý Tài khoản và Phân quyền (Admin)]*

##### 2.8.3.2 Quy trình Quản trị Học phần và Cấu hình AI Service

```mermaid
flowchart TD
  subgraph AD["Quản trị viên"]
    M_START((Bắt đầu)) --> M1["Truy cập Bảng điều khiển Quản trị & Giám sát AI"]
    M2{"Chọn thao tác"}
    M3["Quản lý học phần & phân công giảng viên phụ trách"]
    M4["Chọn mô hình LLM mới hoặc phiên bản Prompt mặc định & nhấn Áp dụng"]
  end

  subgraph SYS["Hệ thống (Spring Boot Backend)"]
    MB1["Gọi GET /health tới FastAPI AI Service"]
    MB2["Hiển thị trạng thái Online/Offline, STT, LLM, RAG"]
    MB3["Lưu thay đổi học phần & phân công giảng viên vào PostgreSQL"]
    MB4["Gửi yêu cầu cập nhật cấu hình sang AI Service & ghi nhật ký thay đổi"]
  end

  subgraph AI["Dịch vụ AI (FastAPI)"]
    MA1["Trả về thông tin sức khỏe dịch vụ & danh sách model khả dụng"]
    MA2["Kiểm tra tính khả dụng của Model/Prompt & áp dụng cấu hình"]
  end

  M1 --> MB1 --> MA1 --> MB2 --> M2
  M2 -->|Quản trị học phần| M3 --> MB3 --> M_END((Kết thúc))
  M2 -->|Cấu hình AI| M4 --> MB4 --> MA2 --> M_END
```

*[Hình 2.20: Activity Diagram – Quản trị Học phần và Cấu hình AI Service (Admin)]*

##### 2.8.3.3 Quy trình Báo cáo vận hành và Xuất dữ liệu nghiên cứu khử định danh

```mermaid
flowchart TD
  subgraph AD["Quản trị viên"]
    E_START((Bắt đầu)) --> E1["Truy cập trang Báo cáo vận hành & Dữ liệu NCKH"]
    E2["Chọn khoảng thời gian / học phần lọc dữ liệu"]
    E3{"Xuất dữ liệu?"}
    E4["Chọn định dạng (PDF/Excel báo cáo hoặc CSV/JSON dữ liệu NCKH)"]
    E5["Tải tệp kết quả về máy"]
  end

  subgraph SYS["Hệ thống (Backend + CSDL)"]
    EB1["Tổng hợp thống kê người dùng, học phần, phiên luyện tập & biểu đồ"]
    EB2["Lọc các phiên có research_consents = GRANTED"]
    EB3["Thay thế PII (Họ tên, Email, MSV) bằng mã giả danh participant_code"]
    EB4["Kết xuất tệp thống kê / dữ liệu nghiên cứu & ghi nhật ký xuất file"]
    EB_EMPTY["Thông báo không có dữ liệu hợp lệ trong khoảng thời gian đã chọn"]
  end

  E1 --> E2 --> EB1 --> E3
  E3 -->|Chỉ xem biểu đồ| E_END((Kết thúc))
  E3 -->|Xuất dữ liệu NCKH| E4 --> EB2
  EB2 -->|Có dữ liệu| EB3 --> EB4 --> E5 --> E_END
  EB2 -->|Không có dữ liệu| EB_EMPTY --> E_END
```

*[Hình 2.21: Activity Diagram – Báo cáo vận hành và Xuất dữ liệu nghiên cứu (Admin)]*

---

## 3. ĐẶC TẢ CHI TIẾT CÁC USE CASE

### 3.1 Đặc tả chi tiết các Use Case cho tác nhân Sinh viên (Student)

#### UC_S_01 – Đăng ký tài khoản mới

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_01 – Đăng ký tài khoản mới |
| **Tác nhân chính** | Sinh viên (Khách) |
| **Tiền điều kiện** | 1. Sinh viên chưa có tài khoản trong hệ thống.<br/>2. Sinh viên chưa đăng nhập. |
| **Luồng sự kiện chính** | 1. Sinh viên chọn chức năng "Đăng ký tài khoản" hoặc "Đăng nhập với Google".<br/>2. Hệ thống hiển thị biểu mẫu đăng ký (Họ tên, Email, Mã sinh viên, Mật khẩu, Xác nhận mật khẩu).<br/>3. Sinh viên nhập đầy đủ thông tin và nhấn "Đăng ký".<br/>4. Hệ thống kiểm tra tính hợp lệ của email, độ mạnh mật khẩu (≥ 8 ký tự) và tính duy nhất của email (không phân biệt hoa thường).<br/>5. Hệ thống băm mật khẩu bằng BCrypt, tạo tài khoản với vai trò `student`, trạng thái `HOAT_DONG`.<br/>6. Hệ thống cấp phát JWT và thông báo đăng ký thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Email đã tồn tại trong hệ thống:** Hệ thống trả mã lỗi `409 Conflict` và thông báo *"Email đã được sử dụng, vui lòng đăng nhập hoặc dùng email khác"* (quay lại bước 3).<br/>**4b. Mật khẩu dưới 8 ký tự hoặc sai định dạng email:** Hệ thống báo lỗi chi tiết tại trường tương ứng (quay lại bước 3). |
| **Hậu điều kiện** | Tài khoản sinh viên được lưu trong CSDL và có thể sử dụng để đăng nhập hệ thống. |

#### UC_S_02 – Đăng nhập tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_02 – Đăng nhập tài khoản |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã có tài khoản hợp lệ trong hệ thống.<br/>2. Sinh viên chưa đăng nhập. |
| **Luồng sự kiện chính** | 1. Sinh viên mở trang Đăng nhập.<br/>2. Hệ thống hiển thị form nhập Email và Mật khẩu.<br/>3. Sinh viên nhập thông tin và nhấn "Đăng nhập".<br/>4. Hệ thống đối chiếu email, kiểm tra mật khẩu băm và trạng thái tài khoản (`HOAT_DONG`).<br/>5. Hệ thống cấp phát JWT (`accessToken`, `expiresIn`) kèm danh sách vai trò và chuyển hướng đến Bảng điều khiển sinh viên. |
| **Luồng thay thế / Luồng lỗi** | **4a. Sai email hoặc mật khẩu:** Hệ thống trả `401 Unauthorized` và hiển thị *"Email hoặc mật khẩu không đúng"*; nếu sai liên tiếp 5 lần, tạm khóa đăng nhập trong 30 giây (BR-15).<br/>**4b. Tài khoản đang bị khóa (`BI_KHOA`):** Hệ thống hiển thị *"Tài khoản của bạn tạm thời bị khóa, vui lòng liên hệ quản trị viên"* và kết thúc Use Case. |
| **Hậu điều kiện** | Sinh viên được xác thực thành công và truy cập vào giao diện học tập cá nhân. |

#### UC_S_03 – Cập nhật hồ sơ và Quản lý đồng thuận nghiên cứu

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_03 – Cập nhật hồ sơ và Quản lý đồng thuận nghiên cứu |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Sinh viên truy cập mục "Hồ sơ cá nhân".<br/>2. Hệ thống hiển thị thông tin cá nhân (họ tên, mã sinh viên, khoa, ảnh đại diện) và mục "Đồng thuận tham gia nghiên cứu NCKH".<br/>3. Sinh viên cập nhật thông tin cá nhân hoặc bật/tắt tùy chọn đồng ý chia sẻ dữ liệu ẩn danh (transcript, điểm số, có/không bao gồm tệp âm thanh).<br/>4. Sinh viên nhấn "Lưu thay đổi".<br/>5. Hệ thống kiểm tra hợp lệ, cập nhật hồ sơ và ghi bản ghi có dấu thời gian vào `DongThuanNghienCuu` (`granted_at` / `revoked_at`).<br/>6. Hệ thống thông báo cập nhật thành công. |
| **Luồng thay thế / Luồng lỗi** | **5a. Dữ liệu hồ sơ không hợp lệ (họ tên trống, mật khẩu cũ sai khi đổi mật khẩu):** Hệ thống báo lỗi và yêu cầu nhập lại (quay lại bước 3). |
| **Hậu điều kiện** | Hồ sơ cá nhân và trạng thái đồng thuận nghiên cứu của sinh viên được lưu chính xác trong CSDL. |

#### UC_S_04 – Xem danh sách học phần đã ghi danh

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_04 – Xem danh sách học phần đã ghi danh |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Sinh viên truy cập trang "Học phần của tôi".<br/>2. Hệ thống truy vấn các học phần có bản ghi ghi danh hợp lệ của sinh viên và đang ở trạng thái mở (`is_active = true`).<br/>3. Hệ thống hiển thị danh sách học phần kèm mã học phần, tên học phần, giảng viên phụ trách, số lượng câu hỏi đang mở và số phiên đã luyện.<br/>4. Sinh viên chọn một học phần để vào ngân hàng câu hỏi ôn luyện. |
| **Luồng thay thế / Luồng lỗi** | **2a. Sinh viên chưa được ghi danh vào học phần nào:** Hệ thống hiển thị thông báo *"Bạn chưa được ghi danh vào học phần nào, vui lòng liên hệ giảng viên bộ môn"* và kết thúc Use Case. |
| **Hậu điều kiện** | Danh sách học phần thuộc phạm vi của sinh viên được hiển thị chính xác. |

#### UC_S_05 – Lọc và chọn câu hỏi ôn luyện

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_05 – Lọc và chọn câu hỏi ôn luyện |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập thành công.<br/>2. Sinh viên đã chọn một học phần được ghi danh. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị danh sách câu hỏi đang mở (`is_active = true`) của học phần kèm chủ đề, độ khó và thời lượng gợi ý (5–7 phút).<br/>2. Sinh viên nhập từ khóa tìm kiếm, chọn bộ lọc chủ đề/độ khó hoặc nhấn nút "Rút câu hỏi ngẫu nhiên".<br/>3. Hệ thống lọc danh sách tương ứng hoặc chọn ngẫu nhiên 01 câu hỏi hợp lệ.<br/>4. Sinh viên xem chi tiết câu hỏi và quyết định bắt đầu luyện tập. |
| **Luồng thay thế / Luồng lỗi** | **1a. Học phần chưa có câu hỏi nào đang mở:** Hệ thống hiển thị *"Học phần hiện chưa có câu hỏi ôn luyện"* và kết thúc Use Case.<br/>**3a. Không tìm thấy câu hỏi khớp điều kiện lọc:** Hệ thống thông báo *"Không có câu hỏi phù hợp bộ lọc"* và cho phép đặt lại bộ lọc. |
| **Hậu điều kiện** | Sinh viên chọn được một câu hỏi cụ thể để khởi tạo phiên luyện tập. |

#### UC_S_06 – Khởi tạo phiên luyện tập vấn đáp

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_06 – Khởi tạo phiên luyện tập vấn đáp |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và chọn một câu hỏi trong học phần đã ghi danh.<br/>2. Câu hỏi đang mở và có phiên bản Rubric hợp lệ. |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn nút "Bắt đầu luyện tập" tại câu hỏi đã chọn.<br/>2. Backend kiểm tra quyền ghi danh của sinh viên, trạng thái câu hỏi và sự tồn tại của phiên bản Rubric mới nhất.<br/>3. Hệ thống khởi tạo `PhienLuyenTap` ở trạng thái `draft`, chụp cố định `question_version_id` và `rubric_version_id`.<br/>4. Hệ thống điều hướng sinh viên vào Phòng luyện tập vấn đáp. |
| **Luồng thay thế / Luồng lỗi** | **2a. Câu hỏi chưa có Rubric hợp lệ:** Hệ thống chặn khởi tạo và thông báo *"Câu hỏi này chưa có chỉ dẫn chấm điểm, vui lòng chọn câu hỏi khác"*.<br/>**2b. Học phần đã bị đóng hoặc sinh viên không thuộc học phần:** Backend trả `403 Forbidden` và thông báo không có quyền truy cập. |
| **Hậu điều kiện** | Một phiên luyện tập mới ở trạng thái `draft` được tạo và gắn cố định phiên bản đề/Rubric. |

#### UC_S_07 – Kiểm tra Microphone và Ghi âm câu trả lời

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_07 – Kiểm tra Microphone và Ghi âm câu trả lời |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Phiên luyện tập đang ở trạng thái `draft`.<br/>2. Thiết bị của sinh viên có Microphone và trình duyệt hỗ trợ MediaRecorder API. |
| **Luồng sự kiện chính** | 1. Hệ thống yêu cầu quyền truy cập Microphone của trình duyệt và kiểm tra tín hiệu âm thanh đầu vào.<br/>2. Sinh viên đọc câu hỏi và nhấn nút "Bắt đầu ghi âm".<br/>3. Hệ thống chuyển phiên sang trạng thái `recording`, kích hoạt thu âm tiếng Việt và chạy đồng hồ đếm thời lượng trực tiếp.<br/>4. Sinh viên trình bày câu trả lời (khung gợi ý 5–7 phút); có thể nhấn "Tạm dừng" / "Tiếp tục" nếu cần.<br/>5. Khi hoàn tất câu trả lời, sinh viên nhấn "Dừng ghi âm".<br/>6. Hệ thống đóng gói dữ liệu ghi âm cục bộ sẵn sàng nghe lại hoặc gửi lên máy chủ. |
| **Luồng thay thế / Luồng lỗi** | **1a. Sinh viên từ chối quyền Microphone hoặc không tìm thấy thiết bị thu âm:** Hệ thống hiển thị hướng dẫn cấp quyền trên trình duyệt và không cho bắt đầu ghi âm.<br/>**4a. Thời lượng đạt ngưỡng tối đa (10 phút):** Hệ thống cảnh báo và tự động dừng ghi âm để đảm bảo giới hạn kỹ thuật (BR-07). |
| **Hậu điều kiện** | Bản ghi âm câu trả lời được tạo tạm trên trình duyệt và sẵn sàng cho bước kiểm tra/tải lên. |

#### UC_S_08 – Nghe lại, Ghi lại hoặc Hủy phiên

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_08 – Nghe lại, Ghi lại hoặc Hủy phiên |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên vừa dừng ghi âm trong phòng luyện tập (hoặc đang ở trạng thái chưa nộp). |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn nút "Nghe lại" trên trình phát âm thanh cục bộ.<br/>2. Hệ thống phát lại bản ghi để sinh viên tự kiểm tra độ rõ và tiếng ồn.<br/>3. Nếu chưa hài lòng, sinh viên nhấn "Ghi lại" → hệ thống xóa bản tạm cũ và quay lại trạng thái sẵn sàng ghi âm.<br/>4. Nếu muốn dừng luyện tập, sinh viên nhấn "Hủy phiên" và xác nhận → hệ thống chuyển trạng thái phiên sang `cancelled`. |
| **Luồng thay thế / Luồng lỗi** | **4a. Sinh viên bấm "Hủy bỏ" trên hộp thoại xác nhận:** Hệ thống giữ nguyên phiên hiện tại và bản ghi tạm. |
| **Hậu điều kiện** | Bản ghi được sinh viên xác nhận đạt chất lượng hoặc phiên được hủy sạch sẽ. |

#### UC_S_09 – Tải lên tệp âm thanh an toàn

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_09 – Tải lên tệp âm thanh an toàn |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã có bản ghi âm hoàn chỉnh trong phiên luyện tập.<br/>2. Kết nối mạng ổn định. |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn "Gửi bài & Chuyển văn bản".<br/>2. Frontend gửi tệp âm thanh qua `multipart/form-data` tới Spring Boot Backend.<br/>3. Backend kiểm tra quyền sở hữu phiên, định dạng MIME (`webm`, `wav`, `mp3`, `m4a`), dung lượng (≤ 25 MB) và thời lượng (> 3 giây và ≤ 10 phút).<br/>4. Backend tính mã băm SHA-256, lưu tệp vào Private Object Storage, tạo bản ghi `TepAmThanh` (kèm `expires_at`) và cập nhật trạng thái phiên thành `uploaded`.<br/>5. Hệ thống tự động chuyển tiếp sang bước chuyển đổi STT (UC_S_10). |
| **Luồng thay thế / Luồng lỗi** | **3a. Tệp sai định dạng, vượt quá 25 MB hoặc ngắn hơn 3 giây:** Backend trả `400 Bad Request` kèm thông báo lý do cụ thể; sinh viên được phép ghi lại.<br/>**2a. Gián đoạn kết nối mạng khi đang tải lên:** Frontend giữ lại bản ghi tạm cục bộ và hiển thị nút "Thử tải lên lại". |
| **Hậu điều kiện** | Tệp âm thanh được lưu an toàn trong Private Object Storage và phiên ở trạng thái `uploaded`. |

#### UC_S_10 – Tự động chuyển giọng nói tiếng Việt sang văn bản (STT)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_10 – Tự động chuyển giọng nói tiếng Việt sang văn bản (STT) |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Phiên luyện tập đang ở trạng thái `uploaded` (hoặc `transcription_failed` khi thử lại) và đã có `TepAmThanh` hợp lệ. |
| **Luồng sự kiện chính** | 1. Backend cập nhật trạng thái phiên sang `transcribing` và gửi tệp âm thanh (kèm ngôn ngữ `vi`) sang FastAPI AI Service.<br/>2. AI Service gọi STT Adapter (Whisper / faster-whisper / API tương đương) để nhận dạng giọng nói tiếng Việt.<br/>3. AI Service trả về `raw_transcript` cùng metadata (`provider`, `model_version`, `processing_ms`).<br/>4. Backend lưu một bản ghi mới trong `LuotChuyenDoiSTT`, sao chép ban đầu vào vùng duyệt văn bản và chuyển trạng thái phiên sang `transcript_review`.<br/>5. Giao diện hiển thị màn hình Duyệt Transcript cho sinh viên. |
| **Luồng thay thế / Luồng lỗi** | **2a. Dịch vụ AI quá thời gian chờ (timeout) hoặc gặp lỗi kết nối:** Backend ghi nhận bản ghi lỗi trong `LuotChuyenDoiSTT`, chuyển phiên sang `transcription_failed` và hiển thị nút "Thử lại STT" mà không làm mất tệp âm thanh.<br/>**3a. `raw_transcript` rỗng hoặc không nhận diện được tiếng nói:** Hệ thống thông báo *"Không nhận diện được lời nói trong bản ghi, vui lòng kiểm tra microphone và ghi lại"*. |
| **Hậu điều kiện** | Bản ghi `LuotChuyenDoiSTT` được lưu nguyên vẹn (`raw_transcript`) và phiên chuyển sang `transcript_review`. |

#### UC_S_11 – Xem, chỉnh sửa và xác nhận Transcript

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_11 – Xem, chỉnh sửa và xác nhận Transcript |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Phiên luyện tập đang ở trạng thái `transcript_review`. |
| **Luồng sự kiện chính** | 1. Hệ thống hiển thị văn bản nhận dạng từ STT kèm trình phát lại tệp âm thanh.<br/>2. Sinh viên đọc lại văn bản, chỉnh sửa các lỗi nhận dạng chính tả hoặc thuật ngữ chuyên ngành CNTT (ví dụ: *Primary Key*, *Normalization*, *Deadlock*).<br/>3. Sinh viên nhấn nút "Xác nhận & Gửi chấm điểm".<br/>4. Backend kiểm tra văn bản khác rỗng và đạt độ dài tối thiểu, lưu vào `transcriptDaXacNhan`, ghi `thoiDiemXacNhanTranscript` và khóa chỉnh sửa Transcript (vẫn giữ nguyên `raw_transcript` gốc ở `LuotChuyenDoiSTT`).<br/>5. Hệ thống kích hoạt bước Chấm điểm AI (UC_S_12). |
| **Luồng thay thế / Luồng lỗi** | **4a. Sinh viên xóa trắng nội dung hoặc văn bản quá ngắn (< 10 từ):** Hệ thống cảnh báo *"Nội dung câu trả lời quá ngắn để chấm điểm, vui lòng kiểm tra lại"* và không gửi sang AI Service.<br/>**2a. Sinh viên thấy bản dịch STT quá kém:** Sinh viên có thể nhấn "Chạy lại STT" hoặc "Ghi âm lại từ đầu". |
| **Hậu điều kiện** | Transcript đã xác nhận được khóa và lưu vào phiên luyện tập để gửi sang bước chấm điểm. |

#### UC_S_12 – Chấm điểm tự động theo Rubric bằng LLM

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_12 – Chấm điểm tự động theo Rubric bằng LLM |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Phiên luyện tập đã có `transcriptDaXacNhan` hợp lệ và đang chờ chấm (`transcript_review` hoặc `grading_failed`). |
| **Luồng sự kiện chính** | 1. Backend chuyển phiên sang trạng thái `grading` và đóng gói dữ liệu gồm: nội dung câu hỏi, đáp án tham chiếu, `PhienBanRubric` (chỉ dẫn chung + các tiêu chí) và `transcriptDaXacNhan`.<br/>2. FastAPI AI Service truy xuất thêm ngữ cảnh giáo trình tham khảo (nếu học phần có kho RAG, với trọng số phụ theo BR-16) và gọi LLM Adapter (Gemini / OpenAI) theo `prompt_version` hiện hành.<br/>3. LLM phân tích ngữ nghĩa, chấm điểm từng tiêu chí, trích dẫn bằng chứng, liệt kê điểm mạnh, lỗi sai/ý thiếu, gợi ý cải thiện và trả về JSON cấu trúc.<br/>4. Backend kiểm chứng JSON: đầy đủ tiêu chí, `0 <= score <= max_score`, khớp tổng điểm.<br/>5. Backend lưu `LuotDanhGiaAI` và các bản ghi `DiemTieuChiAI`, chuyển trạng thái phiên sang `completed`. |
| **Luồng thay thế / Luồng lỗi** | **3a. LLM trả về sai định dạng JSON hoặc quá timeout:** AI Service tự động thử lại 1–2 lần; nếu vẫn thất bại, Backend ghi `LuotDanhGiaAI` trạng thái lỗi, chuyển phiên sang `grading_failed` và hiển thị nút "Thử lại chấm điểm".<br/>**4a. LLM phát hiện câu trả lời mơ hồ hoặc thiếu chắc chắn:** Hệ thống đặt `canGiangVienRaSoat = true` (`needs_human_review`) và lưu ghi chú không chắc chắn. |
| **Hậu điều kiện** | Kết quả chấm điểm có cấu trúc được lưu vào CSDL kèm đầy đủ metadata phiên bản mô hình và Prompt; phiên ở trạng thái `completed`. |

#### UC_S_13 – Xem kết quả chấm điểm chi tiết và gợi ý cải thiện

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_13 – Xem kết quả chấm điểm chi tiết và gợi ý cải thiện |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và sở hữu phiên luyện tập ở trạng thái `completed`. |
| **Luồng sự kiện chính** | 1. Hệ thống điều hướng tới màn hình Kết quả đánh giá ngay sau khi chấm xong (hoặc khi sinh viên mở từ lịch sử).<br/>2. Hệ thống hiển thị: Tổng điểm đạt được / Điểm tối đa, bảng điểm từng tiêu chí Rubric kèm dẫn chứng trích dẫn từ Transcript, danh sách điểm mạnh, lỗi sai/ý thiếu và đề xuất hướng cải thiện cụ thể.<br/>3. Hệ thống hiển thị rõ nhãn thông báo kết quả AI chỉ phục vụ ôn luyện tham khảo; nếu phiên có cờ `canGiangVienRaSoat = true`, hiển thị khuyến nghị trao đổi thêm với giảng viên. |
| **Luồng thay thế / Luồng lỗi** | **1a. Sinh viên cố truy cập mã phiên của người khác:** Backend trả `403 Forbidden` và chặn hiển thị dữ liệu (BR-10). |
| **Hậu điều kiện** | Sinh viên nắm rõ điểm mạnh, lỗ hổng kiến thức và cách cải thiện câu trả lời của mình. |

#### UC_S_14 – Xem danh sách lịch sử luyện tập cá nhân

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_14 – Xem danh sách lịch sử luyện tập cá nhân |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Sinh viên chọn mục "Lịch sử luyện tập".<br/>2. Hệ thống truy vấn danh sách phiên luyện tập thuộc quyền sở hữu của sinh viên, sắp xếp theo thời gian mới nhất trước.<br/>3. Hệ thống hiển thị tên học phần, tiêu đề câu hỏi, thời điểm thực hiện, trạng thái phiên và tổng điểm AI (nếu đã hoàn tất).<br/>4. Sinh viên có thể lọc theo học phần, câu hỏi hoặc trạng thái phiên. |
| **Luồng thay thế / Luồng lỗi** | **2a. Sinh viên chưa có phiên luyện tập nào:** Hệ thống hiển thị *"Bạn chưa thực hiện phiên luyện tập nào"* kèm nút chuyển nhanh tới trang chọn học phần. |
| **Hậu điều kiện** | Danh sách lịch sử luyện tập cá nhân được hiển thị chính xác. |

#### UC_S_15 – Xem lại chi tiết phiên luyện tập cũ

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_15 – Xem lại chi tiết phiên luyện tập cũ |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và có ít nhất một phiên trong lịch sử. |
| **Luồng sự kiện chính** | 1. Sinh viên chọn một phiên cụ thể trong danh sách lịch sử.<br/>2. Hệ thống tải đúng `PhienBanCauHoi` và `PhienBanRubric` đã gắn với phiên đó, Transcript đã xác nhận, kết quả AI mới nhất và nhận xét đối chiếu của giảng viên (nếu giảng viên đã chấm mẫu).<br/>3. Nếu `TepAmThanh` chưa hết hạn lưu trữ, hệ thống cấp URL tải tạm thời có thời hạn để sinh viên nghe lại.<br/>4. Hệ thống hiển thị toàn bộ thông tin chi tiết phiên. |
| **Luồng thay thế / Luồng lỗi** | **3a. Tệp âm thanh đã hết hạn lưu trữ và bị xóa định kỳ (`deleted_at != null`):** Hệ thống hiển thị thông báo *"Bản ghi âm đã hết thời hạn lưu trữ, văn bản và kết quả đánh giá vẫn được giữ nguyên"*. |
| **Hậu điều kiện** | Sinh viên xem lại đầy đủ bài làm cũ mà không bị sai lệch dù câu hỏi/Rubric hiện tại đã được cập nhật phiên bản mới. |

#### UC_S_16 – So sánh tiến bộ qua nhiều lần thử và Luyện lại

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_16 – So sánh tiến bộ qua nhiều lần thử và Luyện lại |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và đã hoàn tất ít nhất một phiên cho câu hỏi đang xem. |
| **Luồng sự kiện chính** | 1. Tại màn hình Kết quả hoặc Chi tiết lịch sử, sinh viên chọn "So sánh các lần thử" của câu hỏi đó.<br/>2. Hệ thống tổng hợp điểm tổng và điểm từng tiêu chí của các lần luyện tập trước đó cho cùng câu hỏi và hiển thị dạng bảng/biểu đồ xu hướng.<br/>3. Sinh viên nhấn nút "Luyện lại câu hỏi này" để khởi tạo phiên luyện tập mới (UC_S_06). |
| **Luồng thay thế / Luồng lỗi** | **2a. Câu hỏi mới chỉ có 01 lần hoàn tất:** Hệ thống thông báo *"Hoàn tất thêm ít nhất một lần luyện tập nữa để xem biểu đồ so sánh tiến bộ"*. |
| **Hậu điều kiện** | Sinh viên đánh giá được mức độ tiến bộ của bản thân và có thể bắt đầu ngay lượt luyện tập mới. |

#### UC_S_17 – Tự động hiệu đính chính tả và chuẩn hóa thuật ngữ CNTT (AI)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_17 – Tự động hiệu đính chính tả và chuẩn hóa thuật ngữ CNTT (AI) |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Phiên luyện tập đang ở trạng thái `transcript_review` và đã có bản `raw_transcript` từ bước STT. |
| **Luồng sự kiện chính** | 1. Ngay sau bước STT (hoặc khi sinh viên bấm nút "Hiệu đính thuật ngữ bằng AI" trên màn hình duyệt Transcript), hệ thống gửi `raw_transcript` kèm nội dung câu hỏi, tóm tắt Rubric và từ điển thuật ngữ học phần (nếu có) sang AI Service.<br/>2. LLM hiệu đính các lỗi chính tả nhận dạng tiếng Việt và chuẩn hóa thuật ngữ chuyên ngành CNTT mà không tự ý thêm kiến thức mới ngoài ý sinh viên đã nói.<br/>3. Hệ thống lưu `corrected_transcript` tách biệt với `raw_transcript` (BR-17) và hiển thị để sinh viên so sánh, chỉnh sửa tiếp trước khi xác nhận. |
| **Luồng thay thế / Luồng lỗi** | **2a. AI Service lỗi hoặc quá timeout:** Hệ thống giữ nguyên `raw_transcript` để sinh viên tự sửa thủ công và hiển thị cảnh báo nhẹ. |
| **Hậu điều kiện** | Văn bản câu trả lời được chuẩn hóa thuật ngữ chuyên ngành rõ ràng trong khi bản gốc STT vẫn được bảo toàn. |

#### UC_S_18 – Xem gợi ý ôn tập đa cấp (Hint Box)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_18 – Xem gợi ý ôn tập đa cấp (Hint Box) |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Sinh viên đang ở Phòng luyện tập vấn đáp theo chế độ ôn luyện thông thường (không phải chế độ Mock Exam). |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn mở "Hộp gợi ý ôn tập".<br/>2. Sinh viên chọn Mức 1 ("Từ khóa trọng tâm" – `keywords`) hoặc Mức 2 ("Dàn ý các bước trình bày" – `outline`).<br/>3. Hệ thống gửi câu hỏi, chủ đề và tóm tắt Rubric sang AI Service để sinh gợi ý ngắn gọn tương ứng (có lưu cache cục bộ trong phiên để tránh gọi lặp).<br/>4. Hệ thống hiển thị danh sách từ khóa hoặc dàn ý từng bước mà không tiết lộ nguyên văn đáp án mẫu (BR-18). |
| **Luồng thay thế / Luồng lỗi** | **1a. Sinh viên đang ở chế độ Thi thử mô phỏng (Mock Exam):** Nút Hộp gợi ý bị vô hiệu hóa hoàn toàn.<br/>**3a. AI Service ngoại tuyến:** Hệ thống thông báo *"Không thể tải gợi ý lúc này, bạn vẫn có thể tiếp tục ghi âm bình thường"*. |
| **Hậu điều kiện** | Sinh viên có định hướng cấu trúc câu trả lời trước khi bắt đầu ghi âm. |

#### UC_S_19 – Nghe phản hồi AI bằng giọng nói (TTS) và Xem trích dẫn giáo trình nguồn

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_19 – Nghe phản hồi AI bằng giọng nói (TTS) và Xem trích dẫn giáo trình nguồn |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đang xem màn hình Kết quả đánh giá của một phiên đã hoàn tất (`completed`). |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn nút "Nghe phản hồi AI" → trình duyệt kích hoạt bộ tổng hợp giọng nói (TTS) đọc to nhận xét tổng quan, điểm mạnh và gợi ý cải thiện; sinh viên có thể bấm "Dừng đọc" bất cứ lúc nào.<br/>2. Tại danh sách lỗi sai / ý thiếu, sinh viên mở mục "Trích dẫn giáo trình tham khảo (`rag_references`)".<br/>3. Hệ thống hiển thị tên tài liệu nguồn, vị trí đoạn trích và nội dung kiến thức chuẩn từ kho Hybrid RAG của học phần để sinh viên ôn tập ngay. |
| **Luồng thay thế / Luồng lỗi** | **1a. Trình duyệt không hỗ trợ giọng đọc tiếng Việt:** Hệ thống thông báo và giữ nguyên phần hiển thị văn bản.<br/>**2a. Học phần chưa có giáo trình RAG:** Hệ thống chỉ hiển thị nhận xét theo Đáp án mẫu và Rubric của giảng viên. |
| **Hậu điều kiện** | Sinh viên tiếp thu phản hồi trực quan qua cả kênh thính giác và tài liệu nguồn chính thống. |

#### UC_S_20 – Thi thử vấn đáp theo bộ đề nhiều câu hỏi (Mock Oral Exam) *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_20 – Thi thử vấn đáp theo bộ đề nhiều câu hỏi (Mock Oral Exam) |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập vào học phần có ít nhất 2 câu hỏi đang mở đã có Rubric hợp lệ. |
| **Luồng sự kiện chính** | 1. Sinh viên chọn chức năng "Thi thử mô phỏng (Mock Exam)" và chọn số câu hỏi (2–3 câu).<br/>2. Hệ thống rút ngẫu nhiên bộ câu hỏi không trùng lặp, khóa hoàn toàn Hộp gợi ý (BR-18) và khởi chạy đồng hồ tổng cho cả ca thi.<br/>3. Sinh viên trả lời ghi âm lần lượt từng câu hỏi, duyệt Transcript và nộp toàn bộ ca thi.<br/>4. AI Service chấm từng câu theo Rubric tương ứng; hệ thống tổng hợp bảng điểm trung bình cả ca thi và lưu thành một tổ hợp phiên luyện tập. |
| **Luồng thay thế / Luồng lỗi** | **1a. Học phần không đủ số câu hỏi hợp lệ:** Hệ thống thông báo số câu khả dụng tối đa.<br/>**3a. Hết thời gian tổng ca thi:** Hệ thống tự động dừng ghi âm câu hiện tại và chuyển sang bước xử lý các câu đã trả lời. |
| **Hậu điều kiện** | Sinh viên trải nghiệm trọn vẹn áp lực thời gian của một ca thi vấn đáp cuối kỳ và nhận báo cáo điểm tổng hợp. |

#### UC_S_21 – Trả lời câu hỏi phụ đào sâu theo phương pháp Socratic *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_21 – Trả lời câu hỏi phụ đào sâu theo phương pháp Socratic |
| **Tác nhân chính** | Sinh viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Phiên luyện tập chính đã hoàn tất chấm điểm và AI phát hiện còn tiêu chí chưa đạt tối đa hoặc ý giải thích mơ hồ. |
| **Luồng sự kiện chính** | 1. Tại màn hình Kết quả, sinh viên chọn nút "Luyện trả lời câu hỏi phụ (Socratic)".<br/>2. Hệ thống gửi câu hỏi gốc, Transcript đã nộp và danh sách ý thiếu sang AI Service để sinh 1–2 câu hỏi phụ đánh trực tiếp vào lỗ hổng kiến thức đó.<br/>3. Sinh viên ghi âm câu trả lời ngắn (1–2 phút) cho câu hỏi phụ.<br/>4. Hệ thống thực hiện STT, đánh giá mức độ khắc phục lỗ hổng và hiển thị nhận xét bổ sung (không làm thay đổi điểm gốc của phiên chính). |
| **Luồng thay thế / Luồng lỗi** | **1a. Câu trả lời chính đã đạt điểm tuyệt đối ở mọi tiêu chí:** AI gợi ý câu hỏi mở rộng ứng dụng thực tế hoặc thông báo sinh viên đã nắm vững kiến thức. |
| **Hậu điều kiện** | Bản ghi `CauHoiPhuSocratic` được lưu kèm phiên luyện tập giúp rèn luyện tư duy phản biện trước câu hỏi xoáy. |

#### UC_S_22 – Lộ trình ôn tập cá nhân hóa và Nhắc ôn tập ngắt quãng *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_22 – Lộ trình ôn tập cá nhân hóa và Nhắc ôn tập ngắt quãng |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và có tối thiểu 01 phiên luyện tập hoàn tất. |
| **Luồng sự kiện chính** | 1. Sinh viên truy cập mục "Lộ trình ôn tập" trên Bảng điều khiển.<br/>2. Hệ thống tổng hợp điểm lịch sử theo từng chủ đề và tiêu chí Rubric để hiển thị biểu đồ năng lực hiện tại.<br/>3. Hệ thống tính toán và gợi ý danh sách câu hỏi ưu tiên ôn lại theo chu kỳ lặp lại ngắt quãng (ưu tiên các câu có điểm < 7.0 hoặc lâu chưa luyện lại).<br/>4. Sinh viên chọn câu hỏi từ danh sách đề xuất để bắt đầu phiên luyện tập mới (UC_S_06). |
| **Luồng thay thế / Luồng lỗi** | **1a. Sinh viên chưa có phiên luyện tập nào:** Hệ thống hiển thị thông báo hướng dẫn làm bài đầu tiên để khởi tạo lộ trình cá nhân hóa. |
| **Hậu điều kiện** | Sinh viên nắm rõ vùng kiến thức yếu và được dẫn hướng ôn tập có hệ thống. |

#### UC_S_23 – Đánh dấu câu hỏi khó (Bookmark) và Ghi chú cá nhân *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_S_23 – Đánh dấu câu hỏi khó (Bookmark) và Ghi chú cá nhân |
| **Tác nhân chính** | Sinh viên |
| **Tiền điều kiện** | 1. Sinh viên đã đăng nhập và đang xem ngân hàng câu hỏi hoặc kết quả phiên luyện tập. |
| **Luồng sự kiện chính** | 1. Sinh viên nhấn biểu tượng đánh dấu ("Cần ôn lại") hoặc mở khung Ghi chú cá nhân trên câu hỏi.<br/>2. Sinh viên nhập nội dung ghi chú tóm tắt ý cần nhớ và nhấn lưu.<br/>3. Hệ thống lưu bản ghi riêng tư gắn với `(student_id, question_id)`.<br/>4. Ở màn hình Ngân hàng câu hỏi và Lịch sử, sinh viên có thể bật bộ lọc "Câu hỏi đã đánh dấu" để ôn tập nhanh. |
| **Luồng thay thế / Luồng lỗi** | **2a. Sinh viên bỏ đánh dấu hoặc xóa ghi chú:** Hệ thống cập nhật trạng thái ngay lập tức. |
| **Hậu điều kiện** | Danh sách câu hỏi trọng tâm và ghi chú cá nhân của sinh viên được lưu trữ riêng tư và đồng bộ. |

---

### 3.2 Đặc tả chi tiết các Use Case cho tác nhân Giảng viên (Instructor)

#### UC_I_01 – Đăng nhập tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_01 – Đăng nhập tài khoản |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã được cấp tài khoản có vai trò `instructor`.<br/>2. Giảng viên chưa đăng nhập. |
| **Luồng sự kiện chính** | 1. Giảng viên mở trang Đăng nhập.<br/>2. Giảng viên nhập email (`@qnu.edu.vn`) và mật khẩu (hoặc đăng nhập Google OAuth2).<br/>3. Hệ thống xác thực tài khoản, kiểm tra trạng thái `HOAT_DONG` và vai trò `instructor`.<br/>4. Hệ thống cấp JWT và chuyển hướng đến Không gian làm việc của Giảng viên. |
| **Luồng thay thế / Luồng lỗi** | **3a. Sai thông tin đăng nhập hoặc tài khoản bị khóa:** Hệ thống hiển thị thông báo lỗi tương ứng và không cấp quyền truy cập. |
| **Hậu điều kiện** | Giảng viên đăng nhập thành công và thấy danh sách các học phần phụ trách. |

#### UC_I_02 – Tạo học phần

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_02 – Tạo học phần |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn chức năng "Tạo học phần mới".<br/>2. Hệ thống hiển thị form nhập: Mã học phần, Tên học phần, Mô tả, Học kỳ, Khoa/Bộ môn.<br/>3. Giảng viên nhập đầy đủ thông tin và nhấn "Tạo học phần".<br/>4. Hệ thống kiểm tra mã học phần hợp lệ và không trùng lặp trong cùng học kỳ.<br/>5. Hệ thống lưu học phần, tự động gán giảng viên hiện tại vào bảng phân công giảng viên và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Thiếu thông tin bắt buộc hoặc mã học phần đã tồn tại:** Hệ thống hiển thị thông báo lỗi cụ thể và yêu cầu nhập lại (quay lại bước 3). |
| **Hậu điều kiện** | Học phần mới được tạo và hiển thị trong danh sách học phần phụ trách của giảng viên. |

#### UC_I_03 – Chỉnh sửa thông tin học phần

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_03 – Chỉnh sửa thông tin học phần |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập.<br/>2. Giảng viên đang phụ trách học phần cần chỉnh sửa. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn học phần phụ trách và nhấn "Chỉnh sửa".<br/>2. Hệ thống hiển thị thông tin hiện tại của học phần.<br/>3. Giảng viên cập nhật tên, mô tả, học kỳ hoặc khoa/bộ môn và nhấn "Lưu".<br/>4. Hệ thống kiểm tra tính hợp lệ, lưu cập nhật và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Dữ liệu trống hoặc trùng mã học phần khác:** Hệ thống báo lỗi và giữ nguyên form chỉnh sửa (quay lại bước 3). |
| **Hậu điều kiện** | Thông tin mới của học phần được cập nhật vào CSDL. |

#### UC_I_04 – Đóng / Ẩn học phần phụ trách

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_04 – Đóng / Ẩn học phần phụ trách |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và đang phụ trách học phần đang mở. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn nút "Đóng học phần" tại học phần tương ứng.<br/>2. Hệ thống hiển thị hộp thoại xác nhận nêu rõ sinh viên sẽ không thể tạo phiên luyện tập mới nhưng lịch sử cũ vẫn được giữ nguyên.<br/>3. Giảng viên xác nhận đóng.<br/>4. Hệ thống cập nhật `is_active = false` (soft-delete theo BR-12) và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Giảng viên chọn "Hủy":** Hệ thống đóng hộp thoại, không thay đổi trạng thái học phần. |
| **Hậu điều kiện** | Học phần chuyển sang trạng thái đóng; toàn bộ dữ liệu câu hỏi, Rubric và phiên cũ được bảo toàn. |

#### UC_I_05 – Quản lý danh sách sinh viên ghi danh

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_05 – Quản lý danh sách sinh viên ghi danh |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn một học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên mở mục "Sinh viên ghi danh" của học phần.<br/>2. Hệ thống hiển thị danh sách sinh viên hiện đang ghi danh.<br/>3. Giảng viên chọn "Thêm sinh viên" (nhập email/mã sinh viên hoặc tải tệp CSV danh sách lớp) hoặc chọn "Gỡ khỏi học phần".<br/>4. Hệ thống kiểm tra tài khoản tồn tại, kiểm tra chống trùng ghi danh (`course_id`, `student_id`) và cập nhật bảng `GhiDanhHocPhan`.<br/>5. Hệ thống thông báo kết quả cập nhật. |
| **Luồng thay thế / Luồng lỗi** | **4a. Sinh viên đã ghi danh trong học phần hoặc email chưa tồn tại:** Hệ thống hiển thị danh sách dòng bỏ qua/lỗi rõ ràng mà không làm gián đoạn các dòng hợp lệ khác. |
| **Hậu điều kiện** | Danh sách sinh viên được quyền truy cập ôn luyện của học phần được cập nhật chính xác. |

#### UC_I_06 – Tạo câu hỏi vấn đáp và đáp án tham chiếu

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_06 – Tạo câu hỏi vấn đáp và đáp án tham chiếu |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn "Thêm câu hỏi mới".<br/>2. Hệ thống hiển thị biểu mẫu tạo câu hỏi.<br/>3. Giảng viên nhập: Tiêu đề, Nội dung câu hỏi, Chủ đề, Độ khó (Dễ/Trung bình/Khó), Thời lượng gợi ý (mặc định 360 giây trong khung 5–7 phút), Thẻ từ khóa và Đáp án tham chiếu (các ý chính mong đợi).<br/>4. Giảng viên nhấn "Lưu câu hỏi".<br/>5. Hệ thống kiểm tra dữ liệu hợp lệ, tạo bản ghi `CauHoi` cùng `PhienBanCauHoi` phiên bản `v1` và gợi ý chuyển tiếp sang bước thiết lập Rubric (UC_I_11). |
| **Luồng thay thế / Luồng lỗi** | **5a. Thiếu tiêu đề, nội dung câu hỏi hoặc thời lượng ngoài khoảng hợp lệ:** Hệ thống báo lỗi chi tiết tại trường tương ứng (quay lại bước 3). |
| **Hậu điều kiện** | Câu hỏi mới kèm phiên bản `v1` được lưu trong ngân hàng câu hỏi của học phần. |

#### UC_I_07 – Chỉnh sửa câu hỏi theo cơ chế phiên bản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_07 – Chỉnh sửa câu hỏi theo cơ chế phiên bản |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và câu hỏi cần sửa thuộc học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn câu hỏi cần chỉnh sửa và mở biểu mẫu cập nhật.<br/>2. Giảng viên thay đổi nội dung câu hỏi, đáp án tham chiếu, độ khó hoặc thời lượng và nhấn "Lưu".<br/>3. Hệ thống kiểm tra câu hỏi hiện tại đã từng có phiên luyện tập nào tham chiếu chưa.<br/>4. Nếu đã có phiên luyện tập tham chiếu, hệ thống tạo một `PhienBanCauHoi` mới (`version_no + 1`) và kế thừa/nhân bản cấu trúc Rubric liên quan; nếu chưa từng sử dụng, hệ thống cho phép cập nhật phiên bản hiện hành.<br/>5. Hệ thống thông báo lưu phiên bản thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Dữ liệu chỉnh sửa không hợp lệ:** Hệ thống báo lỗi và yêu cầu điều chỉnh (quay lại bước 2). |
| **Hậu điều kiện** | Nội dung câu hỏi mới có hiệu lực cho các phiên luyện tập tiếp theo; các phiên cũ vẫn trỏ chính xác về phiên bản đề bài cũ (BR-02). |

#### UC_I_08 – Bật/tắt và Tìm kiếm câu hỏi

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_08 – Bật/tắt và Tìm kiếm câu hỏi |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và đang ở trang Ngân hàng câu hỏi của học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên nhập từ khóa hoặc chọn bộ lọc theo chủ đề, độ khó, trạng thái hiển thị.<br/>2. Hệ thống lọc và hiển thị danh sách câu hỏi kèm số phiên bản câu hỏi/Rubric hiện hành.<br/>3. Giảng viên bật hoặc tắt công tắc `is_active` của một câu hỏi.<br/>4. Hệ thống kiểm tra (nếu bật mở, kiểm tra câu hỏi đã có Rubric hợp lệ) và lưu trạng thái mới. |
| **Luồng thay thế / Luồng lỗi** | **4a. Cố bật hiển thị câu hỏi chưa có Rubric hợp lệ:** Hệ thống cảnh báo *"Cần thiết lập Rubric hợp lệ trước khi mở câu hỏi cho sinh viên"* (BR-01). |
| **Hậu điều kiện** | Trạng thái hiển thị câu hỏi được cập nhật tức thời cho sinh viên. |

#### UC_I_09 – Quản lý tài liệu giáo trình tham khảo (RAG)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_09 – Quản lý tài liệu giáo trình tham khảo (RAG) |
| **Tác nhân chính** | Giảng viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn học phần phụ trách.<br/>2. Dịch vụ AI đang hoạt động (Online). |
| **Luồng sự kiện chính** | 1. Giảng viên truy cập mục "Tài liệu giáo trình" của học phần.<br/>2. Giảng viên tải lên tệp giáo trình/bài giảng (PDF/DOCX/TXT) hoặc chọn kiểm thử truy vấn tìm đoạn kiến thức.<br/>3. Hệ thống gửi tài liệu sang AI Service để tách đoạn (chunking) và lập chỉ mục tìm kiếm lai (Hybrid RAG: Dense Vector + BM25).<br/>4. Hệ thống hiển thị danh sách tài liệu đã lập chỉ mục, số lượng đoạn văn bản (chunks) và cho phép giảng viên xóa tài liệu nhiễu. |
| **Luồng thay thế / Luồng lỗi** | **3a. Tệp không đúng định dạng, bị lỗi đọc hoặc AI Service ngoại tuyến:** Hệ thống thông báo lỗi chi tiết và không ghi nhận tài liệu hỏng vào chỉ mục. |
| **Hậu điều kiện** | Kho tài liệu tham khảo bổ trợ của học phần sẵn sàng hỗ trợ biên soạn và đối chiếu ngữ cảnh khi chấm bài. |

#### UC_I_10 – Nhập hàng loạt câu hỏi và Duyệt bản nháp

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_10 – Nhập hàng loạt câu hỏi và Duyệt bản nháp |
| **Tác nhân chính** | Giảng viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên mở chức năng "Nhập ngân hàng câu hỏi" và tải lên tệp Word/Excel chứa danh sách câu hỏi.<br/>2. Hệ thống gửi tệp sang AI Service để bóc tách từng câu hỏi (và tùy chọn khởi tạo bản nháp đáp án tham chiếu/Rubric thang 10.0 ở trạng thái nháp).<br/>3. Hệ thống hiển thị danh sách bản nháp để giảng viên kiểm tra, chỉnh sửa nội dung chuyên môn và loại bỏ mục không phù hợp.<br/>4. Giảng viên nhấn "Phê duyệt & Lưu vào học phần".<br/>5. Hệ thống xác thực từng mục và lưu hàng loạt câu hỏi cùng Rubric hợp lệ vào CSDL. |
| **Luồng thay thế / Luồng lỗi** | **2a. Tệp sai cấu trúc hoặc không trích xuất được câu hỏi nào:** Hệ thống thông báo lỗi định dạng tệp và cung cấp tệp mẫu tải về.<br/>**5a. Một số mục bản nháp có Rubric chưa đủ tổng điểm hợp lệ:** Hệ thống đánh dấu đỏ các mục đó để giảng viên chỉnh sửa trước khi lưu. |
| **Hậu điều kiện** | Bộ câu hỏi đã qua kiểm duyệt của giảng viên (Human-in-the-loop) được lưu chính thức vào học phần. |

#### UC_I_11 – Thiết lập Chỉ dẫn chấm điểm (Rubric)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_11 – Thiết lập Chỉ dẫn chấm điểm (Rubric) |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập.<br/>2. Câu hỏi đã được tạo trong học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên mở trình soạn thảo Rubric của câu hỏi.<br/>2. Giảng viên nhập Chỉ dẫn chấm điểm tổng quát (`grading_instructions`) hướng dẫn cách chấm ngữ nghĩa và xử lý thuật ngữ chuyên ngành.<br/>3. Giảng viên thêm lần lượt các tiêu chí chấm điểm (`TieuChiRubric`): Thứ tự, Tên tiêu chí, Mô tả yêu cầu đạt điểm, Điểm tối đa (`max_score`).<br/>4. Hệ thống tự động cộng dồn tổng điểm `total_score` theo thời gian thực.<br/>5. Giảng viên nhấn "Lưu Rubric".<br/>6. Hệ thống xác thực quy tắc BR-03 và lưu `PhienBanRubric` cùng các `TieuChiRubric`. |
| **Luồng thay thế / Luồng lỗi** | **6a. Danh sách tiêu chí rỗng, có tiêu chí `max_score <= 0` hoặc tổng điểm không hợp lệ:** Hệ thống chặn lưu và hiển thị cảnh báo chi tiết (quay lại bước 3). |
| **Hậu điều kiện** | Phiên bản Rubric hợp lệ được gắn với phiên bản câu hỏi, cho phép sinh viên bắt đầu luyện tập. |

#### UC_I_12 – Cập nhật Rubric theo phiên bản và Kiểm tra tổng điểm

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_12 – Cập nhật Rubric theo phiên bản và Kiểm tra tổng điểm |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và câu hỏi đã có ít nhất một phiên bản Rubric. |
| **Luồng sự kiện chính** | 1. Giảng viên mở Rubric hiện hành của câu hỏi và chỉnh sửa chỉ dẫn chung hoặc thêm/sửa/xóa tiêu chí.<br/>2. Giảng viên nhấn "Lưu thay đổi".<br/>3. Hệ thống xác thực ràng buộc tổng điểm và tính hợp lệ tiêu chí (BR-03).<br/>4. Hệ thống kiểm tra phiên bản Rubric cũ đã có phiên luyện tập tham chiếu chưa: nếu đã có, tự động tạo `PhienBanRubric` mới (`version_no + 1`) bất biến; nếu chưa, cập nhật phiên bản hiện tại.<br/>5. Hệ thống thông báo lưu phiên bản Rubric thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Tổng điểm hoặc điểm từng tiêu chí không hợp lệ:** Hệ thống báo lỗi và yêu cầu hiệu chỉnh (quay lại bước 1). |
| **Hậu điều kiện** | Phiên bản Rubric mới có hiệu lực cho các phiên tiếp theo trong khi mọi phiên cũ vẫn giữ nguyên thang chấm cũ (BR-02). |

#### UC_I_13 – Xem trước cấu trúc chấm điểm gửi AI

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_13 – Xem trước cấu trúc chấm điểm gửi AI |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đang mở trình soạn thảo câu hỏi hoặc Rubric. |
| **Luồng sự kiện chính** | 1. Giảng viên nhấn nút "Xem trước gói gửi AI".<br/>2. Hệ thống tổng hợp bản xem trước có cấu trúc gồm: Đề bài, Đáp án tham chiếu, Chỉ dẫn chấm điểm tổng quát và Bảng tiêu chí kèm trọng số điểm.<br/>3. Giảng viên rà soát tính rõ ràng, đầy đủ của các tiêu chí để tránh mơ hồ khi LLM chấm điểm. |
| **Luồng thay thế / Luồng lỗi** | **2a. Rubric chưa có tiêu chí nào:** Hệ thống hiển thị thông báo nhắc giảng viên bổ sung tiêu chí trước khi xem trước. |
| **Hậu điều kiện** | Giảng viên kiểm chứng được chất lượng cấu trúc đầu vào gửi cho AI. |

#### UC_I_14 – Xem danh sách phiên luyện tập của học phần

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_14 – Xem danh sách phiên luyện tập của học phần |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và đang phụ trách học phần tương ứng. |
| **Luồng sự kiện chính** | 1. Giảng viên truy cập mục "Theo dõi luyện tập / Chấm đối chiếu" của học phần.<br/>2. Hệ thống hiển thị danh sách các phiên luyện tập hợp lệ trong học phần kèm thông tin câu hỏi, thời điểm, trạng thái, điểm AI, trạng thái đã chấm đối chiếu và cờ `needs_human_review`.<br/>3. Giảng viên lọc theo câu hỏi, trạng thái đối chiếu hoặc ưu tiên các phiên có cờ cần rà soát. |
| **Luồng thay thế / Luồng lỗi** | **2a. Học phần chưa có phiên luyện tập nào:** Hệ thống hiển thị *"Chưa có phiên luyện tập nào trong học phần này"*. |
| **Hậu điều kiện** | Giảng viên nắm bắt được danh sách bài làm và hàng đợi cần chấm đối chiếu. |

#### UC_I_15 – Xem chi tiết bài làm của sinh viên

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_15 – Xem chi tiết bài làm của sinh viên |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn một phiên luyện tập thuộc học phần mình phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên nhấn chọn một phiên trong danh sách.<br/>2. Hệ thống tải câu hỏi (đúng phiên bản), đáp án mẫu, `PhienBanRubric`, Transcript gốc (STT), Transcript đã xác nhận, kết quả AI chi tiết và trình phát tệp âm thanh (nếu còn lưu trữ).<br/>3. Nếu chế độ chấm mù (Blind Review) đang bật và giảng viên chưa chấm phiên này, hệ thống tạm ẩn phần điểm và nhận xét của AI. |
| **Luồng thay thế / Luồng lỗi** | **1a. Giảng viên truy cập phiên thuộc học phần không được phân công:** Backend trả `403 Forbidden` (BR-11). |
| **Hậu điều kiện** | Giảng viên xem được đầy đủ bằng chứng bài làm để nhận xét hoặc chấm đối chiếu. |

#### UC_I_16 – Chấm điểm đối chiếu độc lập (Blind Review) và Gắn nhận xét

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_16 – Chấm điểm đối chiếu độc lập (Blind Review) và Gắn nhận xét |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã mở chi tiết một phiên luyện tập ở trạng thái `completed` thuộc học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên kích hoạt chế độ "Ẩn điểm AI (Blind Review)" (mặc định bật khi chấm mẫu NCKH).<br/>2. Giảng viên nghe lại audio / đọc `transcriptDaXacNhan` và đối chiếu với Đáp án mẫu.<br/>3. Giảng viên nhập điểm cho từng tiêu chí đúng theo `PhienBanRubric` của phiên và nhập nhận xét chuyên môn.<br/>4. Giảng viên nhấn "Lưu kết quả chấm đối chiếu".<br/>5. Hệ thống xác thực `0 <= diemGiangVien <= diemToiDa` từng tiêu chí, tính tổng điểm giảng viên, lưu vào `DanhGiaDoiChieu` và `DiemTieuChiGiangVien`.<br/>6. Hệ thống mở hiển thị điểm AI song song với điểm giảng viên và độ lệch tuyệt đối của phiên. |
| **Luồng thay thế / Luồng lỗi** | **5a. Điểm nhập vượt quá `diemToiDa` hoặc âm:** Hệ thống báo lỗi tại tiêu chí tương ứng và yêu cầu nhập lại (quay lại bước 3). |
| **Hậu điều kiện** | Bản ghi chấm đối chiếu độc lập của giảng viên được lưu vào CSDL phục vụ tính chỉ số MAE. |

#### UC_I_17 – Xem thống kê đối soát AI – Giảng viên (MAE)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_17 – Xem thống kê đối soát AI – Giảng viên (MAE) |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và học phần phụ trách có các phiên đã được chấm đối chiếu. |
| **Luồng sự kiện chính** | 1. Giảng viên truy cập trang "Phân tích đối soát NCKH" của học phần.<br/>2. Giảng viên chọn bộ lọc theo câu hỏi, phiên bản mô hình LLM hoặc phiên bản Prompt.<br/>3. Hệ thống tính toán và hiển thị: Số lượng mẫu đối chiếu (N), Độ lệch trung bình tuyệt đối (**MAE**) của tổng điểm, **MAE** từng tiêu chí Rubric, sai lệch lớn nhất và danh sách các phiên có chênh lệch vượt ngưỡng (ví dụ > 2.0 điểm) để giảng viên mở xem nguyên nhân. |
| **Luồng thay thế / Luồng lỗi** | **3a. Chưa có phiên nào được chấm đối chiếu:** Hệ thống hiển thị *"Cần chấm đối chiếu ít nhất một phiên mẫu để tính toán chỉ số MAE"*. |
| **Hậu điều kiện** | Giảng viên có đầy đủ số liệu định lượng về độ tương đồng giữa AI và người chấm. |

#### UC_I_18 – Thử nghiệm đánh giá lại theo phiên bản Prompt / Model mới

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_18 – Thử nghiệm đánh giá lại theo phiên bản Prompt / Model mới |
| **Tác nhân chính** | Giảng viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và có tập phiên mẫu đã xác nhận Transcript.<br/>2. AI Service đang hoạt động và có nhiều phiên bản Prompt/Model khả dụng. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn một hoặc nhiều phiên mẫu đã chấm đối chiếu tại trang Phân tích đối soát.<br/>2. Giảng viên chọn `prompt_version` hoặc `model_version` mới muốn thử nghiệm và nhấn "Chạy đánh giá lại".<br/>3. Hệ thống gửi lại các `transcriptDaXacNhan` kèm đúng `PhienBanCauHoi` và `PhienBanRubric` cũ sang AI Service.<br/>4. Backend kiểm chứng JSON trả về và lưu thành các bản ghi `LuotDanhGiaAI` mới (không ghi đè lượt chạy cũ theo BR-08).<br/>5. Hệ thống hiển thị bảng so sánh MAE giữa cấu hình cũ và cấu hình mới. |
| **Luồng thay thế / Luồng lỗi** | **3a. Một số phiên gặp lỗi timeout hoặc quá hạn mức API:** Hệ thống ghi nhận lỗi riêng cho từng phiên bị lỗi và vẫn hiển thị kết quả của các phiên thành công. |
| **Hậu điều kiện** | Các lượt đánh giá thử nghiệm mới được lưu song song giúp đánh giá khoa học hiệu quả của hướng dẫn viết Prompt. |

#### UC_I_19 – Đồng bộ giáo trình từ Google Drive và OCR tài liệu scan

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_19 – Đồng bộ giáo trình từ Google Drive và OCR tài liệu scan |
| **Tác nhân chính** | Giảng viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn một học phần phụ trách.<br/>2. AI Service đang hoạt động và có gói dữ liệu Tesseract OCR (`vie`, `eng`). |
| **Luồng sự kiện chính** | 1. Tại mục Tài liệu giáo trình của học phần, giảng viên chọn tệp tải lên từ Google Drive (`/api/drive/upload`) hoặc tệp PDF scan cục bộ.<br/>2. Backend chuyển tiếp tệp sang AI Service (`/ai/rag/upload`).<br/>3. Nếu phát hiện trang PDF không có lớp văn bản gốc (PDF scan/ảnh), AI Service tự động chạy OCR tiếng Việt/tiếng Anh để trích xuất văn bản.<br/>4. AI Service tách đoạn (chunking), lập chỉ mục Hybrid RAG (ChromaDB + BM25) và trả kết quả tổng số chunk về cho giảng viên xem trước. |
| **Luồng thay thế / Luồng lỗi** | **3a. Ảnh scan quá mờ không nhận dạng được chữ hoặc tệp hỏng:** Hệ thống thông báo lỗi rõ ràng và không đưa đoạn rỗng vào chỉ mục. |
| **Hậu điều kiện** | Tài liệu giáo trình (kể cả bản scan) được đồng bộ và lập chỉ mục thành công vào kho tri thức của học phần. |

#### UC_I_20 – Phân tích lỗ hổng kiến thức lớp học (Learning Gap Analytics)

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_20 – Phân tích lỗ hổng kiến thức lớp học (Learning Gap Analytics) |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và học phần phụ trách đã có các phiên luyện tập hoàn tất. |
| **Luồng sự kiện chính** | 1. Giảng viên truy cập màn hình "Phân tích học tập" (`/instructor/analytics`) và chọn học phần muốn phân tích.<br/>2. Hệ thống tổng hợp điểm hiệu lực (ưu tiên điểm giảng viên chốt nếu đã hậu kiểm, ngược lại lấy điểm AI) cùng chi tiết từng tiêu chí và danh sách ý thiếu của mọi phiên.<br/>3. Hệ thống hiển thị: điểm trung bình lớp, tỷ lệ đạt, bảng **Câu hỏi yếu nhất**, bảng **Tiêu chí Rubric đạt thấp**, bảng **Chủ đề yếu**, **Top ý thiếu phổ biến** và các nhận định sư phạm gợi ý trọng tâm cần ôn tập trên lớp. |
| **Luồng thay thế / Luồng lỗi** | **2a. Học phần chưa có dữ liệu phiên luyện tập:** Hệ thống hiển thị trạng thái trống kèm hướng dẫn mời sinh viên tham gia luyện tập. |
| **Hậu điều kiện** | Giảng viên nắm rõ điểm yếu phổ biến của sinh viên trong lớp để điều chỉnh nội dung giảng dạy. |

#### UC_I_21 – Sinh câu hỏi vấn đáp và bản nháp Rubric từ giáo trình RAG *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_21 – Sinh câu hỏi vấn đáp và bản nháp Rubric từ giáo trình RAG |
| **Tác nhân chính** | Giảng viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Học phần phụ trách đã có ít nhất một tài liệu giáo trình được lập chỉ mục trong kho Hybrid RAG. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn chức năng "Sinh câu hỏi từ giáo trình", chọn tài liệu/chủ đề, số lượng câu và mức độ khó mong muốn.<br/>2. AI Service truy xuất các đoạn kiến thức trọng tâm qua Hybrid RAG và gọi LLM đề xuất câu hỏi vấn đáp, đáp án tham chiếu, Rubric thang 10.0 kèm đoạn trích dẫn nguồn ở trạng thái bản nháp (`ai_draft`).<br/>3. Hệ thống hiển thị danh sách bản nháp để giảng viên kiểm tra, loại bỏ đoạn nhiễu, hiệu đính chuyên môn và nhấn "Phê duyệt lưu chính thức" (BR-19). |
| **Luồng thay thế / Luồng lỗi** | **2a. Chủ đề không tìm thấy ngữ cảnh đủ rõ trong giáo trình:** Hệ thống cảnh báo và yêu cầu giảng viên chọn chủ đề khác hoặc tải thêm giáo trình. |
| **Hậu điều kiện** | Bộ câu hỏi và Rubric đã qua kiểm duyệt của giảng viên được lưu vào ngân hàng câu hỏi, tiết kiệm đáng kể thời gian biên soạn. |

#### UC_I_22 – Quản lý từ điển thuật ngữ chuyên ngành học phần *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_22 – Quản lý từ điển thuật ngữ chuyên ngành học phần |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên mở mục "Từ điển thuật ngữ chuyên ngành" của học phần.<br/>2. Giảng viên thêm, sửa hoặc xóa các mục thuật ngữ gồm: Thuật ngữ chuẩn (ví dụ: `Normalization`, `Primary Key`, `Deadlock`), các cách đọc phiên âm dễ bị nhận dạng nhầm và mô tả ngắn.<br/>3. Hệ thống lưu danh sách `TuDienThuatNgu` gắn với học phần.<br/>4. Khi sinh viên luyện tập học phần đó, hệ thống tự động nạp danh sách thuật ngữ vào prompt ngữ cảnh của bước STT và bước hiệu đính chính tả AI (UC_S_17). |
| **Luồng thay thế / Luồng lỗi** | **2a. Thuật ngữ bị trùng lặp trong cùng học phần:** Hệ thống cảnh báo và yêu cầu cập nhật mục hiện có. |
| **Hậu điều kiện** | Bộ từ điển thuật ngữ giúp nâng cao độ chính xác nhận dạng tiếng nói chuyên ngành CNTT và giảm WER. |

#### UC_I_23 – Giao bài tập ôn luyện có thời hạn (Practice Assignment) *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_23 – Giao bài tập ôn luyện có thời hạn (Practice Assignment) |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập, có học phần phụ trách chứa câu hỏi đang mở và có sinh viên ghi danh. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn mục "Giao bài ôn luyện" trong học phần phụ trách.<br/>2. Giảng viên nhập tiêu đề nhiệm vụ, chọn danh sách câu hỏi, thiết lập số lần làm tối thiểu và hạn hoàn thành (`deadline`).<br/>3. Hệ thống lưu nhiệm vụ và hiển thị thông báo trên bảng điều khiển của sinh viên thuộc học phần.<br/>4. Giảng viên theo dõi bảng tiến độ gồm danh sách sinh viên đã hoàn thành, đang thực hiện hoặc chưa làm. |
| **Luồng thay thế / Luồng lỗi** | **2a. Thời hạn không hợp lệ (nhỏ hơn thời điểm hiện tại) hoặc chưa chọn câu hỏi:** Hệ thống báo lỗi và yêu cầu điều chỉnh. |
| **Hậu điều kiện** | Nhiệm vụ ôn luyện được giao tới đúng lớp học phần và hỗ trợ giảng viên giám sát mức độ chuyên cần. |

#### UC_I_24 – Xuất bộ đề vấn đáp và Báo cáo lỗ hổng kiến thức lớp học *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_I_24 – Xuất bộ đề vấn đáp và Báo cáo lỗ hổng kiến thức lớp học |
| **Tác nhân chính** | Giảng viên |
| **Tiền điều kiện** | 1. Giảng viên đã đăng nhập và chọn học phần phụ trách. |
| **Luồng sự kiện chính** | 1. Giảng viên chọn "Xuất bộ đề" tại Ngân hàng câu hỏi hoặc "Xuất báo cáo lớp" tại màn hình Phân tích lỗ hổng kiến thức.<br/>2. Giảng viên chọn định dạng kết xuất (Word / PDF / Excel) và tùy chọn kèm/ẩn Đáp án tham chiếu & Rubric.<br/>3. Hệ thống tổng hợp dữ liệu đúng theo quyền học phần phụ trách và trả về tệp tải xuống cho giảng viên. |
| **Luồng thay thế / Luồng lỗi** | **2a. Học phần chưa có câu hỏi hoặc chưa có dữ liệu luyện tập:** Hệ thống thông báo không có dữ liệu để kết xuất. |
| **Hậu điều kiện** | Giảng viên có tài liệu chuẩn hóa phục vụ tổ chức thi vấn đáp thực tế hoặc giảng dạy bổ trợ trên lớp. |

---

### 3.3 Đặc tả chi tiết các Use Case cho tác nhân Quản trị viên (Admin)

#### UC_A_01 – Đăng nhập tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_01 – Đăng nhập tài khoản |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã được cấp tài khoản có vai trò `admin`.<br/>2. Quản trị viên chưa đăng nhập. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập trang Đăng nhập.<br/>2. Quản trị viên nhập email và mật khẩu quản trị.<br/>3. Hệ thống xác thực mật khẩu băm (BCrypt), kiểm tra trạng thái `HOAT_DONG` và vai trò `admin`.<br/>4. Hệ thống cấp JWT và điều hướng tới Trang quản trị hệ thống. |
| **Luồng thay thế / Luồng lỗi** | **3a. Sai thông tin đăng nhập:** Hệ thống trả `401 Unauthorized` và báo *"Email hoặc mật khẩu không đúng"*; tạm khóa 30 giây nếu sai 5 lần liên tiếp (BR-15).<br/>**3b. Tài khoản bị khóa:** Hệ thống từ chối truy cập và thông báo *"Tài khoản đã bị khóa"*. |
| **Hậu điều kiện** | Quản trị viên được xác thực và vào được giao diện quản trị hệ thống. |

#### UC_A_02 – Xem danh sách tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_02 – Xem danh sách tài khoản |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Quản lý tài khoản".<br/>2. Hệ thống tải danh sách tài khoản kèm họ tên, email, mã sinh viên/khoa, danh sách vai trò và trạng thái (`HOAT_DONG` / `BI_KHOA`).<br/>3. Hệ thống hiển thị thanh tìm kiếm/lọc theo vai trò, trạng thái cùng các nút thao tác: Phân quyền, Khóa (nếu đang mở) hoặc Mở khóa (nếu đang khóa). |
| **Luồng thay thế / Luồng lỗi** | **2a. Không có tài khoản nào khớp từ khóa tìm kiếm:** Hệ thống hiển thị *"Không tìm thấy tài khoản phù hợp"*. |
| **Hậu điều kiện** | Danh sách tài khoản toàn hệ thống được hiển thị rõ ràng cho quản trị viên. |

#### UC_A_03 – Tạo tài khoản mới

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_03 – Tạo tài khoản mới |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Tại mục Quản lý tài khoản, quản trị viên nhấn "Tạo tài khoản mới".<br/>2. Hệ thống hiển thị biểu mẫu: Họ tên, Email, Mật khẩu ban đầu, Khoa/Mã sinh viên và Vai trò (`admin`/`instructor`/`student`).<br/>3. Quản trị viên nhập thông tin và nhấn "Xác nhận".<br/>4. Hệ thống kiểm tra email duy nhất và dữ liệu hợp lệ.<br/>5. Hệ thống băm mật khẩu, lưu tài khoản mới với trạng thái `HOAT_DONG` và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Email đã tồn tại hoặc mật khẩu < 8 ký tự:** Hệ thống hiển thị thông báo lỗi cụ thể và giữ nguyên biểu mẫu để nhập lại (quay lại bước 3). |
| **Hậu điều kiện** | Tài khoản mới được tạo và hiển thị trong danh sách tài khoản hệ thống. |

#### UC_A_04 – Phân quyền người dùng

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_04 – Phân quyền người dùng |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập.<br/>2. Tài khoản cần phân quyền đang tồn tại trong hệ thống. |
| **Luồng sự kiện chính** | 1. Quản trị viên chọn một tài khoản trong danh sách và nhấn "Phân quyền".<br/>2. Hệ thống hiển thị danh sách vai trò hiện tại của tài khoản.<br/>3. Quản trị viên chọn tập vai trò mới (`admin`, `instructor`, `student`) và nhấn "Lưu".<br/>4. Hệ thống kiểm tra hợp lệ (tối thiểu 01 vai trò và không tự tước quyền `admin` duy nhất của chính mình).<br/>5. Hệ thống cập nhật bảng `user_roles` và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Không chọn vai trò nào hoặc cố gỡ quyền quản trị cuối cùng:** Hệ thống chặn lưu và hiển thị cảnh báo hợp lý. |
| **Hậu điều kiện** | Vai trò mới của người dùng được lưu và thực thi bởi Backend ở các yêu cầu tiếp theo. |

#### UC_A_05 – Khóa tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_05 – Khóa tài khoản |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập.<br/>2. Tài khoản mục tiêu đang ở trạng thái `HOAT_DONG`. |
| **Luồng sự kiện chính** | 1. Quản trị viên tìm kiếm tài khoản cần khóa và nhấn nút "Khóa".<br/>2. Hệ thống kiểm tra tài khoản không phải tài khoản quản trị đang đăng nhập.<br/>3. Hệ thống hiển thị hộp thoại xác nhận khóa tài khoản.<br/>4. Quản trị viên nhấn "Xác nhận".<br/>5. Hệ thống cập nhật trạng thái thành `BI_KHOA` (bảo toàn toàn bộ lịch sử luyện tập/nghiên cứu theo BR-12) và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **2a. Quản trị viên cố khóa chính mình:** Hệ thống báo lỗi *"Không thể tự khóa tài khoản quản trị hiện tại"*.<br/>**4a. Quản trị viên nhấn "Hủy":** Đóng hộp thoại, không thay đổi trạng thái tài khoản. |
| **Hậu điều kiện** | Tài khoản bị khóa không thể đăng nhập nhưng dữ liệu lịch sử vẫn toàn vẹn. |

#### UC_A_06 – Mở khóa tài khoản

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_06 – Mở khóa tài khoản |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập.<br/>2. Tài khoản mục tiêu đang ở trạng thái `BI_KHOA`. |
| **Luồng sự kiện chính** | 1. Quản trị viên tìm kiếm tài khoản đang bị khóa và nhấn nút "Mở khóa".<br/>2. Hệ thống hiển thị hộp thoại xác nhận.<br/>3. Quản trị viên nhấn "Xác nhận".<br/>4. Hệ thống cập nhật trạng thái tài khoản sang `HOAT_DONG` và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Quản trị viên nhấn "Hủy":** Giữ nguyên trạng thái `BI_KHOA`. |
| **Hậu điều kiện** | Người dùng sở hữu tài khoản được phép đăng nhập trở lại vào hệ thống. |

#### UC_A_07 – Chỉnh sửa thông tin cá nhân quản trị viên

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_07 – Chỉnh sửa thông tin cá nhân quản trị viên |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên chọn mục "Hồ sơ cá nhân".<br/>2. Hệ thống hiển thị thông tin tài khoản của chính quản trị viên.<br/>3. Quản trị viên chỉnh sửa họ tên, ảnh đại diện hoặc đổi mật khẩu và nhấn "Lưu".<br/>4. Hệ thống kiểm tra hợp lệ, lưu cập nhật vào CSDL và thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Thông tin không hợp lệ hoặc mật khẩu cũ không khớp:** Hệ thống báo lỗi và yêu cầu nhập lại (quay lại bước 3). |
| **Hậu điều kiện** | Thông tin cá nhân của quản trị viên được cập nhật (đảm bảo BR-15 không sửa thông tin cá nhân người khác). |

#### UC_A_08 – Xem danh sách toàn bộ học phần

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_08 – Xem danh sách toàn bộ học phần |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Quản trị học phần".<br/>2. Hệ thống tải danh sách toàn bộ học phần (bao gồm cả học phần đang mở và đã đóng).<br/>3. Hệ thống hiển thị mã học phần, tên học phần, học kỳ, khoa/bộ môn, giảng viên phụ trách, số lượng câu hỏi, số sinh viên ghi danh và trạng thái. |
| **Luồng thay thế / Luồng lỗi** | **2a. Hệ thống chưa có học phần nào:** Hiển thị thông báo *"Chưa có học phần nào trong hệ thống"* kèm nút "Tạo học phần mới". |
| **Hậu điều kiện** | Toàn bộ danh mục học phần được hiển thị cho quản trị viên quản lý. |

#### UC_A_09 – Tạo / Chỉnh sửa học phần và Phân công giảng viên

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_09 – Tạo / Chỉnh sửa học phần và Phân công giảng viên |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Tại mục Quản trị học phần, quản trị viên chọn "Tạo học phần" hoặc "Chỉnh sửa" một học phần hiện có.<br/>2. Hệ thống hiển thị form nhập mã học phần, tên, mô tả, học kỳ, khoa/bộ môn và danh sách chọn giảng viên phụ trách (`instructor`).<br/>3. Quản trị viên điền/cập nhật thông tin và nhấn "Lưu".<br/>4. Hệ thống kiểm tra hợp lệ, cập nhật bảng `courses` và `course_instructors`, sau đó thông báo thành công. |
| **Luồng thay thế / Luồng lỗi** | **4a. Mã học phần trùng lặp hoặc thiếu trường bắt buộc:** Hệ thống báo lỗi chi tiết và yêu cầu chỉnh sửa lại (quay lại bước 3). |
| **Hậu điều kiện** | Thông tin học phần và danh sách giảng viên phụ trách được cập nhật chính xác. |

#### UC_A_10 – Đóng / Ẩn học phần

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_10 – Đóng / Ẩn học phần |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập và học phần mục tiêu đang tồn tại. |
| **Luồng sự kiện chính** | 1. Quản trị viên tìm kiếm học phần cần đóng và nhấn "Đóng học phần".<br/>2. Hệ thống hiển thị hộp thoại xác nhận (nhấn mạnh cơ chế khóa mềm không xóa lịch sử).<br/>3. Quản trị viên xác nhận.<br/>4. Hệ thống cập nhật `is_active = false` và thông báo đóng học phần thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Quản trị viên chọn "Hủy":** Giữ nguyên trạng thái học phần. |
| **Hậu điều kiện** | Học phần ngừng nhận phiên luyện tập mới nhưng toàn bộ dữ liệu cũ vẫn đọc được. |

#### UC_A_11 – Kiểm tra trạng thái AI Service

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_11 – Kiểm tra trạng thái AI Service |
| **Tác nhân chính** | Quản trị viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập vào Bảng điều khiển quản trị. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập trang "Giám sát AI Service" hoặc nhấn nút "Kiểm tra lại trạng thái".<br/>2. Spring Boot Backend gửi yêu cầu nội bộ `GET /health` sang FastAPI AI Service.<br/>3. Hệ thống hiển thị trạng thái kết nối (Online/Offline), phiên bản AI Service, provider STT mặc định, mô hình LLM hiện hành, trạng thái cấu hình biến môi trường API Key (ẩn hoàn toàn giá trị khóa thật) và số lượng tài liệu/chunks trong kho giáo trình RAG. |
| **Luồng thay thế / Luồng lỗi** | **2a. FastAPI AI Service không phản hồi hoặc quá timeout:** Hệ thống hiển thị cảnh báo đỏ *"AI Service đang ngoại tuyến (Offline)"* kèm mã lỗi kỹ thuật để khắc phục. |
| **Hậu điều kiện** | Quản trị viên nắm rõ tình trạng sẵn sàng của toàn bộ pipeline AI. |

#### UC_A_12 – Cấu hình mô hình LLM và Phiên bản Prompt mặc định

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_12 – Cấu hình mô hình LLM và Phiên bản Prompt mặc định |
| **Tác nhân chính** | Quản trị viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập.<br/>2. AI Service đang hoạt động (Online). |
| **Luồng sự kiện chính** | 1. Trên màn hình Giám sát AI Service, quản trị viên chọn mô hình LLM mới từ danh sách khả dụng (hoặc nhập mã model hợp lệ) và chọn `prompt_version` mặc định.<br/>2. Quản trị viên nhấn "Áp dụng mô hình".<br/>3. Backend gửi yêu cầu cấu hình sang AI Service và ghi nhận nhật ký thay đổi (người thực hiện, thời điểm, cấu hình cũ/mới).<br/>4. Hệ thống thông báo cập nhật cấu hình AI thành công. |
| **Luồng thay thế / Luồng lỗi** | **3a. Tên model rỗng, không được hỗ trợ hoặc AI Service từ chối cấu hình:** Hệ thống báo lỗi và giữ nguyên cấu hình đang chạy ổn định trước đó. |
| **Hậu điều kiện** | Các phiên chấm điểm mới sử dụng mô hình LLM và `prompt_version` mới; các phiên cũ vẫn giữ nguyên metadata cấu hình cũ. |

#### UC_A_13 – Xem thống kê tổng quan hệ thống

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_13 – Xem thống kê tổng quan hệ thống |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập trang "Báo cáo vận hành".<br/>2. Hệ thống truy vấn CSDL tổng hợp: Tổng số tài khoản đang hoạt động phân theo vai trò, Tổng số học phần, Tổng số phiên luyện tập theo trạng thái (hoàn tất, lỗi STT, lỗi chấm điểm) và Tỷ lệ sinh viên đã cấp đồng thuận nghiên cứu. |
| **Luồng thay thế / Luồng lỗi** | **2a. Hệ thống chưa có dữ liệu phiên luyện tập:** Hiển thị các chỉ số ở giá trị `0` kèm thông báo *"Chưa có dữ liệu phiên luyện tập"*. |
| **Hậu điều kiện** | Các chỉ số tổng quan vận hành được hiển thị chính xác. |

#### UC_A_14 – Xem biểu đồ hoạt động theo mốc thời gian

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_14 – Xem biểu đồ hoạt động theo mốc thời gian |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đang ở trang Báo cáo vận hành. |
| **Luồng sự kiện chính** | 1. Quản trị viên chọn khoảng thời gian lọc (theo tháng/năm hoặc đợt Pilot Test cụ thể) và nhấn "Áp dụng".<br/>2. Hệ thống kiểm tra khoảng thời gian hợp lệ (`từ ngày <= đến ngày`).<br/>3. Hệ thống tổng hợp và hiển thị biểu đồ cột/đường thể hiện số lượt luyện tập, độ trễ xử lý trung bình của STT/LLM và số tài khoản hoạt động theo chuỗi thời gian. |
| **Luồng thay thế / Luồng lỗi** | **2a. Khoảng thời gian không hợp lệ:** Hệ thống báo *"Khoảng thời gian không hợp lệ, vui lòng chọn lại"*.<br/>**3a. Không có bản ghi trong khoảng đã chọn:** Hiển thị biểu đồ trống kèm thông báo *"Không có dữ liệu trong khoảng thời gian này"*. |
| **Hậu điều kiện** | Biểu đồ thống kê hoạt động theo mốc thời gian được trực quan hóa rõ ràng. |

#### UC_A_15 – Xuất báo cáo thống kê và Dữ liệu nghiên cứu khử định danh

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_15 – Xuất báo cáo thống kê và Dữ liệu nghiên cứu khử định danh |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập và đang ở trang Báo cáo & Dữ liệu NCKH. |
| **Luồng sự kiện chính** | 1. Quản trị viên chọn loại tệp cần xuất ("Báo cáo vận hành PDF/Excel" hoặc "Tập dữ liệu nghiên cứu khử định danh CSV/JSON") và khoảng thời gian / học phần.<br/>2. Quản trị viên xác nhận xuất dữ liệu.<br/>3. Đối với dữ liệu nghiên cứu, hệ thống chỉ lọc các phiên thuộc tài khoản có `DongThuanNghienCuu = GRANTED`, loại bỏ toàn bộ PII (họ tên, email, mã sinh viên) và ánh xạ sang mã giả danh `participant_code` (BR-13).<br/>4. Hệ thống tổng hợp tệp gồm: mã giả danh, câu hỏi/Rubric version, `raw_transcript`, `transcript_text`, điểm AI từng tiêu chí, điểm giảng viên đối chiếu, metadata model/prompt và trả tệp tải về. |
| **Luồng thay thế / Luồng lỗi** | **3a. Không có phiên nào có đồng thuận nghiên cứu hợp lệ trong bộ lọc:** Hệ thống thông báo *"Không có dữ liệu hợp lệ được phép xuất nghiên cứu"*. |
| **Hậu điều kiện** | Tệp báo cáo hoặc tập dữ liệu nghiên cứu sạch, tuân thủ đạo đức NCKH được tải về thành công. |

#### UC_A_16 – Phát thông báo hệ thống và Tiếp nhận phản ánh lỗi vận hành

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_16 – Phát thông báo hệ thống và Tiếp nhận phản ánh lỗi vận hành |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Hỗ trợ vận hành & Thông báo".<br/>2. Hệ thống hiển thị danh sách cảnh báo vận hành (trạng thái sao lưu CSDL, cảnh báo lỗi API AI) và các phản ánh lỗi do sinh viên/giảng viên gửi lên.<br/>3. Quản trị viên chọn một yêu cầu hỗ trợ để nhập nội dung phản hồi và đánh dấu "Đã xử lý", hoặc chọn "Phát thông báo tổng" (ví dụ: thông báo lịch bảo trì / lịch Pilot Test), nhập tiêu đề, nội dung và gửi đến toàn bộ tài khoản đang hoạt động. |
| **Luồng thay thế / Luồng lỗi** | **3a. Tiêu đề hoặc nội dung thông báo/phản hồi bị bỏ trống:** Hệ thống báo lỗi *"Vui lòng nhập đầy đủ tiêu đề và nội dung"* và giữ nguyên form. |
| **Hậu điều kiện** | Phản hồi hỗ trợ được cập nhật trạng thái hoặc thông báo diện rộng được gửi thành công tới người dùng. |

#### UC_A_17 – Quản lý đa khóa API AI và Hạn mức sử dụng

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_17 – Quản lý đa khóa API AI và Hạn mức sử dụng |
| **Tác nhân chính** | Quản trị viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập vào Bảng điều khiển quản trị.<br/>2. AI Service đã được cấu hình các biến môi trường khóa API (`GEMINI_API_KEYS`, `GROQ_API_KEY`). |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Giám sát AI Service".<br/>2. Hệ thống truy vấn AI Service hiển thị số lượng khóa API đã nạp (`gemini_keys_count`), trạng thái hoạt động/nghỉ chờ (Cooldown) của vòng xoay Round-Robin và thống kê số lượt gọi STT/LLM.<br/>3. Khi một khóa chạm giới hạn tốc độ (`429 / RESOURCE_EXHAUSTED`), AI Service tự động đưa khóa đó vào Cooldown (60 giây) và chuyển sang khóa dự phòng tiếp theo (BR-20). |
| **Luồng thay thế / Luồng lỗi** | **3a. Toàn bộ các khóa đều hết hạn mức hoặc sai khóa xác thực:** Hệ thống hiển thị cảnh báo đỏ trên trang quản trị và ghi nhận mã lỗi cụ thể để quản trị viên cập nhật tệp `.env`. |
| **Hậu điều kiện** | Hệ thống duy trì khả năng phục vụ liên tục trong giới hạn kinh phí đề tài mà không làm lộ giá trị khóa bí mật ra giao diện. |

#### UC_A_18 – Xem nhật ký kiểm toán hệ thống (Audit Log) *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_18 – Xem nhật ký kiểm toán hệ thống (Audit Log) |
| **Tác nhân chính** | Quản trị viên |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập thành công. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Nhật ký kiểm toán (Audit Log)".<br/>2. Hệ thống hiển thị danh sách bản ghi `NhatKyKiemToan` sắp xếp mới nhất trước gồm: Thời điểm, Tài khoản thực hiện, Loại hành động (Phân quyền, Khóa/Mở khóa, Đổi LLM Model, Đổi Prompt Version, Xuất dữ liệu NCKH) và Chi tiết thay đổi.<br/>3. Quản trị viên có thể lọc theo khoảng thời gian, loại hành động hoặc tài khoản thực hiện. |
| **Luồng thay thế / Luồng lỗi** | **2a. Không có bản ghi khớp bộ lọc:** Hệ thống hiển thị *"Không có nhật ký nào trong khoảng thời gian đã chọn"*. |
| **Hậu điều kiện** | Mọi tác động quản trị và thay đổi cấu hình thực nghiệm đều được truy vết minh bạch. |

#### UC_A_19 – Quản lý kho phiên bản Prompt (Prompt Repository) *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_19 – Quản lý kho phiên bản Prompt (Prompt Repository) |
| **Tác nhân chính** | Quản trị viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập và AI Service đang hoạt động. |
| **Luồng sự kiện chính** | 1. Quản trị viên mở mục "Kho phiên bản Prompt" trên giao diện quản trị.<br/>2. Hệ thống hiển thị danh sách `prompt_version` hiện có cho từng tác vụ (Chấm điểm Rubric, Hiệu đính thuật ngữ STT, Sinh gợi ý), trạng thái mặc định và mô tả thay đổi.<br/>3. Quản trị viên tạo phiên bản Prompt mới (không ghi đè bản cũ theo BR-21) hoặc chọn kích hoạt/khôi phục (rollback) một phiên bản đã lưu làm mặc định.<br/>4. Hệ thống cập nhật cấu hình sang AI Service và ghi nhận thao tác vào Audit Log. |
| **Luồng thay thế / Luồng lỗi** | **3a. Cú pháp biến placeholder trong Prompt thiếu trường bắt buộc:** Hệ thống cảnh báo và không cho phép kích hoạt. |
| **Hậu điều kiện** | Cấu hình Prompt được quản lý tập trung, dễ dàng đối chứng thực nghiệm và khôi phục an toàn khi cần. |

#### UC_A_20 – Giám sát hạn mức Token, Chi phí và Hiệu năng AI (AI Observability) *(Đề xuất mở rộng)*

| Thuộc tính | Nội dung |
|---|---|
| **Tên Use Case** | UC_A_20 – Giám sát hạn mức Token, Chi phí và Hiệu năng AI (AI Observability) |
| **Tác nhân chính** | Quản trị viên (phối hợp tác nhân phụ: Dịch vụ AI) |
| **Tiền điều kiện** | 1. Quản trị viên đã đăng nhập vào trang quản trị hệ thống. |
| **Luồng sự kiện chính** | 1. Quản trị viên truy cập mục "Giám sát hiệu năng & Hạn mức AI".<br/>2. Hệ thống tổng hợp dữ liệu từ nhật ký các lượt chạy STT/LLM để hiển thị: tổng số lượt gọi, lượng token tiêu thụ theo ngày/học phần, độ trễ xử lý trung bình (`processing_ms`) và tỷ lệ lỗi.<br/>3. Hệ thống hiển thị trạng thái từng khóa trong pool `GEMINI_API_KEYS` (đang hoạt động, đang cooldown hay hết hạn mức) dưới dạng ẩn giá trị khóa. |
| **Luồng thay thế / Luồng lỗi** | **2a. AI Service tạm thời không phản hồi:** Hệ thống vẫn hiển thị dữ liệu lịch sử đã lưu tại Backend kèm cảnh báo mất kết nối AI Service. |
| **Hậu điều kiện** | Quản trị viên chủ động kiểm soát kinh phí API AI, phát hiện sớm tắc nghẽn hiệu năng và điều phối tài nguyên trong đợt Pilot Test. |

---

## 4. YÊU CẦU PHI CHỨC NĂNG

*Bảng 4.1: Danh mục yêu cầu phi chức năng (NFR)*

| ID | Nhóm phân loại | Đặc tả yêu cầu | Chỉ số đo lường |
|---|---|---|---|
| **NFR-01** | Performance | Khi người dùng thực hiện thao tác CRUD nghiệp vụ thông thường (tải danh sách học phần, ngân hàng câu hỏi, lịch sử luyện tập), hệ thống SHALL phản hồi API trong vòng ≤ 500 ms ở phân vị p95 và tải trang giao diện dưới 2 giây. | API p95 ≤ 500 ms; Tải trang < 2 giây |
| **NFR-02** | Performance | Khi hệ thống xử lý chuyển đổi giọng nói tiếng Việt thành văn bản (STT) cho một câu trả lời có thời lượng 5–7 phút, hệ thống SHOULD hoàn tất trong vòng ≤ 45 giây. | STT ≤ 45 giây / bài nói 5–7 phút |
| **NFR-03** | Performance | Khi hệ thống thực hiện phân tích ngữ nghĩa và chấm điểm tự động bằng LLM kể từ lúc sinh viên xác nhận Transcript, hệ thống SHOULD hoàn tất và trả kết quả trong vòng ≤ 30 giây. | LLM Grading ≤ 30 giây |
| **NFR-04** | Performance | Khi gọi các tác vụ xử lý dài sang AI Service (STT/LLM), Backend SHALL áp dụng cơ chế timeout an toàn (tối đa 120 giây) và cập nhật trạng thái phiên minh bạch để không gây treo luồng kết nối người dùng. | Timeout cấu hình ≤ 120 giây; Không treo phiên |
| **NFR-05** | AI Quality | Trong điều kiện thu âm phòng học/phòng lab ít tạp âm với giọng nói tiếng Việt rõ ràng, phân hệ STT SHOULD đạt tỷ lệ lỗi từ (WER) ≤ 15% trước bước hiệu chỉnh thủ công của sinh viên. | WER ≤ 15% |
| **NFR-06** | AI Quality | Khi đối chiếu kết quả chấm điểm AI với kết quả chấm độc lập của giảng viên trên cùng tập mẫu xác thực và cùng phiên bản Rubric (thang điểm 10.0), hệ thống SHOULD phấn đấu đạt Độ lệch trung bình tuyệt đối (MAE) ≤ 1.0 điểm. | MAE ≤ 1.0 điểm (thang 10) |
| **NFR-07** | AI Quality | Khi gọi LLM để chấm điểm theo cấu trúc JSON, hệ thống SHALL đạt tỷ lệ đầu ra hợp lệ schema ≥ 98% và tự động thử lại 1–2 lần nếu LLM trả về sai định dạng trước khi chuyển trạng thái lỗi `grading_failed`. | JSON hợp lệ ≥ 98%; Auto-retry 1–2 lần |
| **NFR-08** | AI Quality | Khi chấm lặp lại cùng một Transcript trên cùng `RubricVersion`, `model_version` và `prompt_version` (với tham số `temperature` thấp `0.0–0.2`), độ lệch điểm tổng giữa các lần chạy SHOULD ≤ 0.5 điểm trên thang 10. | Độ lệch lặp lại ≤ 0.5 điểm |
| **NFR-09** | Scalability | Trong các đợt thử nghiệm tập trung (Pilot Test) tại phòng thực hành Khoa CNTT – ĐH Quy Nhơn, hệ thống SHALL đáp ứng ổn định tối thiểu 30 người dùng truy cập và nộp bài đồng thời (CCU) mà không lỗi dịch vụ hay mất tệp ghi âm. | ≥ 30 CCU ổn định (mở rộng ≥ 100 CCU) |
| **NFR-10** | Security | Khi lưu trữ thông tin đăng nhập và khóa bí mật, hệ thống SHALL băm mật khẩu người dùng bằng BCrypt/Argon2 và nạp toàn bộ `JWT_SECRET`, API Key AI (Gemini/OpenAI/Groq), thông tin DB qua biến môi trường (tuyệt đối không commit lên Git). | BCrypt/Argon2; 0 secret lộ trong mã nguồn |
| **NFR-11** | Security | Khi giao tiếp giữa các dịch vụ ở giai đoạn chuẩn hóa triển khai (xem Mục 1.8.1), hệ thống SHALL buộc trình duyệt chỉ gọi qua Spring Boot Backend (`/api/**`) với JWT hợp lệ và HTTPS (TLS 1.2+), còn kết nối Backend → FastAPI AI Service SHALL được bảo vệ bằng mạng nội bộ và khóa dịch vụ `X-Internal-Service-Key`. | 100% API qua Backend (Pilot/Prod); Không lộ AI Service ra Internet |
| **NFR-12** | Security | Khi người dùng nhập sai mật khẩu 5 lần liên tiếp, hệ thống SHALL tạm khóa đăng nhập trong 30 giây; khi quét lỗ hổng Web cơ bản theo chuẩn OWASP Top 10, hệ thống SHALL không tồn tại lỗ hổng mức High/Critical. | Khóa 30s / 5 lần sai; 0 lỗi High/Critical |
| **NFR-13** | Privacy & Ethics | Khi lưu trữ và truy xuất tệp ghi âm giọng nói của sinh viên, hệ thống SHALL lưu tại Private Object Storage (không lưu binary trong PostgreSQL, không cấp URL công khai vĩnh viễn) và tự động xóa tệp sau khi hết thời hạn `expires_at` (mặc định 90 ngày). | 100% audio lưu riêng tư; Tự xóa đúng `expires_at` |
| **NFR-14** | Privacy & Ethics | Khi truy xuất hoặc xuất dữ liệu phục vụ NCKH, hệ thống SHALL thực thi ACL chặt chẽ (sinh viên chỉ xem phiên của mình, giảng viên chỉ xem học phần phụ trách) và chỉ xuất các phiên có đồng thuận `research_consents = GRANTED` sau khi đã khử toàn bộ PII sang `participant_code`. | 0 vi phạm cô lập dữ liệu; 100% khử PII khi xuất |
| **NFR-15** | Availability | Trong suốt thời gian vận hành phục vụ ôn luyện và Pilot Test, hệ thống SHALL duy trì tỷ lệ sẵn sàng tối thiểu 99% thời gian hoạt động và có endpoint `/api/health` giám sát tự động. | Uptime ≥ 99% |
| **NFR-16** | Reliability | Để bảo toàn dữ liệu học tập và dữ liệu đối soát nghiên cứu, hệ thống SHALL tự động sao lưu định kỳ CSDL PostgreSQL tối thiểu 1 lần/ngày (hoặc mỗi 6 giờ trong tuần Pilot Test), đảm bảo chỉ số phục hồi RTO < 30 phút và RPO ≤ 6 giờ. | Backup định kỳ; RTO < 30 phút, RPO ≤ 6 giờ |
| **NFR-17** | Usability | Khi sinh viên đã đăng nhập muốn luyện tập, hệ thống SHALL cho phép chọn câu hỏi và bắt đầu ghi âm trong tối đa 03 thao tác nhấp chuột (3-clicks rule), đồng thời mọi màn hình kết quả SHALL hiển thị rõ thông báo minh bạch vai trò hỗ trợ ôn luyện của AI. | ≤ 3 bước nhấp chuột; 100% kết quả có nhãn AI tham khảo |
| **NFR-18** | Compatibility | Giao diện Web Angular SHALL hiển thị chuẩn xác bố cục, hoạt động ổn định tính năng ghi âm Web Audio/MediaRecorder API (tần số lấy mẫu ≥ 16 kHz) trên 2 phiên bản mới nhất của Google Chrome, Microsoft Edge và Mozilla Firefox trên màn hình Desktop/Laptop (≥ 1280×720) và tương thích Responsive cơ bản trên máy tính bảng. | Chrome, Edge, Firefox (2 ver mới nhất); Mic ≥ 16 kHz |
| **NFR-19** | Maintainability | Mã nguồn hệ thống SHALL được tổ chức theo kiến trúc 3 dịch vụ độc lập (Angular, Spring Boot, FastAPI) và áp dụng **Adapter Pattern** trong AI Service (`STTAdapter`, `LLMAdapter`) để thay đổi nhà cung cấp/mô hình AI theo ngân sách 4.500.000 VNĐ mà không sửa mã nguồn nghiệp vụ Backend. | Kiến trúc 3-service; Adapter Pattern cho STT & LLM |
| **NFR-20** | Reproducibility | Để đảm bảo tính tái lập khoa học của đề tài NCKH, hệ thống SHALL quản lý lược đồ PostgreSQL bằng migration có kiểm soát (Flyway) và lưu bất biến toàn bộ phiên bản câu hỏi, phiên bản Rubric, `raw_transcript`, `corrected_transcript`, `model_version`, `prompt_version` cho từng lượt chạy. | 100% lượt chạy truy vết được version & tái lập được |
| **NFR-21** | Reliability (AI Resilience) | Khi gọi dịch vụ LLM bên ngoài bằng cấu hình đa khóa (`GEMINI_API_KEYS`), AI Service SHALL thực hiện phân phối xoay vòng (Round-Robin) và tự động chuyển sang khóa dự phòng kèm thời gian nghỉ (Cooldown 60 giây với lỗi `429`, 300 giây với lỗi xác thực) trong vòng < 1 giây. | Tự động Failover < 1 giây; Cooldown 60s/300s |
| **NFR-22** | AI Quality (RAG & OCR) | Khi lập chỉ mục tài liệu giáo trình tham khảo, phân hệ Hybrid RAG SHALL kết hợp tìm kiếm ngữ nghĩa (Dense Vector) và từ khóa (BM25) theo công thức RRF (k = 60) với độ trễ truy xuất ≤ 2 giây/truy vấn, đồng thời hỗ trợ OCR tiếng Việt (`vie`) và tiếng Anh (`eng`) cho tài liệu PDF dạng ảnh scan. | Truy xuất RAG ≤ 2 giây; Hỗ trợ OCR `vie` + `eng` |

---

## 5. KẾT LUẬN

Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) phiên bản 2.1 cho đề tài Nghiên cứu khoa học sinh viên **"Xây dựng phần mềm hỗ trợ ôn luyện thi vấn đáp sử dụng trí tuệ nhân tạo"** (AI Oral Exam Practice) đã được phân tích, chuẩn hóa và cập nhật đồng bộ theo tiêu chuẩn IEEE Std 830-1998 và khung quy chuẩn IREB, vừa bám sát mục tiêu, phạm vi và 08 nội dung nghiên cứu trong bản Thuyết minh đề tài tại Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn, vừa phản ánh đầy đủ các tính năng mở rộng thực tế và lộ trình chuyển tiếp kiến trúc.

Tài liệu đã đặc tả rõ ràng:
- Bối cảnh, định vị sản phẩm, mục tiêu SMART, phạm vi dữ liệu tiếng Việt (5–7 phút trong phòng học/phòng lab ít tạp âm) và bảng so sánh lộ trình kiến trúc Prototype → Pilot Test/Production (Mục 1.8.1).
- Hệ thống yêu cầu chức năng đầy đủ cho 03 tác nhân con người (**61 yêu cầu chức năng**: 18 Quản trị viên, 22 Giảng viên, 21 Sinh viên — phân biệt rõ nhóm MVP cốt lõi, nhóm mở rộng đã tích hợp thực tế và nhóm đề xuất mở rộng theo bài toán), **20 quy tắc nghiệp vụ cốt lõi**, hệ thống sơ đồ Use Case, Sơ đồ lớp, Wireframe giao diện, Sơ đồ hoạt động (Activity Diagram) và **61 bảng đặc tả Use Case chi tiết**.
- **22 yêu cầu phi chức năng** có chỉ số đo lường cụ thể (WER, MAE, hiệu năng STT/LLM/RAG, khả năng chịu lỗi đa khóa API, bảo mật, đạo đức nghiên cứu và tính tái lập).

Tài liệu SRS v2.1 này là căn cứ kỹ thuật và học thuật chính thức cho các giai đoạn hoàn thiện ứng dụng cuốn chiếu (Agile), chuẩn hóa kiến trúc cho Pilot Test, đối soát MAE với giảng viên và viết báo cáo tổng kết đề tài NCKH.

> **Gia Lai, tháng 6 năm 2026**  
> **Sinh viên chịu trách nhiệm chính (Nhóm trưởng):** Trần Minh Vương  
> **Xác nhận của Giảng viên hướng dẫn:** ThS. Vũ Sơn Lâm *(Ký và ghi rõ họ tên)*

---

## PHỤ LỤC A: MA TRẬN TRUY VẾT THEO THUYẾT MINH ĐỀ TÀI NCKH

*Bảng A.1: Ma trận truy vết 8 nội dung nghiên cứu trong Thuyết minh đề tài NCKH (Tổng 28 ngày công – Kinh phí hỗ trợ 4.500.000 VNĐ)*

| TT | Nội dung nghiên cứu (theo Thuyết minh) | Thành viên thực hiện | Ngày công | Mã yêu cầu SRS tương ứng | Sản phẩm kiểm chứng |
|---:|---|---|---:|---|---|
| 1 | Khảo sát, phân tích yêu cầu và thiết kế kiến trúc hệ thống | Trần Minh Vương, Trương Thị Thùy Trang, Nguyễn Hồ Thế Luân | 3 | Toàn bộ Mục 1 (gồm 1.8.1), Mục 2, Mục 3, `NFR-19` | Tài liệu SRS (`docs/SRS.md`), kiến trúc 3-service, sơ đồ UML & Wireframe |
| 2 | Xây dựng và chuẩn hóa cơ sở dữ liệu (câu hỏi, đáp án mẫu). Xây dựng một số "Chỉ dẫn chấm điểm" mẫu | Trương Thị Uyên Trang, Trương Thị Thùy Trang, Hà Thị Minh Tâm | 4 | `FR-I-02..13`, `FR-I-21..22`, `BR-01..03`, `BR-19`, Phụ lục B | Schema PostgreSQL, bộ câu hỏi + đáp án mẫu + Rubric + từ điển thuật ngữ CNTT |
| 3 | Phát triển pipeline AI | Hà Thị Minh Tâm, Trương Thị Uyên Trang, Nguyễn Hồ Thế Luân, Trần Minh Vương | 6 | `FR-S-10`, `FR-S-12`, `FR-S-17..18`, `FR-S-21`, `FR-I-09..10`, `FR-I-19`, `FR-A-17`, `NFR-02..08`, `NFR-19`, `NFR-21..22` | FastAPI AI Service (STT Whisper + Hiệu đính thuật ngữ + Hybrid RAG/OCR + LLM đa khóa) |
| 4 | Nghiên cứu và xây dựng tài liệu hướng dẫn viết prompt chấm điểm | Hà Thị Minh Tâm, Trương Thị Thùy Trang | 3 | `FR-A-12`, `FR-I-11..13`, `FR-I-18`, `BR-16..17`, Phụ lục B | Tài liệu hướng dẫn viết Rubric/Prompt chấm điểm & các phiên bản `prompt_version` |
| 5 | Thiết kế và phát triển ứng dụng (Front-end) | Trương Thị Thùy Trang, Nguyễn Hồ Thế Luân, Trần Minh Vương | 3 | Mục 2.7, `FR-S-04..08`, `FR-S-11`, `FR-S-13..20`, `FR-I-20`, `NFR-17..18` | Ứng dụng Web Angular hoàn chỉnh theo vai trò (ghi âm, Hint Box, TTS, Analytics) |
| 6 | Thiết kế và phát triển ứng dụng (Back-end) | Trần Minh Vương, Trương Thị Thùy Trang, Trương Thị Uyên Trang | 5 | `FR-A-01..11`, `FR-A-18`, `FR-S-01..03`, `FR-S-09`, `NFR-01`, `NFR-10..16`, `NFR-20` | Spring Boot REST API, bảo mật JWT/RBAC, PostgreSQL & Private Object Storage |
| 7 | Xây dựng cơ chế đối chiếu, kiểm thử, đánh giá và hoàn thiện sản phẩm | Cả 5 thành viên | 2 | `FR-I-14..18`, `FR-I-20`, `FR-A-13..15`, `BR-13`, `NFR-05..06`, `NFR-09` | Chức năng chấm đối chiếu Blind Review, thống kê MAE & lỗ hổng lớp học, báo cáo Pilot Test |
| 8 | Viết báo cáo tổng kết đề tài | Trần Minh Vương, Trương Thị Uyên Trang, Trương Thị Thùy Trang, Hà Thị Minh Tâm | 2 | Toàn bộ tài liệu SRS & kết quả thực nghiệm | Báo cáo tổng kết đề tài NCKH & Tài liệu hướng dẫn sử dụng |

---

## PHỤ LỤC B: VÍ DỤ MẪU CHỈ DẪN CHẤM ĐIỂM (RUBRIC) VÀ ĐẦU RA JSON CỦA AI

Nhằm minh họa cách chuẩn hóa tiêu chí đánh giá cho một học phần cụ thể thuộc Khoa Công nghệ thông tin – Trường Đại học Quy Nhơn (theo nội dung nghiên cứu số 2 và số 4 trong bản Thuyết minh):

### B.1 Ví dụ mẫu Chỉ dẫn chấm điểm (Rubric)

- **Học phần:** Cơ sở dữ liệu (`IT-DB101`)
- **Câu hỏi vấn đáp:** *"Hãy trình bày khái niệm Chuẩn hóa cơ sở dữ liệu (Normalization), nêu mục đích của việc chuẩn hóa và phân biệt dạng chuẩn 1NF, 2NF, 3NF kèm ví dụ ngắn gọn."*
- **Thời lượng gợi ý:** 360 giây (6 phút – thuộc khung 5–7 phút)
- **Thang điểm tối đa:** 10.00 điểm
- **Chỉ dẫn chấm điểm tổng quát (`grading_instructions`):**
  > Đánh giá dựa trên mức độ hiểu bản chất và tính logic lập luận của câu trả lời bằng tiếng Việt (chấp nhận thuật ngữ chuyên ngành tiếng Anh như Primary Key, Foreign Key, Partial Dependency, Transitive Dependency). Không trừ điểm quá nặng lỗi diễn đạt khẩu ngữ hoặc lỗi nhỏ do nhận dạng giọng nói nếu ý nghĩa chuyên môn vẫn đúng. Bắt buộc trích dẫn nguyên văn đoạn sinh viên nói làm dẫn chứng (`evidence`) cho từng tiêu chí và liệt kê rõ các ý thiếu hoặc hiểu sai.

*Bảng B.1: Ví dụ mẫu bộ tiêu chí Chỉ dẫn chấm điểm (Rubric) học phần Cơ sở dữ liệu*

| Thứ tự | Tên tiêu chí | Điểm tối đa | Mô tả yêu cầu chấm điểm |
|---:|---|---:|---|
| 1 | Khái niệm & Mục đích chuẩn hóa | 2.00 | Nêu đúng bản chất tổ chức bảng/thuộc tính để giảm dư thừa dữ liệu (redundancy) và tránh các dị thường cập nhật (insert, update, delete anomalies). Thiếu phần dị thường cập nhật: tối đa 1.25 điểm. |
| 2 | Định nghĩa và điều kiện 1NF | 2.00 | Nêu đúng yêu cầu mỗi ô chỉ chứa giá trị nguyên tố (atomic), không có thuộc tính đa trị hoặc nhóm lặp. |
| 3 | Phân biệt 2NF và phụ thuộc hàm bộ phận | 2.50 | Nêu đúng điều kiện đạt 1NF và không còn phụ thuộc hàm bộ phận (partial dependency) của thuộc tính không khóa vào một phần khóa chính tổ hợp. |
| 4 | Phân biệt 3NF và phụ thuộc hàm bắc cầu | 2.50 | Nêu đúng điều kiện đạt 2NF và không còn phụ thuộc hàm bắc cầu (transitive dependency) giữa các thuộc tính không khóa. |
| 5 | Ví dụ minh họa & Tính mạch lạc | 1.00 | Đưa ra được ít nhất một ví dụ minh họa đúng bản chất (ví dụ tách bảng SinhVien – Lop hoặc HoaDon – SanPham) và trình bày có cấu trúc, dễ theo dõi. |

### B.2 Cấu trúc JSON đầu ra chuẩn hóa từ AI Service

```json
{
  "total_score": 8.25,
  "max_score": 10.0,
  "criteria": [
    {
      "criterion_id": "crit_1",
      "score": 2.0,
      "max_score": 2.0,
      "evidence": "Transcript nêu: 'chuẩn hóa giúp giảm dư thừa dữ liệu và tránh dị thường thêm, sửa, xóa'",
      "missing_or_incorrect": [],
      "feedback": "Trình bày chính xác khái niệm và đầy đủ cả hai mục đích cốt lõi."
    },
    {
      "criterion_id": "crit_4",
      "score": 1.75,
      "max_score": 2.5,
      "evidence": "Transcript nêu: '3NF yêu cầu đạt 2NF và không còn phụ thuộc bắc cầu'",
      "missing_or_incorrect": [
        "Chưa giải thích rõ thuộc tính không khóa phụ thuộc bắc cầu vào khóa chính thông qua một thuộc tính không khóa khác"
      ],
      "feedback": "Cần giải thích cụ thể cơ chế phụ thuộc bắc cầu A -> B -> C để thể hiện hiểu sâu bản chất."
    }
  ],
  "strengths": [
    "Nắm vững mục đích chuẩn hóa và định nghĩa các dạng chuẩn cơ bản.",
    "Trình bày mạch lạc, sử dụng đúng thuật ngữ chuyên ngành."
  ],
  "improvements": [
    "Bổ sung giải thích rõ bản chất phụ thuộc hàm bắc cầu ở 3NF.",
    "Đưa thêm ví dụ tách bảng cụ thể minh họa cho chuyển từ 2NF lên 3NF."
  ],
  "uncertainty_notes": [],
  "needs_human_review": false
}
```
