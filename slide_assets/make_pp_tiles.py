# -*- coding: utf-8 -*-
"""Tạo ô ảnh minh hoạ tiền xử lý cho slide bằng chính các hàm trong pp_common.py.
Chạy: python make_pp_tiles.py <do_an_dir>"""
import os, sys, json
import cv2
import numpy as np

ROOT = sys.argv[1]
sys.path.insert(0, ROOT)
import pp_common as pc  # noqa: E402

EX = os.path.join(ROOT, "results", "final", "examples")
OUT = os.path.join(ROOT, "slide_assets", "pp")
os.makedirs(OUT, exist_ok=True)


def load(name):
    return pc.read_like_train(os.path.join(EX, name))  # cạnh dài 640 + JPEG q92, như lúc train


def save(img, name, size=(480, 320)):
    h, w = img.shape[:2]
    sc = max(size[0] / w, size[1] / h)
    r = cv2.resize(img, (int(round(w * sc)), int(round(h * sc))), interpolation=cv2.INTER_AREA)
    y0 = (r.shape[0] - size[1]) // 2; x0 = (r.shape[1] - size[0]) // 2
    r = r[y0:y0 + size[1], x0:x0 + size[0]]
    if r.ndim == 2: r = cv2.cvtColor(r, cv2.COLOR_GRAY2RGB)
    cv2.imwrite(os.path.join(OUT, name), cv2.cvtColor(r, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_PNG_COMPRESSION, 6])


info = {}
# ---- tăng cường ảnh: ảnh scab ----
for key, name in [("a", "f4adca8ac8b81778.jpg")]:
    img = load(name)
    v = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)[..., 2].mean() / 255
    info[key] = {"image": name, "mean_V": round(float(v), 3)}
    save(img, f"{key}_0_goc.png")
    save(pc.clahe_lab(img), f"{key}_1_clahe.png")
    save(pc.gamma_auto(img), f"{key}_2_gamma.png")
    save(pc.gray_world(img), f"{key}_3_grayworld.png")

# ---- tách lá: các bước của leaf_mask (lặp lại đúng tham số trong pp_common) ----
for key, name in [("m", "f4adca8ac8b81778.jpg")]:
    img = load(name)
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m0 = ((h >= 10) & (h <= 95) & (s >= 35) & (v >= 35)).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    m1 = cv2.morphologyEx(m0, cv2.MORPH_OPEN, k)
    m1 = cv2.morphologyEx(m1, cv2.MORPH_CLOSE, k, iterations=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m1, 8)
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    big = (lab == i).astype(np.uint8)
    frac = stats[i, cv2.CC_STAT_AREA] / float(big.size)
    ov = img.copy(); ov[big == 0] = (ov[big == 0] * 0.25).astype(np.uint8)
    x, y, w, hh = [int(stats[i, c]) for c in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT)]
    cv2.rectangle(ov, (x, y), (x + w - 1, y + hh - 1), (255, 200, 0), 4)
    _, cropped = pc.leaf_crop(img, return_info=True)
    info[key] = {"image": name, "frac_m0": round(float(m0.mean()), 3), "n_components": int(n - 1),
                 "frac_largest": round(float(frac), 3), "bbox_frac": round(w * hh / big.size, 3),
                 "leaf_mask_valid": pc.leaf_mask(img) is not None, "leaf_crop_cropped": bool(cropped)}
    save(img, f"{key}_0_goc.png")
    save(m0 * 255, f"{key}_1_nguong_hsv.png")
    save(m1 * 255, f"{key}_2_hinh_thai.png")
    save(ov, f"{key}_3_tplt_lon_nhat.png")

json.dump(info, open(os.path.join(OUT, "info.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(info, ensure_ascii=False, indent=1))
