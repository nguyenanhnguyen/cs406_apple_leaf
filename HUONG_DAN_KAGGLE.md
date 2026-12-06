# Hướng dẫn chạy đồ án trên Kaggle (nhóm 10, CS406)

## Sơ đồ tổng

```
                          ┌─ 02-M2    ResNet18 ────────────┐──> 04 nộp #2 (B0_resnet18_256)
01 dữ liệu + PP1 (CPU) ───┼─ 02-M3    EfficientNet-B3 ─────┤──> 04 nộp #3 (effb3_384)
   │                      ├─ 02-PAPER ConvNeXt-T (bài báo) ┤──> 04 nộp #4 (tuỳ chọn)
   │                      └─ 02-C     cải tiến nhãn yếu ───┤
   └──> 04 nộp #1 (A3_color_texture)                       │
                                                           v
                              03 lần 1 ──> điền FINAL ──> 02-D (seed) ──> 03 lần 2 ──> 04 nộp #5 (final)
                                                                              └──> tải report/ + final/ về máy
```

- **Đợt 1:** chạy notebook 01 (CPU). Mọi notebook sau đều cần output của nó.
- **Đợt 2:** chạy song song 4 notebook GPU, mỗi tài khoản một notebook. Trong lúc chờ, nộp phương pháp 1.
- **Đợt 3:** M2 hoặc M3 xong thì nộp luôn. Cả 4 notebook xong thì chạy 03 lần 1.
- **Đợt 4:** chạy D, chạy 03 lần 2, nộp bản cuối, tải kết quả về máy.

Ba phương pháp của báo cáo giữa kỳ tương ứng với ba bài nộp thử:

| Bài nộp | Phương pháp |
|---|---|
| #1 | Phương pháp 1: đặc trưng thủ công + SVM |
| #2 | Phương pháp 2: ResNet18 |
| #3 | Phương pháp 3: EfficientNet-B3 |

### Một người, một tài khoản: làm theo thứ tự này

| # | Việc | Loại | Cần xong trước | Ước lượng |
|---|---|---|---|---|
| 1 | Notebook 01 | CPU | Join Competition | 1,5–3 giờ |
| 2 | Notebook 02, chạy thử `DRY_RUN=True`, `LUOT="C"` (chế độ tương tác) | GPU | 1 | 15 phút |
| 3 | Notebook 04, nộp **#1** `A3_color_texture` | CPU | 1 | vài phút |
| 4 | 02-M2 ResNet18 | GPU | 2 | 1–2 giờ |
| 5 | 04, nộp **#2** `B0_resnet18_256` | GPU | 4 | vài phút |
| 6 | 02-M3 EfficientNet-B3 | GPU | 2 | 2–4 giờ |
| 7 | 04, nộp **#3** `effb3_384` | GPU | 6 | vài phút |
| 8 | 02-C cải tiến | GPU | 2 | 4–7 giờ |
| 9 | 02-PAPER ConvNeXt-T | GPU | 2 | 2–4 giờ |
| 10 | 03 lần 1, rồi chọn `FINAL` | CPU | 4, 6, 8, 9 | 30 phút |
| 11 | 02-D seed bản cuối | GPU | 10 | 2–4 giờ |
| 12 | 03 lần 2, xuất `final/` | CPU | 11 | 30 phút |
| 13 | 04, nộp **#5** `final`; tải `report/` và `final/` về máy | GPU | 12 | vài phút |

- *Save Version* chạy nền nên có thể commit liền nhiều bản, Kaggle sẽ chạy song song hoặc xếp hàng theo giới hạn của tài khoản. Bước 3 (CPU) có thể chạy cùng lúc với bước 4 (GPU).
- Tổng GPU ước lượng 12–22 giờ, vừa với hạn mức khoảng 30 giờ/tuần. Nếu hết hạn mức, chờ tuần sau được cấp lại rồi làm tiếp từ bước dang dở.
- Dùng chung một tài khoản nên không cần *Share* notebook.

---

## Bước 0: Chuẩn bị (làm một lần)

