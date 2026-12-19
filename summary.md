# Tóm tắt tình hình đồ án CS406 – Nhóm 10

Cập nhật: 19/12/2026. Mọi số liệu lấy từ `results/report/` (output notebook 03, lần chạy thứ 2, đã có lượt D).

## 1. Kết luận nhanh

- **Phần thực nghiệm chính đã xong và nhìn chung hợp lý.**
  - Các con số cộng lại đều khớp nhau.
  - Thứ hạng các mô hình giữ nguyên trên val, test và Kaggle.
  - Những chênh lệch lớn đều vượt xa mức dao động giữa các seed.
- **Có 4 chỗ phải sửa cách diễn đạt:**
  - Hai cải tiến (CLAHE, `posw`) không được gọi là "làm kém đi có ý nghĩa".
  - Kết quả ConvNeXt chỉ là tái lập một phần.
  - Tác dụng của augmentation có thể bị đánh giá cao hơn thực tế.
  - Slide giữa kỳ ghi sai cách chia tập.
- **Còn 2 lỗ hổng nội dung:**
  - Luồng tách lá / nền chưa có kết quả dùng được.
  - Chưa có đối chứng cho học chuyển giao, dù tên đề tài có nhắc tới.
- **Sản phẩm:**
  - Notebook và mô hình đã đủ.
  - Demo chưa chạy thử với mô hình thật.
  - Báo cáo viết chưa bắt đầu.
  - Slide cuối kỳ: đã dựng `CS406_cuoi_ky.pptx` (27 slide). Một số slide còn thiếu dữ liệu, xem mục 7.

## 2. Kiểm tra tính nhất quán của dữ liệu

| Kiểm tra | Kết quả |
|---|---|
| 13.005 train + 1.858 val + 3.727 test + 42 loại = 18.632 | Khớp |
| Train + val = 14.863 = 14.905 (train của Sci Rep) − 42 ảnh loại | Khớp |
| 27 cặp ảnh trùng = 54 ảnh = 32 bị loại (mâu thuẫn nhãn) + 10 bị loại (trùng với test) + 12 giữ lại trong test (gắn cờ) | Khớp |
| `images_640/` có 18.590 ảnh = 18.632 − 42 | Khớp |
| Ảnh lỗi: 0 | – |
| Không có nhóm ảnh trùng nằm ở hai tập khác nhau (kiểm tra rò rỉ) | Đạt |
| Ảnh test qua cùng quy trình với train: thu nhỏ còn 640 px → nén JPEG q92 | Đã kiểm tra trên máy: chênh lệch 0 điểm ảnh |

## 3. Kết quả chính (test 3.727 ảnh, chia tập theo Sci Rep)

| Mô hình | Val | Test sample-F1 [CI 95%] | Macro-F1 | F1 complex | Public | Private |
|---|---|---|---|---|---|---|
| A3 màu + kết cấu + SVM | 0,636 | 0,633 [0,620–0,645] | 0,637 | 0,553 | 0,426 | 0,422 |
| ResNet18 256 px | 0,915 | 0,915 [0,907–0,922] | 0,887 | 0,712 | 0,781 | 0,794 |
| **EfficientNet-B3 384 px** | 0,942 | **0,935** [0,928–0,941] | 0,911 | 0,745 | 0,786 | **0,823** |
| EffB3 384 px, trung bình 3 seed | – | 0,933 ± 0,003 | 0,907 ± 0,005 | 0,738 ± 0,014 | – | – |
| ConvNeXt-T 400 px (tái lập Sci Rep) | 0,942 | 0,931 [0,925–0,937] | 0,904 | 0,737 | – | – |

Mốc top Private của cuộc thi: 0,883.

## 4. Mức độ tin cậy của từng kết luận

Độ lệch chuẩn giữa các seed khoảng 0,002–0,003. Chênh lệch dưới khoảng 0,006 (2 lần độ lệch chuẩn) thì không được coi là khác biệt thật.

| Kết luận | Chênh lệch | Đánh giá |
|---|---|---|
| CNN tốt hơn hẳn SVM | +0,28 | **Chắc chắn** |
| Độ phân giải 256 → 384 px (cả 2 mạng) | +0,011 | **Vững**: khoảng 4 lần độ lệch chuẩn, p ≤ 0,001 |
| EffB3 tốt hơn ResNet18 (ở 256 và 384 px) | +0,009 | **Vững**, cùng chiều ở cả 2 độ phân giải |
| Có augmentation tốt hơn không augmentation | +0,009 | Khá vững, nhưng xem mục 5.4 |
| EffB3 so với ConvNeXt | +0,003 | **Không khác biệt**, nằm trong 1 lần độ lệch chuẩn |
| CLAHE trên CNN | −0,006 | Chỉ là **xu hướng giảm nhẹ**, xem mục 5.1 |
| Loss cân bằng (`posw`) | −0,005 | Chỉ là **không cải thiện**, xem mục 5.1 |
| CLAHE trên SVM | +0,013 (val), +0,008 (test) | Có lợi, nhưng chưa kiểm định trên test |
| Leafcrop (cắt lá) trên SVM | ≈ 0 | Trùng với ảnh gốc vì chỉ cắt được 0,3% ảnh |

