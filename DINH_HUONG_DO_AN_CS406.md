# Định hướng đồ án CS406 — nhóm bốn thành viên

Ngày lập: 26/10/2026. Đây là đề xuất nghiên cứu dựa trên tài liệu trong `documents/` và kết quả chạy Kaggle trong `results.zip`. Các thí nghiệm dưới đây chưa được thực hiện; không có kết quả mô hình được suy diễn từ EDA.

## 1. Chốt tên đề tài và câu hỏi trung tâm

**Tên đề xuất: Nhận diện đa nhãn bệnh lá táo: Đánh giá vai trò của xử lý ảnh và học chuyển giao.**

Tên tiếng Anh: **Multi-label Apple Leaf Disease Recognition: Evaluating Image Processing and Transfer Learning.**

Tên ngắn dùng cho thư mục/demo: **AppleLeaf-CS406**.

Câu hỏi trung tâm: Với ảnh lá táo ngoài thực địa, biểu diễn màu–kết cấu, cải thiện chất lượng ảnh, giảm ảnh hưởng nền và học chuyển giao tác động thế nào đến khả năng nhận diện từng nhãn bệnh, đặc biệt ở ảnh đa bệnh và nhãn ít mẫu?

Đóng góp phù hợp phạm vi môn học là một hệ thống chạy được cùng bộ thực nghiệm có đối chứng, giải thích được khi nào một kỹ thuật hữu ích hoặc gây hại. Không đặt điều kiện phải đề xuất kiến trúc mới hoặc đạt thứ hạng Kaggle. Kết quả tiền xử lý không cải thiện vẫn có giá trị nếu thiết kế và phân tích đủ chặt chẽ.

## 2. Hiểu yêu cầu của giảng viên từ gốc

Nguồn chính: [DeCuongMonHoc.pdf](../documents/DeCuongMonHoc.pdf), bản tháng 01/2023. Số trang dưới đây là vị trí trang PDF tính từ 1. Đề cương và slide Week 2 có tên giảng viên khác nhau; vì vậy phải xem đây là căn cứ môn học hiện có, chưa phải xác nhận về mọi yêu cầu riêng của lớp hiện tại.

| Căn cứ trực tiếp | Ý nghĩa đối với đồ án | Minh chứng nhóm nên chuẩn bị |
|---|---|---|
| Trang 3, CLO1: giải thích ảnh số, histogram, bộ lọc | Hiểu nguyên lý các bước mình dùng | Công thức, hình trước/sau, giải thích tham số và tác dụng phụ |
| Trang 3, CLO2: hiểu và cài đặt thao tác xử lý ảnh | Có phần xử lý ảnh thực sự trong chương trình | Các module biến đổi cường độ, lọc, mask/hình thái hoặc trích đặc trưng |
| Trang 3, CLO3: sử dụng thư viện và kỹ thuật tiên tiến | Biết sử dụng và kiểm tra thư viện phù hợp | Code chạy được, cấu hình rõ, kiểm tra RGB/BGR, dtype, miền giá trị |
| Trang 3, CLO4; trang 6, buổi 10: ứng dụng phân lớp/nhận dạng | Bệnh lá táo phù hợp hướng ứng dụng | Nhận ảnh mới, thực hiện pipeline và trả các nhãn dự đoán |
| Trang 9, thực hành 5–6: áp dụng xử lý ảnh để cải tiến phân lớp/truy xuất | Có cơ sở để chọn nghiên cứu tác động của xử lý ảnh | So sánh cùng mô hình trước/sau thay đổi xử lý ảnh |
| Trang 10–11, chương trình: tối đa 5/10 điểm đồ án | Có sản phẩm thực hiện chức năng cơ bản | Notebook huấn luyện, checkpoint, suy luận, demo tái chạy được |
| Trang 10–11, báo cáo: tối đa 3/10 | Trình bày đầy đủ, logic, súc tích | Bài toán → dữ liệu → phương pháp → thí nghiệm → kết luận |
| Trang 11, slide và trình bày: tối đa 2/10 | Hiểu và bảo vệ được lựa chọn | Slide, minh họa lỗi, trả lời câu hỏi về phương pháp và đánh giá |