1. Mỗi thành viên dùng một tài khoản Kaggle đã **xác minh số điện thoại**. Chưa xác minh thì không bật được GPU và Internet.
2. Mỗi tài khoản vào trang cuộc thi `plant-pathology-2021-fgvc8` và bấm **Join Competition** (Late Submission cũng yêu cầu bước này).
3. **Không cần tạo dataset code.** Mọi hàm dùng chung đã được chép thẳng vào từng notebook, trong các ô bắt đầu bằng `# ===== Hàm dùng chung: ... =====`, đặt ngay trước phần dùng đến chúng. Có lỗi thì sửa ngay tại ô đó trong notebook.
4. **Chia sẻ notebook.** Notebook của tài khoản này chỉ thêm làm input ở tài khoản khác được sau khi đã chia sẻ. Với mỗi notebook vừa tạo: *Share → Add collaborators* → thêm cả nhóm.
5. Lập bảng theo dõi chung (Google Sheet) với các cột: `notebook | tài khoản | version | trạng thái | giờ GPU | điểm Kaggle | ghi chú`.

> Sửa một hàm dùng chung ở notebook nào thì chỉ notebook đó đổi. Nếu hàm đó cũng có ở notebook khác (ví dụ `preprocess_and_resize` có ở 01, 02, 03, 04), hãy sửa giống nhau ở mọi nơi và báo lại để cập nhật `pp_common.py`, file mà demo trên laptop dùng.

---

## Bảng cài đặt từng notebook

| Tên trên Kaggle | Import từ file | Accelerator | Internet | Add Input | Sửa gì trước khi chạy | Tài khoản |
|---|---|---|---|---|---|---|
| `cs406-01-du-lieu` | `01_du_lieu_va_xu_ly_anh.ipynb` | None (CPU) | **On** | competition `plant-pathology-2021-fgvc8` | không | TK1 |
| `cs406-02-m2` | `02_train_cnn.ipynb` | GPU P100/T4 | **On** | notebook `cs406-01-du-lieu`, competition (dự phòng ảnh) | `LUOT = "M2"` | TK1 |
| `cs406-02-m3` | Copy & Edit từ `cs406-02-m2` | GPU | **On** | như trên | `LUOT = "M3"` | TK2 |
| `cs406-02-paper` | Copy & Edit | GPU | **On** | như trên | `LUOT = "PAPER"` | TK3 |
| `cs406-02-c` | Copy & Edit | GPU | **On** | như trên | `LUOT = "C"` | TK4 |
| `cs406-03-danh-gia` | `03_danh_gia_va_phan_tich.ipynb` | None (CPU) | Off | `cs406-01-du-lieu`, `cs406-02-m2`, `-m3`, `-paper`, `-c`, (sau đó thêm `-d`), competition (dự phòng ảnh) | lần 2: `FINAL_RUN`, `KAGGLE_SCORES` | TK1 |
| `cs406-02-d` | Copy & Edit | GPU | **On** | như 02 | `LUOT = "D"`, `FINAL = ...` | TK nào còn giờ |
| `cs406-04-submit` | `04_kaggle_submission.ipynb` | GPU | **Off (bắt buộc)** | competition, `cs406-01-du-lieu`, `cs406-02-m2`, `-m3`, `-paper`, (sau thêm `cs406-03-danh-gia`) | `SUBMIT_RUN` | TK1 |

Cách thêm input là notebook: *Add Input → Notebook Output Files* → tìm tên notebook. Kaggle lấy output của version mới nhất tại thời điểm thêm.

### Input được nạp và tìm như thế nào

Kaggle gắn mỗi input thành một thư mục **chỉ đọc** dưới `/kaggle/input/`. Tên thư mục là tên rút gọn (slug) của input:

```
/kaggle/input/
├── plant-pathology-2021-fgvc8/      competition: train.csv, train_images/, test_images/ (3 ảnh mẫu)
├── cs406-01-du-lieu/                output của notebook 01: split_manifest.csv, images_640/, runs/A1..A3/, ...
├── cs406-02-m2/                     output của 02-M2: runs/B0_resnet18_256/, ...
└── ...
```

Tuỳ phiên bản giao diện, Kaggle có thể lồng thêm một cấp thư mục (ví dụ `competitions/...`). **Code không ghi cứng đường dẫn nào**, nó tự tìm theo tên file:

