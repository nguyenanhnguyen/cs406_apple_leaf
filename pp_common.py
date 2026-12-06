# -*- coding: utf-8 -*-
"""
pp_common.py - Code dùng chung cho đồ án CS406, Plant Pathology 2021 (FGVC8).

demo/app.py import file này. Notebook 01-04 KHÔNG import: các hàm cần thiết được chép thẳng vào
từng notebook (build_nb.py), nên trên Kaggle không cần dataset code. Sửa hàm trong notebook nào
thì nhớ chép lại vào đây để demo dùng đúng cùng code. Nội dung:
  * thứ tự 6 nhãn, chuyển chuỗi nhãn <-> vector 0/1
  * đọc/resize ảnh và các phép tiền xử lý (train và suy luận dùng cùng một hàm)
  * đặc trưng thủ công (màu, kết cấu) cho phương pháp 1
  * độ đo, chọn ngưỡng trên validation, bootstrap và kiểm định cặp (p-value)
  * định dạng file dự đoán của mỗi lượt chạy, nạp mô hình, Grad-CAM

Module không import torch/timm/sklearn/skimage ở đầu file để nhẹ và import được ở mọi nơi;
hàm nào cần các thư viện đó sẽ import bên trong hàm.
"""
import glob
import hashlib
import io
import json
import os
import time

import cv2
import numpy as np
import pandas as pd
from PIL import Image

# ----------------------------------------------------------------------------
# Hằng số chung
# ----------------------------------------------------------------------------
LABELS = ["healthy", "scab", "frog_eye_leaf_spot", "rust", "complex", "powdery_mildew"]
N_LABELS = len(LABELS)
PROB_COLS = ["p_" + l for l in LABELS]
RESIZE_LONG = 640  # cạnh dài của bộ ảnh resize sẵn (notebook 01)
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
SEARCH_ROOTS = ("/kaggle/input", "/kaggle/working")
THR_GRID = np.round(np.arange(0.05, 0.951, 0.01), 2)


# ----------------------------------------------------------------------------
# Nhãn
# ----------------------------------------------------------------------------
def labels_to_vec(s):
    """'scab frog_eye_leaf_spot' -> vector 0/1 theo thứ tự LABELS."""
    v = np.zeros(N_LABELS, dtype=np.int8)
    for t in str(s).split():
        if t not in LABELS:
            raise ValueError(f"Nhãn lạ: {t!r}")
        v[LABELS.index(t)] = 1
    return v


def vec_to_labels(v):
    return " ".join(l for l, x in zip(LABELS, v) if x)


def labels_matrix(seq):
    seq = list(seq)
    if not seq:
        return np.zeros((0, N_LABELS), dtype=np.int8)
    return np.stack([labels_to_vec(s) for s in seq]).astype(np.int8)


def combo_string(s):
    return " ".join(sorted(str(s).split()))


# ----------------------------------------------------------------------------
# Tìm file trên Kaggle / máy local
# ----------------------------------------------------------------------------
def find_files(name, roots=SEARCH_ROOTS):
    """Tìm mọi file `name` dưới các thư mục gốc, mới nhất trước."""
    out = set()
    for r in roots:
        if r and os.path.isdir(r):
            out.update(os.path.abspath(p) for p in glob.glob(os.path.join(r, "**", name), recursive=True))
    return sorted(out, key=os.path.getmtime, reverse=True)


def find_competition_dir(extra=()):
    """Thư mục chứa train.csv + train_images của cuộc thi."""
    cands = [p for p in extra if p]
    cands += ["/kaggle/input/plant-pathology-2021-fgvc8",
              "/kaggle/input/competitions/plant-pathology-2021-fgvc8",
              "dataset/plant-pathology-2021-fgvc8", "../dataset/plant-pathology-2021-fgvc8"]
    for d in cands:
        if os.path.isfile(os.path.join(d, "train.csv")) and os.path.isdir(os.path.join(d, "train_images")):
            return os.path.abspath(d)
    for p in find_files("train.csv", roots=("/kaggle/input",)):
        d = os.path.dirname(p)
        if os.path.isdir(os.path.join(d, "train_images")):
            return d
    raise FileNotFoundError("Không tìm thấy dữ liệu cuộc thi (train.csv + train_images). "
                            "Trên Kaggle: Add Input -> Competition 'plant-pathology-2021-fgvc8'.")