**Phân biệt yêu cầu và diễn giải:** các CLO là chuẩn đầu ra môn học; tài liệu không nói mỗi đồ án phải triển khai mọi kỹ thuật trong tất cả CLO. Chọn thực nghiệm xử lý ảnh có đối chứng là đề xuất của nhóm để bám nội dung học. Tài liệu hiện có chưa quy định số mô hình, số ảnh tối thiểu, ngưỡng F1 hoặc bắt buộc học sâu. Không tự biến các đề xuất này thành quy định của thầy.

Đề cương ghi đồ án chiếm 50% điểm môn ở bảng đánh giá; trọng số thực hành có chỗ không thống nhất giữa các mục. Chỉ dùng tiêu chí 5/3/2 để định hướng sản phẩm, không tự tính điểm môn từ tài liệu này. Nếu có thông báo đồ án riêng trên LMS, cần cập nhật ma trận yêu cầu trước khi chốt phạm vi.

## 3. Abstract đề cương

Bệnh trên lá ảnh hưởng đến năng suất và chất lượng cây táo, trong khi ảnh thu ngoài thực địa có sự biến thiên về ánh sáng, nền và biểu hiện triệu chứng. Đồ án này đề xuất xây dựng và đánh giá hệ thống nhận diện đa nhãn bệnh lá táo trên bộ dữ liệu Plant Pathology 2021 – FGVC8. Khảo sát dữ liệu hiện có ghi nhận 18.632 ảnh huấn luyện, sáu nhãn thành phần, 12 tổ hợp nhãn và 27 cặp ảnh trùng nội dung tệp nhưng khác nhãn. Từ các đặc điểm này, nghiên cứu được tổ chức thành bốn hướng: phân loại dựa trên đặc trưng màu và kết cấu; nâng cao chất lượng ảnh; tách vùng lá và giảm ảnh hưởng nền; và học chuyển giao cho phân loại đa nhãn. Các phương pháp sẽ được đánh giá trên cùng phân hoạch dữ liệu, với kiểm soát ảnh trùng, quy trình chọn ngưỡng trên tập validation và báo cáo F1 theo nhiều cách tổng hợp. Thực nghiệm đối chứng được thiết kế để phân biệt ảnh hưởng của xử lý ảnh với ảnh hưởng của mô hình học. Sản phẩm dự kiến gồm pipeline nhận diện, demo suy luận và báo cáo phân tích độ chính xác, chi phí tính toán, trường hợp thất bại và giới hạn áp dụng. Nghiên cứu hướng đến xác định những lựa chọn xử lý ảnh phù hợp cho bài toán thay vì giả định mọi phép cải thiện ảnh đều làm tăng chất lượng nhận diện.

Đây là abstract cho đề cương. Sau thực nghiệm, thay các câu “sẽ/dự kiến” bằng thiết lập và kết quả thực đo; bổ sung mức cải thiện hoặc suy giảm, không điền số F1 dự đoán.

## 4. EDA đã cho biết gì và nó dẫn đến quyết định nào?

Nguồn số liệu: `results.zip/eda_outputs/plant_pathology_2021/`, đối chiếu trực tiếp `metadata.csv`, `label_counts.csv`, `class_counts.csv`, `duplicates.csv` và `eda_summary.md`.