| Cần gì | Code tìm bằng | Nếu không thấy |
|---|---|---|
| Dữ liệu cuộc thi | thư mục có `train.csv` + `train_images/` | báo lỗi: chưa thêm competition |
| `split_manifest.csv` | quét `/kaggle/input/**`, lấy file mới nhất | báo lỗi: chưa thêm output notebook 01 |
| `images_640/` | cạnh `split_manifest.csv`, kiểm tra đủ từng ảnh | **tự tạo lại** từ ảnh gốc của competition vào `/tmp` (khoảng 10–20 phút CPU, ảnh giống hệt) |
| Kết quả các lượt | mọi `runs/*/preds.csv`; trùng `run_id` thì giữ bản mới nhất | bảng nào thiếu lượt thì để trống |
| Bundle để nộp | thư mục tên `SUBMIT_RUN` có `thresholds.json` | báo lỗi, kèm danh sách bundle đang có |

Ghi chú:
- Output mỗi notebook nằm ở `/kaggle/working/`, và chỉ được lưu khi chạy bằng *Save Version*. Chạy tương tác thì tắt phiên là mất.
- Input là ảnh chụp (snapshot) tại thời điểm thêm. Notebook nguồn chạy version mới thì vào mục Input của notebook đích, bấm cập nhật (biểu tượng ⟳ hoặc *Check for updates*). Không cập nhật thì notebook đích vẫn dùng output cũ.
- Đừng thêm cùng một notebook hai lần ở hai version khác nhau. Nếu `run_id` bị trùng, code giữ bản mới nhất và in cảnh báo.
- Sau khi notebook 01 chạy xong, mở tab *Output* xem `images_640/` có đủ khoảng 18.600 ảnh không. Log của 02 sẽ in rõ đang dùng ảnh từ output 01 hay đã tạo lại.

### Mỗi notebook làm gì và cho ra gì

| Notebook | Nội dung | Output chính | Thời gian (ước lượng thô) |
|---|---|---|---|
| 01 | Kiểm tra ảnh, MD5, ảnh trùng; chia train/val/test theo Sci Rep 2026; minh hoạ tiền xử lý; **phương pháp 1** (A1 màu, A2 kết cấu, A3 kết hợp); sàng lọc tiền xử lý | `split_manifest.csv`, `images_640/`, `figures/`, `runs/A1–A3/` (gồm `model.pkl` và `thresholds.json` để nộp), `preprocess_screening.csv` | 1,5–3 giờ CPU |
| 02-M2 | **Phương pháp 2**: ResNet18 256 px (B0), 384 px, B0 thêm seed 1 và 2 | `runs/B0_resnet18_256/`, `resnet18_384/`, `..._s1/`, `..._s2/` | 1–2 giờ |
| 02-M3 | **Phương pháp 3**: EfficientNet-B3 384 px, 256 px, 384 px tắt tăng cường | `runs/effb3_384/`, `effb3_256/`, `effb3_384_noaug/` | 2–4 giờ |
| 02-PAPER | Tái lập Sci Rep 2026: ConvNeXt-T 400 px, 30 epoch | `runs/paper_convnext_tiny_400/` | 2–4 giờ |
| 02-C | Cải tiến trên gốc `effb3_384`: cắt vùng lá, loss cân bằng, tiền xử lý tốt nhất (tự đọc từ bảng sàng lọc của 01), kết hợp | `runs/best_leafcrop/`, `best_posw/`, `best_pre/`, `best_leafcrop_pre/` | 4–7 giờ |
| 03 | Bảng mọi lượt + khoảng tin cậy, bảng theo câu hỏi nghiên cứu, kiểm định cặp (p-value), seed, F1 từng nhãn so với Sci Rep, ma trận nhầm lẫn, lỗi `complex`, Grad-CAM, bảng điểm Kaggle | `report/` (CSV + PNG cho slide và báo cáo), `final/` (mô hình cho demo và bài nộp cuối) | 20–40 phút |
| 02-D | Bản cuối thêm seed 1 và 2 | `runs/final_s1/`, `final_s2/` | 2–4 giờ |
| 04 | Dự đoán tập test ẩn | `submission.csv`, `submission_info.json` | vài phút |

