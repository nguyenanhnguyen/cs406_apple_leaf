# Gợi ý nội dung slide — EDA bộ dữ liệu Plant Pathology 2021

Buổi báo cáo giới thiệu đồ án, phần phụ trách: thông tin và phân tích dataset (EDA).
Nguồn số liệu: `eda_outputs/plant_pathology_2021/eda_summary.md` và các CSV cùng thư mục (giải nén từ `results.zip`, chạy trên Kaggle). Ảnh chèn sẵn ở `slide_assets/`.

Mỗi slide dưới đây gồm 3 phần: **Ghi trên slide** (ít chữ, để chiếu), **Ảnh chèn**, và **Nói bằng miệng** (kịch bản đầy đủ hơn, không đọc nguyên văn mà diễn giải tự nhiên).

---

## Slide 1 — Giới thiệu bộ dữ liệu

**Ghi trên slide:**
- Plant Pathology 2021 – FGVC8 (Kaggle)
- Bài toán: nhận diện bệnh lá táo từ ảnh chụp thực địa
- 18.632 ảnh train, có nhãn đầy đủ, 100% đọc được
- Kích thước ảnh trung vị: 4000 × 2672 px — tổng dung lượng ảnh train ≈ 15 GiB

**Ảnh chèn:** không cần, slide chữ mở đầu.

**Nói bằng miệng:**
Nhóm dùng bộ dữ liệu Plant Pathology 2021 từ cuộc thi FGVC8 trên Kaggle, gồm ảnh lá táo chụp ngoài vườn kèm nhãn loại bệnh. Trước khi chọn phương pháp, nhóm đã kiểm tra toàn bộ 18.632 ảnh train: đọc thử từng ảnh, không có ảnh lỗi, không có ảnh bị thiếu so với file nhãn — nghĩa là dữ liệu sạch về mặt kỹ thuật, dùng được ngay. Ảnh có độ phân giải khá lớn, phần lớn khoảng 4000×2672 pixel, tổng dung lượng gần 15 GB, nên nhóm sẽ phải resize và nạp theo batch chứ không thể load hết vào RAM.

---

## Slide 2 — Nhãn bệnh và mức mất cân bằng

**Ghi trên slide:**
- 6 nhãn thành phần: scab, healthy, frog_eye_leaf_spot, complex, rust, powdery_mildew
- Bài toán đa nhãn: 12 tổ hợp nhãn xuất hiện trong dữ liệu
- 1.355 ảnh (≈7,3%) mang từ 2 nhãn trở lên
- Tỉ lệ nhãn nhiều nhất / ít nhất ≈ 4,5 lần (scab 5.712 so với powdery_mildew 1.271)

**Ảnh chèn:** `slide_assets/class_balance.png`

**Nói bằng miệng:**
Dữ liệu có 6 nhãn bệnh, nhưng một ảnh có thể mang nhiều hơn một nhãn cùng lúc — ví dụ một lá vừa complex vừa rust — nên đây là bài toán phân loại đa nhãn chứ không phải chọn một nhãn duy nhất. Nhìn biểu đồ bên trái, nhãn phổ biến nhất là scab với gần 5.700 ảnh, trong khi powdery_mildew chỉ hơn 1.200 ảnh — chênh nhau khoảng 4,5 lần. Biểu đồ giữa cho thấy các tổ hợp nhãn cũng không đều, và biểu đồ phải cho thấy phần lớn ảnh chỉ mang một nhãn, khoảng 7% ảnh mang từ hai nhãn trở lên. Mất cân bằng này là lý do nhóm phải đánh giá theo từng nhãn thay vì chỉ nhìn độ chính xác tổng, và phải cân nhắc kỹ thuật xử lý mất cân bằng khi huấn luyện.

---

## Slide 3 — Bệnh trông ra sao trên ảnh

**Ghi trên slide:**
- So sánh nhanh 3 nhãn: healthy – scab – rust
- Rust: đốm cam/đỏ rõ, dễ phân biệt bằng mắt
- Scab: biểu hiện mờ, nhiều ảnh gần giống lá khỏe
- → một phần thách thức của bài toán nằm ở việc bệnh không luôn lộ rõ

**Ảnh chèn:** `slide_assets/so_sanh_healthy_scab_rust.png`

**Nói bằng miệng:**
Đây là ba ảnh ví dụ nhóm trích ra để minh họa. Ảnh rust bên phải rất dễ nhận ra vì có các đốm cam rõ rệt. Nhưng ảnh scab ở giữa, nếu nhìn thoáng qua thì khá giống ảnh healthy bên trái — vết bệnh chỉ là một vùng đổi màu nhẹ, nhỏ, nằm lẫn trong nền lá và hậu cảnh lộn xộn. Đây chính là một phần lý do bài toán khó: không phải nhãn nào cũng có dấu hiệu nổi bật, và ảnh chụp ngoài thực địa còn có ánh sáng, góc chụp, nền cây khác nhau. Nhóm nêu điều này để giải thích tại sao nhóm cân nhắc các bước tiền xử lý ảnh — tăng tương phản, tách vùng lá khỏi nền — chứ không chỉ đưa thẳng ảnh gốc vào mô hình.