| Quan sát thực tế | Ý nghĩa và hành động |
|---|---|
| 18.632 ảnh train; 3 ảnh test công khai | Tạo validation và test nội bộ từ train; 3 ảnh công khai chỉ kiểm tra luồng suy luận |
| 0 ảnh đọc lỗi, 0 ảnh thiếu theo CSV, bảng data_issues rỗng | Đầu vào đọc được; chưa chứng minh nhãn hoàn toàn đúng hoặc ảnh độc lập |
| 6 nhãn; 12 tổ hợp | Dùng vector mục tiêu 6 chiều; tổ hợp là đơn vị phân tích bổ sung |
| 1.355 ảnh đa nhãn, khoảng 7,27% | Đánh giá riêng ảnh đa nhãn; điểm tổng có thể che lỗi trên nhóm này |
| scab 5.712; healthy 4.624; frog_eye_leaf_spot 4.352; complex 2.151; rust 2.077; powdery_mildew 1.271 | Tỷ lệ nhãn nhiều/ít khoảng 4,49; báo cáo F1 từng nhãn và macro-F1 |
| 27 nhóm trùng MD5, mỗi nhóm 2 ảnh, cả 27 khác nhãn | Có 54 ảnh mâu thuẫn; không chọn tùy tiện một nhãn hoặc hợp nhãn mặc định |
| 20 cặp complex/rust, 6 cặp complex rust/rust, 1 cặp frog_eye_leaf_spot rust/rust | Mâu thuẫn tập trung quanh rust/complex; cần thảo luận ảnh hưởng đến hai nhãn này |
| Không có trùng MD5 train/test công khai | Chưa đảm bảo không rò rỉ giữa các tập nội bộ sẽ tạo hoặc giữa ảnh gần trùng |
| Trung vị 4.000 × 2.672 pixel; khoảng 14,99 GiB ảnh train | Không nạp toàn bộ ảnh giải mã vào RAM; dùng resize/cache và batch |

**Chính sách đề xuất cho bộ đánh giá chính:** cách ly cả 54 ảnh mâu thuẫn vào `quarantine_conflicts.csv`, giữ nguyên nhãn nguồn để truy vết. Còn 18.578 ảnh cho phân hoạch chính, trước khi xử lý thêm ảnh gần trùng. Đây là lựa chọn thí nghiệm, chưa phải thao tác đã thực hiện. Báo cáo phải nêu đã loại 0,29% dữ liệu và giới hạn kết luận trên tập đã làm sạch. Nếu có thời gian, làm thí nghiệm độ nhạy với 54 ảnh đưa lại vào train, giữ toàn bộ nhóm cùng tập và giữ nguyên test chính.

MD5 bằng nhau là trùng byte. MD5 khác nhau không đảm bảo khác lá: bổ sung perceptual hash và duyệt các cặp gần nhau; không tự gộp mọi ảnh có màu giống nhau. Không có mã cây/vườn/ngày chụp thì không khẳng định đánh giá được khả năng tổng quát sang vườn khác.

## 5. Định nghĩa bài toán và phạm vi

Đầu vào: một ảnh RGB lá táo. Đầu ra: vector điểm sáu nhãn và tập nhãn dự đoán. Thứ tự dùng chung: `complex, frog_eye_leaf_spot, healthy, powdery_mildew, rust, scab`.

`healthy` là trạng thái khỏe; `complex` giữ nguyên nghĩa nhãn do bộ dữ liệu cung cấp, không gọi đó là một bệnh riêng đã xác định, cũng không tự suy thành “có từ hai bệnh”. “Sáu nhãn” chính xác hơn “sáu bệnh”. Một ảnh có thể có nhiều nhãn, nên baseline học sâu dùng sáu logits và loss nhị phân theo nhãn, chuyển sigmoid khi suy luận.

Ở baseline đầu tiên, lưu cả dự đoán thô theo ngưỡng và tỷ lệ mâu thuẫn healthy/bệnh. Nếu thêm quy tắc chỉ cho healthy khi không dự đoán bệnh hoặc fallback khi tập nhãn rỗng, phải chọn trên validation, khóa quy tắc và báo cáo riêng ảnh hưởng. Không dùng ngầm hậu xử lý để làm điểm số có vẻ tốt hơn.

Phạm vi chính: phân loại ở mức ảnh, phân tích xử lý ảnh, demo suy luận. Không cam kết xác định vị trí từng vết bệnh, chẩn đoán ngoài thực địa hay ước lượng phần trăm mức độ bệnh. Dữ liệu EDA hiện tại không có mask tổn thương hoặc nhãn mức độ để kiểm chứng các đầu ra đó. Có thể hiển thị vùng ảnh mô hình chú ý như công cụ phân tích, nhưng không xem đó là ground truth bệnh.

## 6. Bốn luồng nghiên cứu cho bốn thành viên