## 5. Mâu thuẫn và điểm yếu cần xử lý

1. **p-value bootstrap bị diễn giải quá mạnh.**
   - Paired bootstrap chỉ đo dao động do *chọn mẫu ảnh test*, không đo dao động do *seed huấn luyện*.
   - `best_pre` (0,929) và `best_posw` (0,929) chỉ thấp hơn trung bình 3 seed của EffB3 (0,933 ± 0,003) khoảng 1,4 lần độ lệch chuẩn.
   - Vì vậy kết luận đúng là: **"hai cải tiến không giúp, có xu hướng giảm nhẹ"**, không phải "làm hại có ý nghĩa".
   - README đã được sửa theo hướng này. Báo cáo và slide cũng phải viết như vậy.
2. **Chọn mô hình cuối.**
   - Theo điểm val, ConvNeXt (0,9423) nhỉnh hơn EffB3 (0,9417) một chút. Nếu hội đồng hỏi "vì sao không chọn ConvNeXt", **không được trả lời bằng điểm test**.
   - Lập luận đúng:
     - EffB3 là mô hình gốc đã chốt từ đầu cho các thí nghiệm ablation.
     - Chênh lệch 0,0006 trên val nhỏ hơn nhiều so với độ dao động giữa các seed.
     - EffB3 chỉ có 10,7 triệu tham số, ít hơn 2,6 lần so với ConvNeXt (27,8 triệu).
   - Thêm nữa: `final_s2` có val cao nhất (0,9476), nhưng mô hình xuất ra `final/` là seed 42 theo kế hoạch chốt trước. Báo cáo kết quả cuối nên dùng **trung bình ± độ lệch chuẩn của 3 seed**.
3. **Tái lập Sci Rep chỉ là tái lập một phần.**
   - Bài báo train 30 epoch. Bản của nhóm dừng sớm ở epoch 11 (epoch tốt nhất là 5), các thiết lập khác có thể không giống hệt.
   - F1 của nhóm thấp hơn bài báo ở `healthy`, `scab`, `complex` và cao hơn ở `rust`, `frog_eye`.
   - Chỉ nên nói "đạt mức tương đương, chênh dưới 0,03 ở mọi nhãn".
4. **Ngân sách 15 epoch có thể làm lệch so sánh augmentation.**
   - `effb3_384_noaug` đạt tốt nhất ở epoch cuối (15), tức là có thể chưa hội tụ.
   - Nên ghi vào phần hạn chế: mức +0,009 của augmentation là trong ngân sách 15 epoch.
5. **Slide giữa kỳ ghi sai thông tin (slide cuối kỳ đã sửa).**
   - Cách chia tập ghi "80/10/10 (14.906 / 1.863 / 1.863)". Thực tế là cách chia của Sci Rep: 13.005 / 1.858 / 3.727 (khoảng 70/10/20).
   - Bộ phân loại ghi "SVM / RF (dự kiến)". Thực tế là LinearSVC cho từng nhãn, hiệu chỉnh xác suất sigmoid, chọn C trên val.
6. **Ma trận "nhầm lẫn" của bài toán đa nhãn không đọc như bài toán đơn nhãn.**
   - Ví dụ: hàng `complex` có 33% ở cột `frog_eye`. Con số này gồm cả những ảnh *thật sự* có đồng thời complex và frog_eye.
   - Khi trình bày phải ghi rõ: tỉ lệ (ảnh có nhãn thật A và được dự đoán B) / (số ảnh có nhãn thật A).
7. **Phân tích độ sáng chỉ là tương quan.** Nhóm ảnh tối có F1 cao nhất (0,951 so với 0,923 ở nhóm sáng). Nguyên nhân có thể là phân bố nhãn khác nhau giữa các nhóm độ sáng, nên không kết luận "ảnh tối dễ hơn".
8. **Mức tụt điểm trên tập test ẩn của Kaggle mới chỉ là giả thuyết.**
   - Điểm giảm từ 0,935 (test nội bộ) xuống 0,823 (Kaggle Private).
   - Giải thích "tập ẩn khác điều kiện chụp" chưa được kiểm chứng.
   - Cũng chưa xác minh metric "Mean F1" của Kaggle có trùng với sample-F1 của nhóm không.
   - Bằng chứng ủng hộ giả thuyết: thứ hạng giữ nguyên, và SVM tụt mạnh hơn CNN (−0,21 so với −0,11).