Thời gian GPU chỉ là ước lượng, chưa đo. Dùng lần chạy thử (DRY_RUN) để xem mỗi epoch mất bao lâu. Mỗi notebook 02 tự dừng an toàn ở `TIME_BUDGET_H = 8.5` giờ. Cấu hình nào chưa kịp chạy sẽ được in ra trong log; chạy tiếp ở một bản copy khác.

Tổng GPU khoảng 12–22 giờ, chia cho 4 tài khoản. Mỗi tài khoản có khoảng 30 giờ/tuần, nên dư nhiều. Để an toàn, mỗi tài khoản chỉ chạy **một** notebook GPU tại một thời điểm.

---

## Trình tự thao tác

### Đợt 1: notebook 01
1. *Create → New Notebook → File → Import Notebook* → chọn `01_du_lieu_va_xu_ly_anh.ipynb` → đặt tên `cs406-01-du-lieu`.
2. Cài đặt theo bảng trên → *Save Version → Save & Run All (Commit)*.
3. Chạy xong, kiểm tra log:
   - dòng `=> Chế độ chia:` phải là **`scirep`**. Nếu là `own`, báo lại trước khi chạy GPU;
   - số ảnh lỗi bằng 0, và có dòng "không có nhóm ảnh trùng nào nằm ở hai tập";
   - có bảng `split_stats` và bảng sàng lọc tiền xử lý.
4. *Share* notebook cho cả nhóm.

### Đợt 2: bốn notebook GPU song song
1. **Chạy thử một lần (TK1):** import `02_train_cnn.ipynb` → bật GPU và Internet → thêm input → sửa `DRY_RUN = True`, `LUOT = "C"` (lượt này đi qua gần hết code: tiền xử lý, cắt lá, các loại loss) → **Run All ở chế độ tương tác**, khoảng 10–15 phút.
   - Ghi lại số giây mỗi epoch, rồi tắt phiên (*Stop session*).
   - Có lỗi thì dán nguyên thông báo cho nhóm hoặc gửi lại để sửa.
2. Sửa lại `DRY_RUN = False`, `LUOT = "M2"`, đặt tên `cs406-02-m2` → *Save Version → Save & Run All* → *Share*.
3. TK2, TK3, TK4 mở `cs406-02-m2` → **Copy & Edit**, đổi tên và `LUOT` (`"M3"`, `"PAPER"`, `"C"`), kiểm tra GPU/Internet/Input → *Save Version → Save & Run All* → *Share*.
4. **Trong lúc chờ:** nộp bài #1 (xem phần "Nộp bài").

### Đợt 3: nộp thử và đánh giá lần 1
1. M2 xong thì nộp bài #2; M3 xong thì nộp bài #3. PAPER xong có thể nộp #4 nếu muốn so điểm Kaggle với bài báo.
2. Cả bốn notebook xong: import `03_danh_gia_va_phan_tich.ipynb` → đặt tên `cs406-03-danh-gia` → thêm đủ input → điền `KAGGLE_SCORES` (điểm các bài đã nộp) → *Save Version*.
3. Từ output của 03, gửi các file sau để cùng chọn bản cuối:
   - `report/all_runs.csv`
   - `kiem_dinh_cap.csv`
   - `f1_tung_nhan_so_sanh.csv`
   - `nham_lan_theo_nhan.png`

   **Quy tắc chọn:** bản cuối là `effb3_384` cộng những cải tiến giúp tăng điểm **trên validation**. Không chọn theo điểm test hay điểm Kaggle.

### Đợt 4: bản cuối
1. Copy & Edit một notebook 02 → `cs406-02-d`:
   - đặt `LUOT = "D"`;
   - điền `FINAL`, ví dụ `FINAL = dict(BEST, preprocess="leafcrop", loss="bce_posw")`;
   - Save Version.
