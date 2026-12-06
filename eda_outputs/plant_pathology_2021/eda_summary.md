# Tổng kết EDA — Plant Pathology 2021 / CS406

- Nguồn dữ liệu đang khảo sát: `D:\z_DaiHoc\HK-V\CS406-XulyAnh\code\do_an\dataset\plant-pathology-2021-fgvc8`.
- CSV: 0 dòng; ảnh tìm thấy: 0; ảnh đọc lỗi: 0.
- Train có ảnh và nhãn hợp lệ để phân tích: 0; thiếu ảnh theo CSV: 0.
- MD5: 0 nhóm trùng; 0 nhóm xuyên train/test; 0 nhóm mâu thuẫn nhãn.

## Kết luận về khả năng dùng dữ liệu
- CHƯA ĐỦ BẰNG CHỨNG: chưa có ảnh train với nhãn hợp lệ. Chưa thể kết luận phân bố, chất lượng, hay tính sẵn sàng huấn luyện.

## Đối chiếu đồ án
- Phù hợp hướng phân lớp và ứng dụng thực tiễn: **PHÙ HỢP VỀ ĐỀ TÀI** — Nhận diện bệnh lá táo từ ảnh; có thể giải quyết bài toán thực tiễn.
- Dữ liệu ảnh và nhãn sử dụng được: **CHƯA ĐỦ BẰNG CHỨNG** — 0 ảnh train hợp lệ có nhãn; 0 dòng CSV.
- Toàn vẹn dữ liệu và trùng ảnh: **CẦN XỬ LÝ / BỔ SUNG** — 2 vấn đề đầu vào; 0 ảnh lỗi; 0 nhóm trùng xuyên tập; 0 nhóm mâu thuẫn.
- Áp dụng kỹ thuật xử lý ảnh: **CHƯA KIỂM CHỨNG TRÊN DỮ LIỆU** — Có code đọc ảnh, resize, thống kê pixel; chưa có thực nghiệm chứng minh cải thiện nhận diện.
- Chương trình có chức năng cơ bản của đồ án (5/10): **CHƯA HOÀN THÀNH** — Notebook hiện là EDA; chưa có mô hình và luồng dự đoán bệnh cho ảnh đầu vào.
- Báo cáo đồ án (3/10): **MỘT PHẦN** — EDA cung cấp khảo sát và tổng kết; chưa có báo cáo phương pháp, thực nghiệm, kết luận hoàn chỉnh.
- Slide và trình bày/trả lời câu hỏi (2/10): **CHƯA ĐÁNH GIÁ** — Không thể xác nhận kỹ năng trình bày bằng kiểm tra dataset.
- Rubric riêng của lớp hiện tại: **CẦN ĐỐI CHIẾU THÊM** — Tài liệu đọc được gồm đề cương 2023 và bài giảng; chưa có rubric riêng định lượng dataset/F1.

## Việc nên làm tiếp theo (theo thứ tự)
1. Bổ sung dữ liệu thật nếu thiếu; xử lý data_issues.csv, ảnh lỗi, trùng byte và mâu thuẫn nhãn. Kiểm tra ảnh gần trùng/chụp cùng lá bằng perceptual hash hoặc embedding và duyệt thủ công.
2. Tạo validation từ train có nhãn; chia theo nhóm ảnh trùng/cùng lá và cân bằng đa nhãn. Lưu manifest cùng seed; kiểm tra mỗi nhãn có mẫu ở từng tập. Test Kaggle không thay thế validation.
3. Làm baseline đặc trưng màu/histogram và texture với bộ phân loại đa nhãn; so sánh với mô hình transfer learning dùng sigmoid + binary cross entropy. Không dùng softmax trên tổ hợp nhãn như lựa chọn mặc định.
4. Thực nghiệm có đối chứng: ảnh gốc so với cân bằng sáng/tương phản, lọc nhiễu, resize giữ tỷ lệ. Có thể thử phân đoạn nền nhưng cần kiểm tra không làm mất vùng bệnh; chưa có mask để đánh giá phân đoạn có giám sát.
5. Báo cáo F1 theo từng nhãn, macro/micro/samples F1 với định nghĩa rõ; kiểm chứng cách tính Mean F1 của cuộc thi trước khi so điểm Kaggle. Chọn ngưỡng trên validation, không trên test; đánh giá nhãn hiếm và ảnh đa bệnh.
6. Phân tích lỗi theo bệnh, độ sáng, kích thước, nền và tổ hợp; ghi nhận thời gian chạy, cấu hình, seed, ablation và giới hạn dữ liệu. Hoàn thiện báo cáo cùng demo theo yêu cầu thầy.