9. **Nhãn `complex` mơ hồ.**
   - Nhiều ảnh complex bị bỏ sót với p(complex) ≈ 0,00 trông giống một bệnh đơn.
   - Grad-CAM của các ca bỏ sót cho thấy mô hình nhìn vào nền hoặc lá khác.
   - Đây là bằng chứng định tính cho việc cần tách nền, và cho khả năng nhãn bị nhiễu. Hiện chỉ là quan sát, chưa định lượng.
10. **Luồng tách lá / nền trống.** Cắt lá theo ngưỡng HSV chỉ thành công 0,3% ảnh, vì nền ảnh cũng là lá xanh. Một thành viên gần như không có kết quả để trình bày.
11. **Không có đối chứng cho học chuyển giao.** Chưa có cấu hình train từ đầu hoặc đóng băng backbone, nên chưa thể nói học chuyển giao đóng góp bao nhiêu.
12. **Số liệu bài báo chưa đối chiếu với bản toàn văn.**
    - ~~Table 8 của Sci Rep~~: đã đối chiếu với PDF (`documents/s41598-026-50175-0.pdf`), khớp cả 12 số. Lưu ý: số bài báo là trung bình 5 mô hình 5-fold với ngưỡng tối ưu bằng SOA; "F1-score" trong bài là macro-F1 (ConvNeXt-T 0,916, SwinV2-T 0,916), "accuracy" là exact match (0,903).
    - Hai con số của Vora & Padalia (ensemble 0,9001, ResNet50 0,8552). Theo tóm tắt arXiv, bài này dùng Xception + InceptionResNet + MobileNet, nên con số ResNet50 có thể sai.
13. **Còn chờ chạy lại notebook 03 bằng bản mới:**
    - p-value cho EffB3 so với ConvNeXt;
    - sửa dòng `(support test)` toàn NaN trong `f1_tung_nhan_so_sanh.csv`.
14. **Kỹ thuật:** script sinh notebook (nằm trong thư mục tạm) đã bị xoá khi máy dọn dẹp. Từ giờ các notebook và `pp_common.py` là nguồn chính, sửa trực tiếp trên đó.

## 6. Trạng thái theo tiêu chí chấm (đề cương: chương trình 5đ, báo cáo 3đ, slide 2đ)

| Hạng mục | Trạng thái |
|---|---|
| Notebook 01–04 chạy được trên Kaggle, có README | Xong |
| Mô hình cuối `results/final/` | Xong |
| 3 bài nộp Kaggle hợp lệ | Xong |
| Demo `demo/app.py` | **Chưa chạy thử với mô hình thật.** Máy chưa có `timm`. Chưa có ảnh chụp màn hình |
| Đo tốc độ suy luận (ms/ảnh) và dung lượng mô hình | **Chưa có** |
| Hình trước/sau tiền xử lý, đường cong huấn luyện | Có trên Kaggle (`cs406_01/figures/`, `runs/*/history.csv`) nhưng **chưa tải về** |
| Báo cáo viết | **Chưa bắt đầu** |
| Slide cuối kỳ | Đã dựng bản 27 slide, còn thiếu dữ liệu ở vài slide (mục 7) |
| Kịch bản thuyết trình `script_CS406.docx` | Mới đến phần giữa kỳ, cần viết lại theo slide mới |
| Phân công 4 thành viên | Chưa ghi trong slide và báo cáo |

## 7. Ghi chú cho slide cuối kỳ (`CS406_cuoi_ky.pptx`)

Theo lời thầy, slide cuối kỳ tập trung vào phương pháp chính và kết quả. Các phương pháp tham khảo đã trình bày ở giữa kỳ (đặc trưng thủ công, ResNet18) không trình bày lại phương pháp, chỉ xuất hiện trong bảng kết quả để so sánh.