def find_image_dir(manifest_path, folder="images_640"):
    """Thư mục ảnh resize đi kèm split_manifest.csv (output của notebook 01)."""
    d = os.path.join(os.path.dirname(manifest_path), folder)
    if os.path.isdir(d):
        return d
    for r in SEARCH_ROOTS:
        hits = glob.glob(os.path.join(r, "**", folder), recursive=True)
        hits = [h for h in hits if os.path.isdir(h)]
        if hits:
            return hits[0]
    raise FileNotFoundError(f"Không tìm thấy thư mục {folder}. Hãy Add Input output của notebook 01.")


def mp_pool(n=None):
    """Pool đa tiến trình, ưu tiên kiểu 'fork' (Linux/Kaggle) để hàm định nghĩa ngay trong notebook
    vẫn dùng được ở tiến trình con."""
    import multiprocessing as mp
    ctx = mp.get_context("fork") if "fork" in mp.get_all_start_methods() else mp.get_context()
    return ctx.Pool(n or os.cpu_count() or 2)


def ensure_image_dir(manifest_path, names, folder="images_640", n_workers=None):
    """Thư mục ảnh 640 px có đủ mọi ảnh trong `names`.
    Ưu tiên images_640 trong output notebook 01; nếu thiếu (hoặc output không giữ đủ file) thì tạo lại
    từ dữ liệu cuộc thi vào thư mục tạm, cùng hàm process_original nên ảnh giống hệt (cần Add Input competition)."""
    import tempfile
    names = list(dict.fromkeys(names))
    try:
        d = find_image_dir(manifest_path, folder)
        miss = [n for n in names if not os.path.isfile(os.path.join(d, n))]
        if not miss:
            print(f"Ảnh: {d} (đủ {len(names)} ảnh, lấy từ output notebook 01)")
            return d
        print(f"[lưu ý] {d} thiếu {len(miss)}/{len(names)} ảnh -> tạo lại từ dữ liệu cuộc thi")
    except FileNotFoundError:
        print("[lưu ý] input không có images_640 -> tạo lại từ dữ liệu cuộc thi")
    comp = find_competition_dir()
    out = os.path.join(tempfile.gettempdir(), folder)
    os.makedirs(out, exist_ok=True)
    todo = [n for n in names if not os.path.isfile(os.path.join(out, n))]
    jobs = [(os.path.join(comp, "train_images", n), os.path.join(out, n), RESIZE_LONG, JPEG_QUALITY) for n in todo]
    t0 = time.time()
    with mp_pool(n_workers) as pool:
        errs = [r for r in pool.imap_unordered(process_original, jobs, chunksize=32) if r[-1]]
    if errs:
        raise RuntimeError(f"{len(errs)} ảnh lỗi khi tạo lại, ví dụ: {errs[:3]}")
    print(f"Đã tạo {len(todo)} ảnh vào {out} trong {time.time() - t0:.0f}s")
    return out


# ----------------------------------------------------------------------------
# Đọc / resize ảnh
# ----------------------------------------------------------------------------
def resize_long(img, long=RESIZE_LONG):
    """Thu nhỏ để cạnh dài = `long`, giữ tỉ lệ. Ảnh nhỏ hơn thì giữ nguyên."""
    h, w = img.shape[:2]
    s = long / float(max(h, w))
    if s >= 1.0:
        return np.ascontiguousarray(img)
    size = (max(1, int(round(w * s))), max(1, int(round(h * s))))
    return cv2.resize(img, size, interpolation=cv2.INTER_AREA)


def read_rgb(path):
    """Đọc ảnh RGB uint8 (dùng cho ảnh đã resize sẵn)."""
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        raise IOError(f"Không đọc được ảnh: {path}")
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def read_original(src, long=RESIZE_LONG):
    """Đọc ảnh gốc (đường dẫn hoặc bytes) nhanh bằng PIL draft rồi resize cạnh dài về `long`.
    Notebook 01, notebook 04 và demo đều đi qua hàm này nên ảnh vào mô hình nhất quán."""
    if isinstance(src, (bytes, bytearray)):
        src = io.BytesIO(src)
    with Image.open(src) as im:
        im.draft("RGB", (long, long))
        arr = np.asarray(im.convert("RGB"))
    return resize_long(arr, long)