2. Trong `cs406-03-danh-gia`:
   - thêm input `cs406-02-d`;
   - đặt `FINAL_RUN` là run_id bản cuối, ví dụ `"best_leafcrop"`, hoặc `"effb3_384"` nếu không cải tiến nào giúp;
   - điền đủ `KAGGLE_SCORES`;
   - Save Version.

   Lưu ý: run_id `final_s1` / `final_s2` là hai seed phụ để đo độ ổn định. Bản xuất ra `final/` là `FINAL_RUN` với seed 42.
3. Nộp bài #5 với `SUBMIT_RUN = "final"`.
4. Tải về máy từ output của `cs406-03-danh-gia`:
   - `report/` → `do_an\results\`
   - `final/` → `do_an\final\`

   Sau đó chạy thử demo: `python demo/app.py --mode local --final final`.

---

## Nộp bài (Late Submission)

Dùng **một** notebook `cs406-04-submit`, mỗi lần nộp là một version:

| Bài nộp | `SUBMIT_RUN` | Input bắt buộc ngoài competition | Accelerator |
|---|---|---|---|
| #1 Phương pháp 1 | `"A3_color_texture"` | `cs406-01-du-lieu` | None (CPU) |
| #2 Phương pháp 2 | `"B0_resnet18_256"` | `cs406-02-m2` | GPU |
| #3 Phương pháp 3 | `"effb3_384"` | `cs406-02-m3` | GPU |
| #4 Tái lập bài báo (tuỳ chọn) | `"paper_convnext_tiny_400"` | `cs406-02-paper` | GPU |
| #5 Bản cuối | `"final"` | `cs406-03-danh-gia` | GPU |

Các bước:
1. Sửa `SUBMIT_RUN` → kiểm tra **Internet: Off** → *Save Version → Save & Run All*.
2. Chạy xong: trang cuộc thi → *Submit Prediction* → chọn `cs406-04-submit`, **chọn đúng version**, file `submission.csv` → Submit.
3. Kaggle chạy lại notebook trên tập test ẩn, sau vài phút đến khoảng 1 giờ thì có điểm public/private. Ghi điểm vào bảng theo dõi và vào `KAGGLE_SCORES` của notebook 03.

Nếu báo lỗi "Không thấy bundle ...", nghĩa là thiếu input chứa run đó. Dòng lỗi có liệt kê các bundle đang có.

---

## Mỗi kết quả trả lời câu hỏi nào

| Câu hỏi | Lấy từ | Bảng hoặc hình trong `report/` |
|---|---|---|
| Q1: Đặc trưng thủ công so với CNN | 01 (A1–A3) + M2 (B0) | `rq_Q1...csv`, `kiem_dinh_cap.csv` |
| Q2/Q3: Kiến trúc hay độ phân giải | M2 + M3 (bảng 2×2) | `rq_Q2_Q3...csv`, `kiem_dinh_cap.csv` |
| Tăng cường dữ liệu có giúp không | M3 (`effb3_384` so với `_noaug`) | `rq_Tang_cuong...csv` |
| So với bài báo cùng dữ liệu | PAPER + Table 8 Sci Rep 2026 | `f1_tung_nhan_so_sanh.csv`, `f1_tung_nhan.png` |
| Cải tiến nhãn yếu (`complex`, `frog_eye`) | C (ablation) | `rq_Cai_tien...csv`, `kiem_dinh_cap.csv` |
| Độ ổn định | M2 (seed của B0) + D | `seeds.csv` |
| Mô hình sai ở đâu, vì sao | 03 | `nham_lan_theo_nhan.png`, `loi_complex_*.png`, `gradcam_complex.png`, `loi_theo_do_sang.csv` |
| Thứ hạng trên Kaggle | 04 | `kaggle_scores.csv` |

## Cần gửi lại sau mỗi đợt
- **Sau 01:** chế độ chia; số ảnh lỗi, trùng, bị loại; bảng `split_stats`; bảng sàng lọc tiền xử lý.
- **Sau lần chạy thử:** số giây mỗi epoch, hoặc thông báo lỗi.
- **Sau đợt 2 và 3:** các bảng của 03 lần 1 và điểm Kaggle của bài #1–#3.
- **Sau đợt 4:** thư mục `report/` → chuyển sang làm slide và kịch bản thuyết trình, rồi viết báo cáo.