Bốn luồng trả lời bốn câu hỏi phương pháp khác nhau. Tất cả dùng chung bộ chia dữ liệu và bộ đánh giá. Mỗi người sở hữu một luồng từ đọc tài liệu, cài đặt, thí nghiệm đến viết phần báo cáo. Không phân một người chỉ viết báo cáo hoặc chỉ làm giao diện.

| Thành viên | Luồng chính | Câu hỏi kiểm chứng | Sản phẩm cốt lõi |
|---|---|---|---|
| TV1 | Đặc trưng màu–kết cấu và học máy truyền thống | Đặc trưng thiết kế thủ công giải được bài toán đến đâu? | Baseline CPU, ablation từng nhóm đặc trưng |
| TV2 | Cải thiện chất lượng ảnh | Chuẩn hóa sáng/tương phản và lọc có giúp phân biệt bệnh? | Module tiền xử lý, thí nghiệm có/không trên cùng bộ phân loại |
| TV3 | Tách vùng lá và giảm ảnh hưởng nền | Loại bớt nền giúp hay làm mất dấu hiệu bệnh? | Module ROI/mask, kiểm tra thất bại và so sánh ảnh toàn phần |
| TV4 | Học chuyển giao đa nhãn | Đặc trưng học được và cách học đa nhãn cải thiện mức nào? | Baseline CNN chung, mô hình học sâu cuối và phân tích nhãn hiếm |

### Luồng 1 — Đặc trưng thủ công + phân loại đa nhãn

Kiến thức cần nắm: không gian màu RGB/HSV/Lab; histogram chuẩn hóa; kết cấu LBP/GLCM; chuẩn hóa đặc trưng; phân loại one-vs-rest; khác biệt multiclass/multilabel.

Pipeline tối thiểu: ảnh → resize giữ tỷ lệ → histogram HSV và thống kê màu → scaler fit trên train → sáu bộ phân loại logistic one-vs-rest → điểm từng nhãn. Sau đó thêm LBP; SVM tuyến tính là phương án mở rộng, không bắt buộc thử nhiều classifier cùng lúc.

Ba thí nghiệm bắt buộc của luồng: A1 màu; A2 kết cấu; A3 màu + kết cấu, cùng classifier và bộ chia. Tách thời gian trích đặc trưng và huấn luyện. Với ảnh đệm hoặc mask, không để màu phần đệm chi phối histogram. Nếu dùng SVM, phân biệt decision score với xác suất và không áp ngưỡng 0,5 như xác suất khi chưa hiệu chỉnh.

Giả thuyết: kết cấu có thể bổ sung cho màu khi triệu chứng nhỏ hoặc nền gây nhiễu. Rủi ro: histogram toàn ảnh học màu nền; thống kê pixel trung bình có thể bỏ mất vùng bệnh nhỏ. Chưa có bằng chứng EDA đủ để kết luận giả thuyết đúng.

Bàn giao: `01_handcrafted.ipynb`, cấu hình đặc trưng, mô hình/scaler, dự đoán validation và test đúng schema chung, bảng A1–A3, 10–20 ví dụ lỗi được chọn theo quy tắc rõ. Viết phần đặc trưng truyền thống và phân tích ưu/nhược điểm về chất lượng, tốc độ.

### Luồng 2 — Cải thiện chất lượng ảnh

Kiến thức cần nắm: histogram, gamma, cân bằng histogram cục bộ, không gian độ sáng, median/bilateral, tác động của lọc đến biên và vết bệnh nhỏ.

Pipeline tối thiểu: ảnh → biến đổi độ sáng hoặc lọc → resize/chuẩn hóa dùng chung → classifier cố định. Có thể bắt đầu với A3, rồi kiểm chứng biến thể tốt nhất trên baseline CNN B0 do TV4 cung cấp. Luồng này có thể tiến hành độc lập trước khi CNN hoàn thành.

Thiết kế: P0 ảnh gốc; P1 CLAHE trên kênh L của Lab; P2 gamma với danh sách giá trị nhỏ được xác định trước; P3 median hoặc bilateral nhẹ. Chỉ kết hợp các phép đã cho tín hiệu hữu ích riêng lẻ. Giữ nguyên mô hình, split, seed, độ phân giải, lịch học trong mỗi cặp so sánh.