JPEG_QUALITY = 92  # chất lượng JPEG của images_640 (notebook 01)


def jpeg_roundtrip(img, quality=JPEG_QUALITY):
    """Nén rồi giải nén JPEG trong bộ nhớ - giống hệt cách ảnh images_640 được ghi ra."""
    ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, int(quality)])
    if not ok:
        raise IOError("cv2.imencode thất bại")
    return cv2.cvtColor(cv2.imdecode(buf, cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def read_like_train(src, long=RESIZE_LONG, quality=JPEG_QUALITY):
    """Ảnh gốc -> đúng như ảnh trong images_640 mà mô hình đã học (resize cạnh dài + nén JPEG).
    Dùng ở notebook 04 để ảnh test ẩn đi qua cùng đường ống với lúc train."""
    return jpeg_roundtrip(read_original(src, long), quality)


def process_original(args):
    """Worker notebook 01: đọc ảnh gốc, tính MD5 trên bytes, (tuỳ chọn) ghi bản resize.
    args = (src, dst_or_None, long, jpeg_quality). Trả (tên, md5, W, H, lỗi)."""
    src, dst, long, quality = args
    name = os.path.basename(src)
    try:
        with open(src, "rb") as f:
            data = f.read()
        md5 = hashlib.md5(data).hexdigest()
        with Image.open(io.BytesIO(data)) as im0:
            W, H = im0.size
        if dst:
            img = read_original(data, long)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            ok = cv2.imwrite(dst, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, int(quality)])
            if not ok:
                raise IOError("cv2.imwrite thất bại")
        return name, md5, W, H, None
    except Exception as e:  # ghi lỗi, không bỏ qua âm thầm
        return name, None, None, None, f"{type(e).__name__}: {e}"


# ----------------------------------------------------------------------------
# Tiền xử lý ảnh (ảnh RGB uint8)
# ----------------------------------------------------------------------------
def clahe_lab(img, clip=2.0, tile=8):
    """CLAHE trên kênh L của không gian Lab, giữ nguyên màu (a, b)."""
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile)).apply(l)
    return cv2.cvtColor(cv2.merge([l, a, b]), cv2.COLOR_LAB2RGB)


def gamma_auto(img, target=0.5, lo=0.6, hi=1.6):
    """Gamma tự động đưa độ sáng trung bình (kênh V) về `target`; gamma bị kẹp trong [lo, hi]."""
    v = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)[..., 2].mean() / 255.0
    v = min(max(v, 1e-3), 0.999)
    g = float(np.clip(np.log(target) / np.log(v), lo, hi))
    lut = np.clip(((np.arange(256) / 255.0) ** g) * 255.0, 0, 255).astype(np.uint8)
    return cv2.LUT(img, lut)


def gray_world(img):
    """Cân bằng trắng Gray-World: đưa trung bình 3 kênh về bằng nhau."""
    f = img.astype(np.float32)
    m = f.reshape(-1, 3).mean(0)
    g = m.mean() / np.maximum(m, 1e-3)
    return np.clip(f * g, 0, 255).astype(np.uint8)


def bilateral(img, d=7, sigma_color=40, sigma_space=7):
    return cv2.bilateralFilter(img, d, sigma_color, sigma_space)


def median(img, k=3):
    return cv2.medianBlur(img, k)