| Slide | Trạng thái | Còn thiếu |
|---|---|---|
| 1. Bìa | Đã cập nhật "Báo cáo cuối kỳ" | – |
| 2. Nội dung trình bày | Đủ | – |
| 3–5. Bài toán, dữ liệu, phân bố nhãn | Giữ từ giữa kỳ; đã sửa lỗi ngắt chữ khi mở bằng PowerPoint ("HEALT H", "1 2"), "HEALTH" → "HEALTHY", "Kaggie" → "Kaggle" | – |
| 6. Nghiên cứu liên quan và khoảng trống | Đủ | Đối chiếu số liệu bài báo (mục 5.12) |
| 7. Câu hỏi nghiên cứu | Đủ | Câu RQ3 đang chưa có phần học chuyển giao |
| 8. Kiến trúc hệ thống | Đủ (sơ đồ vẽ bằng shape) | – |
| 9. Phương pháp chính EffB3 | Đủ | – |
| 10. Ngưỡng theo nhãn + fallback | Đủ | **Ablation ngưỡng 0,5 so với ngưỡng tối ưu** (chưa chạy, tính được từ xác suất đã lưu) |
| 11. Dữ liệu và giao thức đánh giá | Đủ, đã sửa cách chia tập | – |
| 12. Kết quả tổng quan | Đủ | – |
| 13. RQ1 thủ công vs CNN | Đủ | Precision/recall từng nhãn của SVM chưa có trong `results/` (chỉ có F1), nên slide không ghi precision |
| 14. RQ2 tiền xử lý | Có số liệu | **Hình trước/sau tiền xử lý** (tải từ `cs406_01/figures/tien_xu_ly_truoc_sau.png`); kết quả tách nền mới nếu làm |
| 15. RQ3 kiến trúc × độ phân giải, augmentation | Đủ | Đường cong loss bản không augmentation (cần `history.csv`) để chứng minh overfit; đối chứng học chuyển giao nếu làm |
| 16. Tái lập Sci Rep | Đủ | p-value EffB3 vs ConvNeXt (chạy lại 03) |
| 17. Độ ổn định theo seed và ý nghĩa thống kê | Đủ | – |
| 18. RQ4 nhãn yếu | Đủ | – |
| 19. Phân tích lỗi và Grad-CAM | Đủ (dùng hình có sẵn) | – |
| 20. Tổng quát hoá sang tập test ẩn Kaggle | Đủ | – |
| 21. Demo ứng dụng | Có chức năng, dung lượng `model.pt` 41 MB | **Ảnh chụp màn hình demo** và **tốc độ suy luận ms/ảnh** (đang là khung trống) |
| 22. Tổng hợp theo câu hỏi nghiên cứu | Đủ | – |
| 23. Kết luận | Đủ | – |
| 24. Hạn chế và hướng phát triển | Đủ | – |
| 25. Tài liệu tham khảo | Đủ | – |
| 26. Phân công nhóm | Có 4 tên, phần việc là khung trống | Phần việc của từng thành viên |
| 27. Cảm ơn | Giữ từ giữa kỳ | – |

Ghi chú thêm về file slide:

- Khung nét đứt màu xám trên slide 10, 14, 21, 26 là chỗ còn thiếu. Có số liệu thì thay khung bằng nội dung.
- Số trên trục và nhãn biểu đồ hiển thị theo định dạng số của máy (dấu chấm thập phân), còn bảng dùng dấu phẩy. Nếu muốn thống nhất, sửa định dạng số trong biểu đồ hoặc đổi locale.
- Slide dựng bằng script `slide_assets/build_deck.py` (python-pptx), từ `CS406.pptx` và `results/`. Có số liệu mới thì sửa script rồi chạy lại: `python slide_assets/build_deck.py <thư mục do_an>`. File `CS406.pptx` gốc không bị sửa.
- Slide 18 có thêm kết quả lỗi theo độ sáng ảnh (tối 0,951 · trung bình 0,928 · sáng 0,923), ghi rõ là tương quan.

## 8. Việc nên làm tiếp (ưu tiên từ cao xuống)

1. Chạy lại notebook 03 bằng bản mới (15 phút CPU) để có p-value EffB3 vs ConvNeXt.
2. Cài `timm`, chạy demo, chụp màn hình, đo ms/ảnh. Bổ sung vào slide 21.
3. Tải `cs406_01/figures/` và `runs/*/history.csv` về. Đưa hình trước/sau vào slide 14 và đường cong huấn luyện vào báo cáo.
4. Đối chiếu số liệu bài báo (mục 5.12).
5. Nếu còn quota GPU, khoảng 4–5 giờ: làm thêm tách lá (GrabCut hoặc ExG + Otsu) và đối chứng học chuyển giao (đóng băng backbone, train từ đầu). Nếu không làm, chuyển 2 mục này vào phần hạn chế, kèm lý do.
6. Thêm ablation ngưỡng 0,5 so với ngưỡng tối ưu, và có/không fallback, vào notebook 03. Không cần GPU.
7. Viết báo cáo theo khung 7 phần của thầy, dùng chung số liệu với slide. Viết lại kịch bản thuyết trình. Điền phân công nhóm.