Giả thuyết: chuẩn hóa sáng có thể hữu ích ở ảnh tối nhưng làm biến dạng màu bệnh ở ảnh đủ sáng. Lọc có thể giảm nhiễu nhưng xóa chi tiết bệnh. Phân tích theo nhóm brightness/contrast với ngưỡng chia nhóm xác định từ train. Chỉ gọi đó là phân tích liên hệ; để nói về độ bền với ánh sáng cần thêm phép biến đổi có kiểm soát ở mức đã khóa trước khi đánh giá cuối.

Bàn giao: `02_preprocessing.ipynb`, hàm tiền xử lý dùng được ở train lẫn inference, bảng tham số, ảnh trước/sau, kết quả P0–P3 và thời gian xử lý. Viết phần nguyên lý, ablation và các trường hợp tiền xử lý gây hại.

### Luồng 3 — Tách vùng lá, ROI và nền

Kiến thức cần nắm: threshold theo màu, hình thái học mở/đóng, thành phần liên thông, foreground/background, GrabCut, mask và bounding box.

Pipeline tối thiểu: ảnh → mask khởi tạo bằng màu → xử lý hình thái → vùng quan tâm → classifier cố định. So sánh S0 toàn ảnh; S1 crop theo ROI; S2 ảnh với nền được che. GrabCut với khởi tạo tự động là mở rộng sau khi S1 chạy được. GrabCut cần khởi tạo foreground; một hình chữ nhật cố định có thể thất bại nếu lá chạm mép hoặc có nhiều lá. Nếu dùng chỉnh tay, phải tách rõ thí nghiệm bán tự động khỏi luồng suy luận tự động. [Tài liệu GrabCut của OpenCV](https://docs.opencv.org/4.x/d8/d83/tutorial_py_grabcut.html).

Giả thuyết: giảm nền có thể giúp tập trung vào lá; nhưng vùng bệnh nâu/trắng có thể bị ngưỡng xanh loại bỏ, nền có lá khác hoặc lá chính không ở giữa. Không đồng nhất “pixel xanh” với toàn bộ lá. Đặt quy tắc fallback về ảnh gốc khi mask không hợp lệ; ghi tỷ lệ fallback và thời gian xử lý.

Đánh giá tối thiểu: F1 phân loại cùng backbone, so sánh cùng độ phân giải, bộ ví dụ mask đúng/sai chọn có quy tắc. Nếu muốn báo cáo IoU/Dice, nhóm phải tạo và kiểm tra mask thủ công trên một tập con độc lập; không dùng chính mask thuật toán làm nhãn chuẩn. Phân biệt hiệu quả do giảm nền với hiệu quả do crop phóng to lá bằng đối chứng crop khi có điều kiện.

Bàn giao: `03_leaf_roi.ipynb`, hàm tạo ROI, cấu hình và fallback, bảng S0–S2, ảnh mask và phân tích vùng bệnh bị mất. Viết phần phân đoạn/hình thái và giới hạn của giả định nền.

### Luồng 4 — Học chuyển giao và học đa nhãn

Kiến thức cần nắm: pretrained CNN, frozen backbone/fine-tuning, logits/sigmoid, binary cross entropy, bất cân bằng nhãn, augmentation, chọn ngưỡng và overfitting.

Ưu tiên bàn giao sớm baseline B0: một backbone gọn như ResNet18 pretrained, đầu ra sáu logits, BCEWithLogitsLoss, đầu vào 224 hoặc 256 theo ngân sách chạy thử. Hai cách frozen feature extractor và fine-tuning là cơ sở so sánh; tutorial PyTorch cung cấp nguyên lý này nhưng ví dụ phân lớp trong tutorial cần sửa đầu ra/loss cho bài toán đa nhãn. [PyTorch Transfer Learning](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html).

Thiết kế: D1 frozen backbone; D2 fine-tuning; D3 D2 + trọng số loss tính chỉ từ train. B0 chọn là D2 với cấu hình cơ bản đã khóa để TV2/TV3 dùng đối chứng. Không đồng thời đổi backbone, resolution, loss và augmentation rồi gán toàn bộ cải thiện cho một thành phần.

Mở rộng khi đủ tài nguyên: so 224 với 384 trên cùng backbone; hoặc một backbone thứ hai; chỉ chọn một hướng mở rộng chính. Augmentation hình học nhẹ có thể dùng chung; không ép crop mạnh vì ảnh nhiều lá/triệu chứng cục bộ có nguy cơ đổi nội dung nhãn. Ghi nguồn pretrained weights, checkpoint và phiên bản thư viện để nhóm tái chạy trên Kaggle.

Bàn giao: `04_multilabel_transfer.ipynb`, B0 dùng chung, checkpoint, hàm predict, đường cong train/validation, bảng D1–D3, phân tích từng nhãn và đa nhãn. TV4 chuẩn hóa giao diện mô hình; cả nhóm chịu trách nhiệm demo và tích hợp, không dồn tất cả sang TV4.

## 7. Giao thức thực nghiệm chung — chốt trước khi bốn người chạy

1. **Làm sạch một lần:** lưu danh sách 54 ảnh mâu thuẫn, giữ bản EDA gốc. Kiểm tra gần trùng; thống nhất chính sách và lưu `data_version`.
2. **Chia một lần:** đề xuất train/validation/test nội bộ khoảng 70/15/15, nhóm theo ảnh trùng/gần trùng đã xác nhận, cân bằng nhãn thành phần và kiểm tra số lượng từng tổ hợp. Không dùng stratify trực tiếp trên chuỗi nhãn rồi cho rằng đã bảo đảm nhóm độc lập. Lưu `split_manifest.csv`; cả bốn notebook đọc cùng file, không tự chia lại.
3. **Không đụng test để chọn phương pháp:** train fit model/scaler/weights; validation chọn tham số, epoch, ngưỡng và hậu xử lý. Chỉ sau khi khóa các ứng viên mới mở test nội bộ để làm bảng báo cáo cuối. Nếu có chu kỳ sửa tiếp sau khi xem test, phải ghi rõ tập đó đã trở thành dữ liệu phát triển.
4. **Nhãn và dự đoán:** dùng chung thứ tự sáu nhãn, cùng danh sách ảnh đánh giá. Lưu điểm dự đoán trước ngưỡng. Không âm thầm bỏ ảnh suy luận lỗi; báo lỗi và chạy lại hoặc báo độ bao phủ.
5. **Ngân sách:** mỗi luồng bắt đầu với baseline và ba biến thể chính. Chạy thử để ước lượng GPU/RAM/thời gian; chưa hứa con số giờ khi chưa biết GPU và lịch nhóm. Có thể làm pilot trên cùng tập con train; kết quả cuối dùng cùng full split. Chạy ba seed cho baseline và ứng viên cuối nếu tài nguyên cho phép, báo trung bình ± độ lệch chuẩn; một seed phải ghi là giới hạn.
6. **So sánh công bằng:** TV2/TV3 giữ cố định B0 khi kiểm chứng ảnh hưởng xử lý ảnh. So sánh TV1 và TV4 là so pipeline tổng thể, không diễn giải rằng chênh lệch chỉ do một phép xử lý ảnh.

Metric chính nội bộ đề xuất: **macro-F1** để mọi nhãn có trọng số ngang nhau. Báo cáo kèm micro-F1, samples-F1, precision/recall/F1 và support từng nhãn; thêm kết quả trên nhóm ảnh đa nhãn, thời gian suy luận và dung lượng mô hình. Các cách trung bình này khác nhau; định nghĩa trong [scikit-learn f1_score](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html).

Với mỗi nhãn, F1 = 2TP/(2TP + FP + FN). Macro-F1 lấy trung bình F1 sáu nhãn; micro-F1 cộng TP/FP/FN trước; samples-F1 tính F1 tập nhãn trên từng ảnh rồi lấy trung bình. Cố định `zero_division=0` và ghi rõ. Accuracy thông thường không làm metric chính của bài toán đa nhãn.

Thông tin cuộc thi hiện có ghi “Mean F1”. Chưa xác minh được chính xác cách average từ trang evaluation, nên **không gọi macro-F1 nội bộ là điểm Kaggle**. Nếu nộp Kaggle, xác minh metric chính thức và ghi riêng; không chỉnh ngưỡng theo leaderboard. Tài liệu năm 2021 của nhóm tổ chức là nguồn tham khảo đúng phiên bản dataset: [Plant Pathology 2021 Challenge](https://vision.cornell.edu/se3/wp-content/uploads/2021/09/029.pdf).

## 8. Ghép bốn luồng thành một kết quả nghiên cứu

Trình tự tích hợp: thống nhất dữ liệu → A1–A3 và B0 → P1–P3/S1–S2 trên classifier cố định → chọn ứng viên bằng validation → kiểm tra kết hợp → khóa cấu hình → đánh giá test → demo/báo cáo.

Một phép tiền xử lý tốt nhất và một phép ROI tốt nhất chưa chắc tốt khi ghép. Nếu cả hai có triển vọng, cần bốn ô: B0; B0+P; B0+S; B0+P+S. Dùng cùng split/seed để nhìn tương tác. Nếu một nhánh gây hại, giữ kết quả âm và giải thích; không bắt buộc tích hợp nó vào demo cuối.

Không lấy ensemble bốn phương pháp làm mục tiêu bắt buộc. Chỉ thử khi còn thời gian, các lỗi có tính bổ sung, và chọn trọng số ensemble trên validation. Demo có thể dùng một pipeline đơn giản nhất đạt cân bằng chất lượng và chi phí.

Mỗi lần chạy bàn giao tối thiểu:

```text
run_id/
  config.json             # data/split version, seed, params, pretrained source
  metrics.json            # metric names, split, thresholds, per-label scores
  predictions.csv         # image, p_complex, p_frog_eye_leaf_spot, p_healthy,
                          # p_powdery_mildew, p_rust, p_scab
  thresholds.json         # label order, chosen thresholds, postprocessing
  model_or_checkpoint     # kèm scaler/feature configuration nếu cần
  error_analysis.md       # lý giải lỗi và giới hạn, chưa sửa nhãn tùy tiện
```

TV1 kiểm tra đặc trưng/dữ liệu; TV2 kiểm tra tính nhất quán preprocessing train/inference; TV3 kiểm tra minh họa và fallback; TV4 kiểm tra load model và predict. Một người khác chạy lại notebook của mỗi tác giả trước khi hợp nhất. Mỗi thành viên viết phần phương pháp và thực nghiệm luồng mình, cùng biên tập mở đầu, kết luận và slide.

## 9. Bố cục báo cáo và sản phẩm cần đạt

| Chương | Nội dung cần trả lời | Hình/bảng nên có |
|---|---|---|
| 1. Giới thiệu | Bài toán gì, tại sao khó, phạm vi và mục tiêu nào? | Sơ đồ đầu vào/đầu ra; các câu hỏi nghiên cứu |
| 2. Cơ sở và nghiên cứu liên quan | Đa nhãn, màu, texture, biến đổi ảnh, mask, CNN là gì? | So sánh nguyên lý các nhóm phương pháp, nguồn tham khảo |
| 3. Dữ liệu và giao thức | Dataset có gì, phát hiện mâu thuẫn nào, chia/đánh giá thế nào? | EDA, 27 cặp trùng, thống kê split, định nghĩa metrics |
| 4. Phương pháp | Từng luồng hoạt động và giả định ra sao? | Pipeline và công thức, cấu hình tái lập |
| 5. Thực nghiệm | Phép nào giúp, giúp ở nhãn nào, với chi phí nào? | Bảng chung, ablation, per-label F1, lỗi và ảnh trước/sau |
| 6. Ứng dụng | Cách chạy hệ thống với ảnh đầu vào mới? | Demo, checkpoint, thời gian inference, xử lý lỗi nhập ảnh |
| 7. Kết luận | Câu hỏi nghiên cứu được trả lời đến đâu? | Kết luận có số liệu; giới hạn và hướng tiếp theo |

Demo tối thiểu: nạp ảnh → chạy đúng preprocessing đã huấn luyện → hiển thị ảnh, nhãn và điểm dự đoán → xuất kết quả. Điểm sigmoid hiển thị là điểm mô hình, chưa mặc định là xác suất đã hiệu chuẩn. Có hướng dẫn chạy và ví dụ đúng/sai. Không cần xây website lớn cho phạm vi này.

Tiêu chí hoàn thành nội bộ: cả bốn luồng có baseline/đối chứng; bảng kết quả tính bằng cùng evaluator; không có nhóm trùng xuyên split; tái chạy được model cuối; trình bày rõ ít nhất một kết quả hữu ích và một giới hạn; hoàn thành code, báo cáo, slide. Đây là checklist nhóm đề xuất, không phải rubric mới của giảng viên.

## 10. Mốc làm việc và việc bắt đầu ngay

| Mốc | Điều kiện hoàn tất |
|---|---|
| M0: thống nhất đề cương | Chốt tên, câu hỏi, bốn luồng, yêu cầu riêng của lớp nếu có |
| M1: khóa dữ liệu | Danh sách cách ly, split manifest, evaluator và schema dự đoán |
| M2: baseline chung | A1 và B0 chạy hết; cả nhóm tái hiện được một kết quả |
| M3: nghiên cứu độc lập | Mỗi luồng hoàn tất ba biến thể, ablation và phân tích lỗi |
| M4: tích hợp và đánh giá | Chọn ứng viên bằng validation, khóa pipeline, đánh giá cuối |
| M5: hoàn thiện | Demo tái chạy được, báo cáo thống nhất, slide và luyện bảo vệ |

Ưu tiên ngay: xử lý chính sách 54 ảnh mâu thuẫn; tạo bộ chia dùng chung; lập evaluator và baseline truyền thống/CNN. Chưa nên để bốn người tự chọn bốn kiến trúc, chia dữ liệu riêng rồi so điểm vì như vậy khó rút ra kết luận chung về xử lý ảnh.

Các câu hỏi nhóm cần trả lời khi bảo vệ: Tại sao đa nhãn? Vì sao không dùng 12 tổ hợp làm 12 lớp mặc định? Tại sao cách ly ảnh trùng khác nhãn? Làm sao tránh leakage? CLAHE hoặc mask làm mất tín hiệu bệnh thế nào? F1 được tính ra sao? Lợi ích đến từ preprocessing hay backbone? Nếu phương pháp không cải thiện thì học được gì? Với ảnh ngoài bộ dữ liệu, nhóm có bằng chứng gì và chưa có bằng chứng gì?

## 11. Tài liệu bắt đầu nghiên cứu

- Yêu cầu và cơ sở giảng dạy: `documents/DeCuongMonHoc.pdf`, `Week 2 - XLA-UD.pdf`, `Week_3_1.pptx`, `Week_3_2.pptx`, `Week-4.pptx`.
- Dữ liệu/kết quả hiện tại: `results.zip`; notebook `plant_pathology_2021_eda.ipynb`.
- [Tài liệu challenge 2021 của nhóm tổ chức](https://vision.cornell.edu/se3/wp-content/uploads/2021/09/029.pdf): đặt bài toán và ngữ cảnh nghiên cứu; không dùng điểm trong bài làm kết quả của nhóm.
- [OpenCV GrabCut](https://docs.opencv.org/4.x/d8/d83/tutorial_py_grabcut.html): TV3 đọc giả định khởi tạo và giới hạn.
- [PyTorch transfer learning](https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial.html): TV4 triển khai baseline và chia sẻ với TV2/TV3.
- [scikit-learn F1](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html): cả nhóm thống nhất phép đo trước khi chạy.

Khi đọc mỗi bài, ghi: bài toán/dataset có tương đương không, input–output là gì, giả định nào, split/metric thế nào, ablation gì, chi phí bao nhiêu và có thể tái lập phần nào. Không so trực tiếp accuracy trên PlantVillage với F1 đa nhãn trên FGVC8 như cùng một chuẩn.