---

## Slide 4 — Vấn đề chất lượng dữ liệu phát hiện qua EDA

**Ghi trên slide:**
- Kiểm tra trùng ảnh bằng mã băm MD5 (so khớp nội dung file)
- Phát hiện 27 cặp ảnh **trùng hoàn toàn về nội dung nhưng mang nhãn khác nhau**
- Tương ứng 54/18.632 ảnh (≈0,3%) — phần lớn các cặp liên quan đến rust/complex
- Không có ảnh trùng giữa tập train và tập test công khai

**Ảnh chèn:** không bắt buộc; có thể dùng `slide_assets/cooccurrence.png` nếu muốn thêm minh họa quan hệ giữa các nhãn, nhưng không phải trọng tâm của slide này.

**Nói bằng miệng:**
Một phát hiện quan trọng khi làm EDA: nhóm so khớp từng ảnh bằng mã băm MD5, tức là kiểm tra xem hai file ảnh có giống nhau tuyệt đối về nội dung byte hay không. Kết quả có 27 cặp ảnh giống hệt nhau về nội dung nhưng lại được gắn hai nhãn khác nhau trong file CSV — tổng cộng 54 ảnh, chiếm khoảng 0,3% dữ liệu. Phần lớn các cặp mâu thuẫn này xoay quanh nhãn rust và complex. Đây là lỗi nhãn thật sự, không phải chuyện hai lá giống nhau tình cờ. Nhóm xác định sẽ tách riêng số ảnh này ra một tập "cách ly" khi chia train/validation, để không làm nhiễu quá trình đánh giá mô hình, đồng thời sẽ nêu rõ trong báo cáo đã loại bao nhiêu phần trăm dữ liệu vì lý do gì.

---

## Slide 5 — Kết luận từ EDA và hướng đi tiếp theo

**Ghi trên slide:**
- Dữ liệu đủ điều kiện kỹ thuật để huấn luyện: đọc được, đủ nhãn, đủ lớn
- Hai thách thức chính cần xử lý: **mất cân bằng nhãn** và **54 ảnh nhãn mâu thuẫn**
- Bước tiếp theo: cách ly ảnh mâu thuẫn, chia validation theo nhóm, chọn baseline và thực nghiệm có đối chứng về tiền xử lý ảnh

**Ảnh chèn:** không cần.

**Nói bằng miệng:**
Tóm lại, qua bước khảo sát dữ liệu, nhóm xác nhận bộ dữ liệu đủ điều kiện để bắt đầu huấn luyện — ảnh đọc được hết, nhãn đầy đủ, số lượng đủ lớn. Nhưng có hai điểm nhóm sẽ xử lý trước khi huấn luyện: một là mất cân bằng giữa các nhãn, hai là 54 ảnh có nhãn mâu thuẫn vừa trình bày. Hướng tiếp theo của nhóm là tách riêng số ảnh mâu thuẫn, chia tập validation một cách cẩn thận để mỗi nhãn đều có mặt ở cả train và validation, sau đó mới bắt đầu thử các phương pháp: từ baseline đơn giản dựa trên đặc trưng màu/kết cấu, đến so sánh có/không các bước tiền xử lý ảnh, theo đúng tinh thần môn học là hiểu và đánh giá được tác dụng thật của từng kỹ thuật xử lý ảnh, chứ không giả định nó luôn tốt.

---

## Ghi chú khi dựng slide thật

- Đây là 5 slide cho phần giới thiệu/EDA, không phải toàn bộ báo cáo cuối kỳ — đủ để người nghe nắm đặc điểm dữ liệu và thấy nhóm đã kiểm tra kỹ trước khi làm mô hình.
- Phần "Ghi trên slide" cố tình ngắn (bullet, số liệu), phần diễn giải "tại sao" và "ý nghĩa" để dành nói bằng miệng — tránh dán nguyên đoạn văn lên slide.
- Nếu thời gian báo cáo ngắn, có thể gộp Slide 4 và 5 làm một, giữ lại phần "54 ảnh mâu thuẫn" vì đây là phát hiện cụ thể và có số liệu, dễ gây ấn tượng với người nghe hơn các nhận xét chung chung.
- Toàn bộ số liệu trong file này lấy trực tiếp từ `eda_outputs/plant_pathology_2021/eda_summary.md`, `class_counts.csv`, `label_counts.csv`, `duplicates.csv`; nếu notebook được chạy lại và số liệu đổi khác, cần cập nhật lại các con số trên.
