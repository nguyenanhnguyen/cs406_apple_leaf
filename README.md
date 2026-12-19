# CS406 – Phân loại đa nhãn bệnh lá táo (Plant Pathology 2021 – FGVC8)

Mỗi ảnh lá táo có thể mang một hoặc nhiều nhãn trong 6 nhãn: `healthy`, `scab`, `frog_eye_leaf_spot`, `rust`, `complex`, `powdery_mildew`. Nhóm so sánh 3 phương pháp, từ đặc trưng thủ công đến CNN, và phân tích yếu tố nào thực sự giúp ích.

- Dữ liệu: 18.632 ảnh train của [cuộc thi trên Kaggle](https://www.kaggle.com/competitions/plant-pathology-2021-fgvc8).
- Chia tập theo bài báo [Sci Rep 2026](https://www.nature.com/articles/s41598-026-50175-0) (file chia tập lấy từ [repo GitHub của tác giả](https://github.com/soroushtou/Plant-Pathology-2021---MultiLabel-Dataset)), nên so sánh được trực tiếp với bài báo.
  - Train 13.005 / val 1.858 / test 3.727 ảnh.
  - Loại 42 ảnh: 32 ảnh trùng nhau nhưng nhãn mâu thuẫn, 10 ảnh trùng với tập test.
- Độ đo chính: **sample-wise F1**, kèm macro-F1 và F1 từng nhãn.
- Ngưỡng của từng nhãn được chọn trên val rồi giữ cố định khi đánh giá trên test.

## Kết quả chính

| Phương pháp | Mô hình | Test sample-F1 | Kaggle Public | Kaggle Private |
|---|---|---|---|---|
| M1 – Đặc trưng màu + kết cấu + SVM | `A3_color_texture` | 0,633 | 0,426 | 0,422 |
| M2 – CNN ResNet18, 256 px | `B0_resnet18_256` | 0,915 | 0,781 | 0,794 |
| M3 – CNN EfficientNet-B3, 384 px | `effb3_384` (**mô hình cuối**) | **0,935** (3 seed: 0,933 ± 0,003) | 0,786 | **0,823** |
| Tái lập Sci Rep (ConvNeXt-T, 400 px) | `paper_convnext_tiny_400` | 0,931 | – | – |

Top Private của cuộc thi là 0,883.

**Kết luận:**
- **CNN vượt hẳn đặc trưng thủ công:** +0,28 sample-F1.
- **Có ý nghĩa thống kê** (paired bootstrap, p < 0,05):
  - tăng độ phân giải 256 → 384 px: +0,011;
  - EfficientNet-B3 so với ResNet18: +0,009;
  - tăng cường dữ liệu: +0,009.
- **Hai cải tiến không giúp, có xu hướng giảm nhẹ** (−0,005 đến −0,006, cỡ 1,5 lần độ lệch giữa các seed):
  - tiền xử lý CLAHE;
  - loss cân bằng nhãn (`bce_posw`).
- **CLAHE chỉ giúp SVM.** Cắt vùng lá theo ngưỡng màu thất bại (thành công 0,3% ảnh), vì nền ảnh cũng màu xanh.
- **`complex` là nhãn khó nhất:** F1 ≈ 0,74.
- **Ảnh đa nhãn khó hơn hẳn ảnh đơn nhãn:** sample-F1 0,70 so với 0,95.
- **Điểm giảm mạnh trên tập test ẩn của Kaggle:** 0,93 → 0,82, do khác điều kiện chụp. SVM bị ảnh hưởng nặng hơn CNN.
- **Độ lệch giữa các seed:** khoảng 0,002–0,003. Chênh lệch nào nhỏ hơn mức này coi như bằng nhau.

## Quy trình

```
01 (CPU) ──► 02 (GPU, mỗi lượt một bản sao) ──► 03 (CPU) ──► results/
   │                    │                                  │
   └────────────────────┴──────────────► 04 (nộp Kaggle) ◄─┘
```

## Hướng dẫn từng file

### Notebook chính (chạy trên Kaggle theo thứ tự)

| File | Làm gì | Input trên Kaggle | Cài đặt |
|---|---|---|---|
| `01_du_lieu_va_xu_ly_anh.ipynb` | Kiểm tra dữ liệu (ảnh lỗi, ảnh trùng), chia tập theo Sci Rep, thu nhỏ ảnh về 640 px (`images_640/`), so sánh các phép tiền xử lý, chạy **M1** (SVM A1/A2/A3) | Competition | CPU, Internet **On** (tải file chia tập của bài báo) |
| `02_train_cnn.ipynb` | Train CNN theo **lượt**, chọn bằng `LUOT` (xem bảng bên dưới) | Competition + output `cs406_01` | GPU, Internet On. Chạy thử với `DRY_RUN = True` trước |
| `03_danh_gia_va_phan_tich.ipynb` | Đánh giá mọi mô hình trên test: khoảng tin cậy, kiểm định cặp, độ ổn định theo seed, so với bài báo, phân tích lỗi, Grad-CAM. Xuất `report/` và `final/` | Output 01 + mọi bản 02 + competition | CPU là đủ |
| `04_kaggle_submission.ipynb` | Tạo `submission.csv` cho mô hình chọn bằng `SUBMIT_RUN` | Competition + notebook chứa mô hình (01 cho SVM, 02 cho CNN) | Internet **Off** (bắt buộc), GPU cho CNN |

Các lượt của notebook 02 (mỗi lượt là một bản sao notebook riêng, ví dụ `cs406_02_M3`):

| `LUOT` | Mô hình | Mục đích |
|---|---|---|
| `M2` | `B0_resnet18_256`, `resnet18_384`, `B0_resnet18_256_s1/_s2` | ResNet18, độ phân giải, độ dao động theo seed |
| `M3` | `effb3_384`, `effb3_256`, `effb3_384_noaug` | EfficientNet-B3, độ phân giải, tăng cường dữ liệu |
| `PAPER` | `paper_convnext_tiny_400` | Tái lập bài báo |
| `C` | `best_posw`, `best_pre` | Thử cải tiến trên `effb3_384` |
| `D` | `final_s1`, `final_s2` | Mô hình cuối với thêm 2 seed |

Cách đọc tên mô hình:
- `effb3` / `resnet18` / `convnext_tiny`: kiến trúc.
- `256` / `384` / `400`: kích thước ảnh (px).
- `_s1`, `_s2`: seed khác.
- `_noaug`: không tăng cường dữ liệu.
- `best_pre`: thêm CLAHE.
- `best_posw`: loss cân bằng.

Mỗi mô hình được lưu thành thư mục `runs/<tên>/` (`best.pt` hoặc `model.pkl`, cùng `thresholds.json`). Notebook 04 tự tìm thư mục này trong input theo tên.

### Code và demo

| File | Nội dung |
|---|---|
| `pp_common.py` | Nguồn của mọi hàm dùng chung: đọc ảnh, tiền xử lý, đặc trưng, độ đo, chọn ngưỡng, bootstrap, nạp mô hình. Các notebook đã **chép sẵn** các hàm cần thiết (ô `# ===== Hàm dùng chung ... =====`), nên không cần upload file này lên Kaggle. Nếu sửa hàm trong notebook, nhớ sửa giống vậy ở đây. |
| `demo/app.py`, `demo/index.html` | Web demo: tải ảnh lá lên, xem nhãn dự đoán, xác suất và ngưỡng. Chạy: `cd demo` → `pip install -r requirements.txt` → `python app.py --mode local --final ../results/final`, rồi mở http://127.0.0.1:7860 |

### Kết quả (`results/` – output của notebook 03)

| File | Dùng cho |
|---|---|
| `report/all_runs.csv` | Bảng tổng mọi mô hình: val/test, CI, F1 từng nhãn, thời gian train |
| `report/rq_*.csv` | Bảng riêng cho từng câu hỏi nghiên cứu (Q1 đặc trưng thủ công vs CNN, Q2/Q3 kiến trúc × độ phân giải, tăng cường dữ liệu, tái lập Sci Rep, ablation) |
| `report/kiem_dinh_cap.csv` | Kiểm định cặp: chênh lệch, khoảng tin cậy, p-value |
| `report/seeds.csv` | Trung bình ± độ lệch chuẩn theo seed |
| `report/f1_tung_nhan_so_sanh.csv`, `f1_tung_nhan.png` | F1 từng nhãn so với bài báo |
| `report/kaggle_scores.csv` | Điểm Kaggle so với val/test |
| `report/nham_lan_theo_nhan.*`, `loi_complex_*.png`, `gradcam_complex.png`, `loi_theo_do_sang.csv` | Phân tích lỗi, Grad-CAM, ảnh hưởng của độ sáng |
| `final/` | Mô hình cuối (`effb3_384`): `model.pt`, `thresholds.json`, `config.json`, `metrics.json`, ảnh mẫu cho demo |

### Khác

| File | Nội dung |
|---|---|
| `plant_pathology_2021_eda.ipynb`, `eda_outputs/` | Khám phá dữ liệu ban đầu: phân bố nhãn, đồng xuất hiện nhãn, ảnh trùng |
| `xem_anh_theo_nhan.ipynb` | Xem nhanh ảnh mẫu theo từng nhãn |
| `slide_assets/` | Hình dùng cho slide |
| `DINH_HUONG_DO_AN_CS406.md` | Định hướng và câu hỏi nghiên cứu ban đầu của đồ án |
| `CS406.pptx`, `script_CS406.docx` | Slide và kịch bản thuyết trình |

## Chạy lại từ đầu trên Kaggle

1. **01:** Import notebook, thêm competition, CPU + Internet On, rồi *Save & Run All (Commit)*. Mất khoảng 1,2 giờ.
2. **02:** Import notebook, thêm competition và output `cs406_01`, GPU + Internet On.
   - Với mỗi lượt: *Copy & Edit*, đổi `LUOT`, rồi commit.
   - Thời gian mỗi lượt khoảng 1–3,5 giờ. Tổng cả 5 lượt khoảng 17 giờ GPU.
3. **03:** Thêm output 01 và mọi bản 02, rồi commit (khoảng 15 phút). Tải `report/` và `final/` về `results/`.
4. **04:** Thêm notebook chứa mô hình, đặt `SUBMIT_RUN`, Internet Off, rồi *Submit to competition*.

Lưu ý:
- Chỉ output của bản **commit** mới được lưu và dùng được làm input. Chạy *Run All* trong editor thì không.
- Input gắn từ notebook khác là bản chụp của một version cụ thể. Nếu notebook nguồn chạy lại, phải cập nhật version của input.

## Tài liệu tham khảo

- **Cuộc thi:** [Plant Pathology 2021 – FGVC8 (Kaggle)](https://www.kaggle.com/competitions/plant-pathology-2021-fgvc8). Nguồn dữ liệu, metric Mean F1, tập test ẩn.
- **Tài liệu của nhóm tổ chức:** [Plant Pathology 2021 Challenge (FGVC8, CVPR 2021)](https://vision.cornell.edu/se3/wp-content/uploads/2021/09/029.pdf). Mô tả bộ dữ liệu 2021; top Private của cuộc thi là 0,883.
- **Bộ dữ liệu 2020:** [Thapa et al., 2020 – The Plant Pathology Challenge 2020 data set](https://doi.org/10.1002/aps3.11390). Phiên bản trước của bộ dữ liệu.
- **Bài báo được tái lập:** [Toutounchian et al., *Deep learning for apple leaf disease diagnosis: a comparative study with CNNs and transformers*, Sci Rep 16:24134 (2026)](https://www.nature.com/articles/s41598-026-50175-0). Nguồn của cách chia tập, cấu hình ConvNeXt-T và bảng F1 từng nhãn (Table 8).
- **Repo chia tập của bài báo:** [soroushtou/Plant-Pathology-2021---MultiLabel-Dataset](https://github.com/soroushtou/Plant-Pathology-2021---MultiLabel-Dataset). Notebook 01 tải file chia tập từ đây.
- **Bài tham khảo thêm:** [Vora & Padalia, 2022 – An Ensemble of CNNs to Detect Foliar Diseases in Apple Plants (arXiv:2210.00298)](https://arxiv.org/abs/2210.00298). Kết quả trên cùng bộ dữ liệu nhưng tự chia tập riêng, nên chỉ dùng để tham khảo.