def leaf_mask(img, min_frac=0.08, max_frac=0.97):
    """Mặt nạ lá chính theo ngưỡng HSV (xanh-vàng-nâu) + hình thái học + thành phần lớn nhất.
    Trả (mask uint8, stats) hoặc None khi mask không hợp lệ (quá nhỏ / gần như toàn ảnh)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= 10) & (h <= 95) & (s >= 35) & (v >= 35)).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k, iterations=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return None
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    frac = stats[i, cv2.CC_STAT_AREA] / float(m.size)
    if frac < min_frac or frac > max_frac:
        return None
    return (lab == i).astype(np.uint8), stats[i]


def leaf_crop(img, margin=0.06, return_info=False):
    """Cắt khung bao lá chính (có lề). Mask không hợp lệ hoặc khung gần bằng cả ảnh
    -> fallback giữ nguyên ảnh gốc. return_info=True trả thêm cờ đã-cắt."""
    r = leaf_mask(img)
    cropped = False
    out = img
    if r is not None:
        _, st = r
        x, y = int(st[cv2.CC_STAT_LEFT]), int(st[cv2.CC_STAT_TOP])
        w, h = int(st[cv2.CC_STAT_WIDTH]), int(st[cv2.CC_STAT_HEIGHT])
        H, W = img.shape[:2]
        mx, my = int(w * margin), int(h * margin)
        x0, y0, x1, y1 = max(0, x - mx), max(0, y - my), min(W, x + w + mx), min(H, y + h + my)
        if (x1 - x0) * (y1 - y0) <= 0.95 * W * H:
            out, cropped = img[y0:y1, x0:x1], True
    return (out, cropped) if return_info else out


PREPROCESS_FUNCS = {
    "none": lambda x: x,
    "clahe": clahe_lab,
    "gamma": gamma_auto,
    "grayworld": gray_world,
    "bilateral": bilateral,
    "median": median,
    "leafcrop": leaf_crop,
}


def apply_preprocess(img, spec="none"):
    """spec: tên phép hoặc chuỗi nối bằng '+', áp dụng theo thứ tự, vd 'leafcrop+clahe'."""
    for name in str(spec or "none").split("+"):
        name = name.strip()
        if name not in PREPROCESS_FUNCS:
            raise ValueError(f"Phép tiền xử lý lạ: {name!r}. Có: {list(PREPROCESS_FUNCS)}")
        img = PREPROCESS_FUNCS[name](img)
    return np.ascontiguousarray(img)


def preprocess_and_resize(img, spec, size):
    """Tiền xử lý rồi resize về size x size (uint8). Dùng chung cho train, đánh giá, suy luận."""
    img = apply_preprocess(img, spec)
    h, w = img.shape[:2]
    interp = cv2.INTER_AREA if (h > size or w > size) else cv2.INTER_LINEAR
    return cv2.resize(img, (int(size), int(size)), interpolation=interp)


def to_model_input(img, spec, size):
    """Ảnh RGB uint8 -> mảng CHW float32 đã chuẩn hoá ImageNet."""
    x = preprocess_and_resize(img, spec, size).astype(np.float32) / 255.0
    x = (x - IMAGENET_MEAN) / IMAGENET_STD
    return np.ascontiguousarray(x.transpose(2, 0, 1))


# ----------------------------------------------------------------------------
# Đặc trưng thủ công (phương pháp 1)
# ----------------------------------------------------------------------------
COLOR_DIM = 76    # hist HSV(18+8+8) + Lab(8+8+8) + mean/std của RGB, HSV, Lab
TEXTURE_DIM = 46  # LBP uniform (P8R1: 10, P16R2: 18) + GLCM 6 thuộc tính x 3 khoảng cách


def color_features(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    feats = []
    for ch, bins, rng in [(hsv[..., 0], 18, (0, 180)), (hsv[..., 1], 8, (0, 256)), (hsv[..., 2], 8, (0, 256)),
                          (lab[..., 0], 8, (0, 256)), (lab[..., 1], 8, (0, 256)), (lab[..., 2], 8, (0, 256))]:
        hst = np.histogram(ch, bins=bins, range=rng)[0].astype(np.float32)
        feats.append(hst / max(hst.sum(), 1.0))
    for sp in (img, hsv, lab):
        f = sp.reshape(-1, 3).astype(np.float32) / 255.0
        feats.append(f.mean(0))
        feats.append(f.std(0))
    return np.concatenate(feats).astype(np.float32)


def texture_features(img):
    from skimage.feature import graycomatrix, graycoprops, local_binary_pattern
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    feats = []
    for P, R in ((8, 1), (16, 2)):
        lbp = local_binary_pattern(g, P, R, method="uniform")
        hst = np.histogram(lbp, bins=P + 2, range=(0, P + 2))[0].astype(np.float32)
        feats.append(hst / max(hst.sum(), 1.0))
    q = (g // 8).astype(np.uint8)  # 32 mức xám
    glcm = graycomatrix(q, distances=[1, 2, 4], angles=[0, np.pi / 4, np.pi / 2, 3 * np.pi / 4],
                        levels=32, symmetric=True, normed=True)
    for prop in ("contrast", "dissimilarity", "homogeneity", "energy", "correlation", "ASM"):
        feats.append(graycoprops(glcm, prop).mean(axis=1).astype(np.float32))
    return np.nan_to_num(np.concatenate(feats)).astype(np.float32)


HANDCRAFTED_SLICES = {"color": slice(0, COLOR_DIM),
                      "texture": slice(COLOR_DIM, COLOR_DIM + TEXTURE_DIM),
                      "color+texture": slice(0, COLOR_DIM + TEXTURE_DIM)}


def handcrafted_from_array(img, spec="none", size=256):
    """Vector đặc trưng màu + kết cấu (COLOR_DIM + TEXTURE_DIM) của một ảnh RGB."""
    img = preprocess_and_resize(img, spec, size)
    return np.concatenate([color_features(img), texture_features(img)])


def handcrafted_features(args):
    """Worker notebook 01. args = (đường dẫn ảnh resize, spec tiền xử lý, size).
    Trả (vector COLOR_DIM + TEXTURE_DIM, lỗi)."""
    path, spec, size = args
    try:
        return handcrafted_from_array(read_rgb(path), spec, size), None
    except Exception as e:
        return None, f"{os.path.basename(path)}: {type(e).__name__}: {e}"


# ----------------------------------------------------------------------------
# Độ đo (zero_division = 0, khớp sklearn)
# ----------------------------------------------------------------------------
def _as01(a):
    return (np.asarray(a) > 0).astype(np.int64)


def _f1(tp, fp, fn):
    tp, fp, fn = (np.asarray(x, dtype=float) for x in (tp, fp, fn))
    d = 2 * tp + fp + fn
    return np.where(d > 0, 2 * tp / np.where(d > 0, d, 1), 0.0)


def _div(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return np.where(b > 0, a / np.where(b > 0, b, 1), 0.0)


def label_counts(Y, P, w=None):
    """TP, FP, FN, TN theo từng nhãn; w = trọng số từng ảnh (dùng cho bootstrap)."""
    Y, P = _as01(Y), _as01(P)
    W = (np.ones(len(Y)) if w is None else np.asarray(w, dtype=float))[:, None]
    tp = (W * (Y & P)).sum(0)
    fp = (W * ((1 - Y) & P)).sum(0)
    fn = (W * (Y & (1 - P))).sum(0)
    tn = (W * ((1 - Y) & (1 - P))).sum(0)
    return tp, fp, fn, tn


def per_sample_f1(Y, P):
    """F1 của từng ảnh = 2|T∩P| / (|T| + |P|)."""
    Y, P = _as01(Y), _as01(P)
    return _f1((Y & P).sum(1), ((1 - Y) & P).sum(1), (Y & (1 - P)).sum(1))


def metric_value(Y, P, name, w=None):
    """name: sample_f1 | macro_f1 | micro_f1 | exact_match | f1:<nhãn>."""
    if name == "sample_f1":
        return float(np.average(per_sample_f1(Y, P), weights=w))
    if name == "exact_match":
        return float(np.average((_as01(Y) == _as01(P)).all(1), weights=w))
    tp, fp, fn, _ = label_counts(Y, P, w)
    if name == "macro_f1":
        return float(_f1(tp, fp, fn).mean())
    if name == "micro_f1":
        return float(_f1(tp.sum(), fp.sum(), fn.sum()))
    if name.startswith("f1:"):
        return float(_f1(tp, fp, fn)[LABELS.index(name[3:])])
    raise ValueError(f"Độ đo lạ: {name}")


def compute_metrics(Y, P):
    Y, P = _as01(Y), _as01(P)
    tp, fp, fn, _ = label_counts(Y, P)
    f1 = _f1(tp, fp, fn)
    out = {
        "n": int(len(Y)),
        "sample_f1": metric_value(Y, P, "sample_f1"),
        "macro_f1": float(f1.mean()),
        "micro_f1": float(_f1(tp.sum(), fp.sum(), fn.sum())),
        "exact_match": metric_value(Y, P, "exact_match"),
        "hamming_acc": float((Y == P).mean()) if len(Y) else 0.0,
    }
    for l, v in zip(LABELS, f1):
        out["f1_" + l] = float(v)
    return out


def per_label_table(Y, P):
    tp, fp, fn, _ = label_counts(Y, P)
    return pd.DataFrame({
        "label": LABELS,
        "support": (tp + fn).astype(int),
        "precision": _div(tp, tp + fp),
        "recall": _div(tp, tp + fn),
        "f1": _f1(tp, fp, fn),
        "tp": tp.astype(int), "fp": fp.astype(int), "fn": fn.astype(int),
    })


def label_confusion(Y, P):
    """M[i, j] = số ảnh có nhãn thật i và được dự đoán có nhãn j.
    Bản chuẩn hoá chia theo support của nhãn thật: đường chéo = recall,
    ngoài đường chéo = tỉ lệ ảnh nhãn i bị gán thêm/nhầm sang nhãn j."""
    Y, P = _as01(Y), _as01(P)
    M = Y.T @ P
    raw = pd.DataFrame(M, index=["true:" + l for l in LABELS], columns=["pred:" + l for l in LABELS])
    norm = raw.div(np.maximum(Y.sum(0), 1), axis=0)
    return raw, norm


# ----------------------------------------------------------------------------
# Ngưỡng
# ----------------------------------------------------------------------------
def tune_thresholds(Y, prob, grid=THR_GRID):
    """Chọn ngưỡng riêng từng nhãn tối đa F1 của nhãn đó (chỉ dùng trên validation)."""
    Y, prob = _as01(Y), np.asarray(prob, dtype=float)
    thr = np.full(N_LABELS, 0.5)
    for j in range(N_LABELS):
        Pg = (prob[:, j][:, None] >= grid[None, :]).astype(np.int64)
        y = Y[:, j][:, None]
        f = _f1((y & Pg).sum(0), ((1 - y) & Pg).sum(0), (y & (1 - Pg)).sum(0))
        thr[j] = float(grid[int(np.argmax(f))])
    return thr


def binarize(prob, thr, fallback=True):
    """prob >= ngưỡng. fallback=True: ảnh không có nhãn nào vượt ngưỡng nhận nhãn xác suất cao nhất."""
    prob = np.asarray(prob, dtype=float)
    P = (prob >= np.asarray(thr)[None, :]).astype(np.int8)
    if fallback:
        empty = P.sum(1) == 0
        if empty.any():
            P[np.where(empty)[0], prob[empty].argmax(1)] = 1
    return P


def val_score(Y, prob, fallback=True, metric="sample_f1"):
    """Điểm validation dùng cho early stopping / chọn cấu hình."""
    thr = tune_thresholds(Y, prob)
    return metric_value(Y, binarize(prob, thr, fallback), metric), thr


# ----------------------------------------------------------------------------
# Bootstrap và kiểm định cặp
# ----------------------------------------------------------------------------
def _boot_weights(n, n_boot, seed):
    rng = np.random.default_rng(seed)
    for _ in range(n_boot):
        yield np.bincount(rng.integers(0, n, n), minlength=n).astype(float)


def bootstrap_ci(Y, P, name, n_boot=1000, seed=0, alpha=0.05):
    point = metric_value(Y, P, name)
    vals = np.array([metric_value(Y, P, name, w) for w in _boot_weights(len(Y), n_boot, seed)])
    return point, float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))


def paired_bootstrap(Y, PA, PB, name, n_boot=2000, seed=0, alpha=0.05):
    """So sánh A với B trên CÙNG tập ảnh. Mỗi lần lấy mẫu lại ảnh, tính hiệu A - B.
    p-value hai phía = 2 * min(P(hiệu <= 0), P(hiệu >= 0)) trên phân phối bootstrap."""
    d0 = metric_value(Y, PA, name) - metric_value(Y, PB, name)
    ds = np.array([metric_value(Y, PA, name, w) - metric_value(Y, PB, name, w)
                   for w in _boot_weights(len(Y), n_boot, seed)])
    p = min(1.0, 2.0 * min((ds <= 0).mean(), (ds >= 0).mean()))
    return {"delta": float(d0), "ci_low": float(np.quantile(ds, alpha / 2)),
            "ci_high": float(np.quantile(ds, 1 - alpha / 2)), "p_value": float(p)}


# ----------------------------------------------------------------------------
# File dự đoán của mỗi lượt chạy
# ----------------------------------------------------------------------------
def _json_default(o):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def save_predictions(run_dir, run_id, images, splits, prob, config):
    """Ghi runs/<run_id>/preds.csv (run_id, image, split, p_<nhãn>) và config.json."""
    os.makedirs(run_dir, exist_ok=True)
    prob = np.asarray(prob, dtype=float)
    df = pd.DataFrame({"run_id": run_id, "image": list(images), "split": list(splits)})
    for j, c in enumerate(PROB_COLS):
        df[c] = prob[:, j]
    df.to_csv(os.path.join(run_dir, "preds.csv"), index=False)
    cfg = dict(config)
    cfg["run_id"] = run_id
    with open(os.path.join(run_dir, "config.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2, default=_json_default)


def load_all_runs(roots=SEARCH_ROOTS):
    """Đọc mọi runs/*/preds.csv. Trùng run_id thì giữ bản mới nhất. Trả {run_id: (df, cfg, dir)}."""
    runs = {}
    for p in find_files("preds.csv", roots):
        d = os.path.dirname(p)
        cfg = {}
        cp = os.path.join(d, "config.json")
        if os.path.isfile(cp):
            with open(cp, encoding="utf-8") as f:
                cfg = json.load(f)
        df = pd.read_csv(p)
        rid = cfg.get("run_id") or (df["run_id"].iloc[0] if len(df) else os.path.basename(d))
        if rid in runs:
            print(f"[cảnh báo] run_id {rid} có nhiều bản, giữ bản mới nhất: {runs[rid][2]}")
            continue
        runs[rid] = (df, cfg, d)
    return runs


# ----------------------------------------------------------------------------
# Mô hình (torch/timm import bên trong)
# ----------------------------------------------------------------------------
def build_model(arch, pretrained=False, drop_rate=0.0):
    import timm
    return timm.create_model(arch, pretrained=pretrained, num_classes=N_LABELS, drop_rate=drop_rate)


def load_checkpoint_model(ckpt_path, device="cpu"):
    import torch
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    cfg = ck["config"]
    model = build_model(cfg["arch"], pretrained=False, drop_rate=cfg.get("drop_rate", 0.0))
    model.load_state_dict(ck["state_dict"])
    return model.eval().to(device), cfg


def _read_thresholds(folder):
    with open(os.path.join(folder, "thresholds.json"), encoding="utf-8") as f:
        t = json.load(f)
    return np.array([t["thresholds"][l] for l in LABELS], dtype=float), bool(t.get("fallback", True))


def _cnn_weights(folder):
    for name in ("model.pt", "best.pt"):
        p = os.path.join(folder, name)
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(f"Không có model.pt / best.pt trong {folder}")


def load_final_bundle(folder, device="cpu"):
    """final/ (model.pt) hoặc runs/<id>/ (best.pt) + thresholds.json. Dùng cho demo."""
    model, cfg = load_checkpoint_model(_cnn_weights(folder), device)
    thr, fallback = _read_thresholds(folder)
    return model, cfg, thr, fallback


def save_thresholds(folder, run_id, thr, fallback=True, kind="cnn"):
    """Ghi thresholds.json (ngưỡng chọn trên validation). Thư mục có file này là một 'bundle' nộp được."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "thresholds.json"), "w", encoding="utf-8") as f:
        json.dump({"run_id": run_id, "kind": kind, "fallback": bool(fallback),
                   "thresholds": {l: float(t) for l, t in zip(LABELS, thr)}}, f, indent=2)


def find_bundle(run_id, roots=SEARCH_ROOTS):
    """Thư mục bundle của run_id: runs/<run_id>/ (notebook 01, 02) hoặc final/ khi run_id='final' (notebook 03)."""
    dirs = [os.path.dirname(p) for p in find_files("thresholds.json", roots)]
    for d in dirs:
        if os.path.basename(d) == run_id:
            return d
    have = sorted({os.path.basename(d) for d in dirs})
    raise FileNotFoundError(f"Không thấy bundle '{run_id}'. Các bundle có trong input: {have}")


def load_bundle(folder, device="cpu"):
    """Nạp bundle bất kỳ: SVM (model.pkl) hoặc CNN (model.pt / best.pt). Trả dict kind, model, cfg, thr, fallback."""
    thr, fallback = _read_thresholds(folder)
    pkl = os.path.join(folder, "model.pkl")
    if os.path.isfile(pkl):
        import pickle
        with open(pkl, "rb") as f:
            m = pickle.load(f)
        return dict(kind="svm", model=m, cfg=m["config"], thr=thr, fallback=fallback)
    model, cfg = load_checkpoint_model(_cnn_weights(folder), device)
    return dict(kind="cnn", model=model, cfg=cfg, thr=thr, fallback=fallback)


def predict_bundle(bundle, imgs_rgb, device="cpu"):
    """Xác suất 6 nhãn cho một lô ảnh RGB (đã qua read_like_train)."""
    cfg = bundle["cfg"]
    if bundle["kind"] == "svm":
        m = bundle["model"]
        X = np.stack([handcrafted_from_array(im, cfg.get("preprocess", "none"), cfg["feature_size"]) for im in imgs_rgb])
        Xs = m["scaler"].transform(X[:, HANDCRAFTED_SLICES[cfg["features"]]])
        return np.stack([clf.predict_proba(Xs)[:, 1] for clf in m["classifiers"]], axis=1)
    xs = np.stack([to_model_input(im, cfg["preprocess"], cfg["img_size"]) for im in imgs_rgb])
    return predict_proba(bundle["model"], xs, device)


def predict_proba(model, batch_chw, device="cpu"):
    import torch
    with torch.no_grad():
        x = torch.from_numpy(np.asarray(batch_chw, dtype=np.float32)).to(device)
        return torch.sigmoid(model(x).float()).cpu().numpy()


def grad_cam(model, x_chw, label_idx, device="cpu"):
    """Grad-CAM trên bản đồ đặc trưng cuối (timm: forward_features -> forward_head)."""
    import torch
    x = torch.from_numpy(np.asarray(x_chw, dtype=np.float32)[None]).to(device)
    model.zero_grad(set_to_none=True)
    with torch.enable_grad():
        feats = model.forward_features(x)
        feats.retain_grad()
        logits = model.forward_head(feats)
        logits[0, int(label_idx)].backward()
    g, a = feats.grad[0], feats[0].detach()
    cam = torch.relu((g.mean(dim=(1, 2))[:, None, None] * a).sum(0))
    cam = (cam / (cam.max() + 1e-8)).cpu().numpy()
    return cam, torch.sigmoid(logits[0].detach().float()).cpu().numpy()


def overlay_cam(img_rgb, cam, alpha=0.4):
    h, w = img_rgb.shape[:2]
    c = cv2.resize(cam.astype(np.float32), (w, h))
    heat = cv2.cvtColor(cv2.applyColorMap((np.clip(c, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_JET),
                        cv2.COLOR_BGR2RGB)
    return (img_rgb.astype(np.float32) * (1 - alpha) + heat.astype(np.float32) * alpha).astype(np.uint8)


def predict_image(model, cfg, thr, img_rgb, device="cpu", fallback=True, with_cam=True, cam_label=None):
    """Suy luận 1 ảnh bất kỳ (demo, kiểm tra).
    Trả: xác suất, ngưỡng, nhãn dự đoán, cờ fallback, ảnh mô hình thực sự nhìn thấy (sau tiền xử lý
    + resize), Grad-CAM cho `cam_label` (mặc định: nhãn xác suất cao nhất), kích thước từng bước."""
    spec, size = cfg.get("preprocess", "none"), int(cfg["img_size"])
    img640 = resize_long(img_rgb, RESIZE_LONG)
    view = preprocess_and_resize(img640, spec, size)
    x = to_model_input(img640, spec, size)
    prob = predict_proba(model, x[None], device)[0]
    above = prob >= np.asarray(thr)
    pred = binarize(prob[None], thr, fallback)[0]
    out = {"probs": {l: float(p) for l, p in zip(LABELS, prob)},
           "labels": vec_to_labels(pred),
           "thresholds": {l: float(t) for l, t in zip(LABELS, thr)},
           "fallback_used": bool(fallback and not above.any()),
           "view_image": view,
           "sizes": {"original": [int(img_rgb.shape[1]), int(img_rgb.shape[0])],
                     "resized": [int(img640.shape[1]), int(img640.shape[0])],
                     "input": [size, size], "preprocess": spec}}
    if with_cam:
        idx = LABELS.index(cam_label) if cam_label in LABELS else int(np.argmax(prob))
        cam, _ = grad_cam(model, x, idx, device)
        out["cam_label"] = LABELS[idx]
        out["cam_image"] = overlay_cam(view, cam)
    return out
