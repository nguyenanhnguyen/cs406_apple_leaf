# -*- coding: utf-8 -*-
"""
Demo nhận diện bệnh lá táo (phân loại đa nhãn) - CS406.

Kiến trúc: trang demo/index.html luôn gọi API JSON trên CÙNG máy chủ đã phục vụ nó
(không vướng CORS). Phần suy luận nằm ở một "engine":

  local  : laptop có mô hình. Phục vụ http://127.0.0.1:7860 (HTML) + /gradio (giao diện Gradio dự phòng).
           python app.py --mode local --final ../final

  server : chạy trên Kaggle/Colab (nơi có mô hình), mở link công khai *.gradio.live.
           !python app.py --mode server --final /kaggle/input/<output-notebook-03>/final --share

  client : laptop không có mô hình. Vẫn phục vụ index.html ở máy mình, nhưng mỗi ảnh được
           chuyển sang server ở trên để suy luận.
           python app.py --mode client --remote https://xxxx.gradio.live

Thư mục `final/` do notebook 03 xuất: model.pt, thresholds.json, config.json,
(tuỳ chọn) metrics.json, examples/ + examples.csv.
"""
import argparse
import base64
import collections
import json
import os
import sys
import tempfile
import time
import uuid

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE)):
    if os.path.isfile(os.path.join(p, "pp_common.py")):
        sys.path.insert(0, p)
        break
import pp_common as pp  # noqa: E402

INDEX_HTML = os.path.join(HERE, "index.html")
TITLE = "Nhận diện bệnh trên lá táo - phân loại đa nhãn"


# ----------------------------------------------------------------------------
# Chuyển đổi ảnh
# ----------------------------------------------------------------------------
def dataurl_to_rgb(s):
    b64 = s.split(",", 1)[1] if s.startswith("data:") else s
    im = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        raise ValueError("Không giải mã được ảnh")
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def rgb_to_dataurl(img, ext=".jpg"):
    if img is None:
        return None
    params = [cv2.IMWRITE_JPEG_QUALITY, 90] if ext == ".jpg" else []
    ok, buf = cv2.imencode(ext, cv2.cvtColor(np.asarray(img)[..., :3], cv2.COLOR_RGB2BGR), params)
    mime = "image/jpeg" if ext == ".jpg" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf.tobytes()).decode("ascii")


# ----------------------------------------------------------------------------
# Engine chạy mô hình tại chỗ (local / server)
# ----------------------------------------------------------------------------
class LocalEngine:
    def __init__(self, final_dir, device):
        self.final_dir, self.device = final_dir, device
        self.model, self.cfg, self.thr, self.fallback = pp.load_final_bundle(final_dir, device)
        self.metrics = self._read_json("metrics.json")
        self.examples = self._read_examples()
        print(f"Đã nạp mô hình {self.cfg.get('run_id')} ({self.cfg['arch']}, {self.cfg['img_size']} px, "
              f"tiền xử lý '{self.cfg.get('preprocess', 'none')}') trên {device}; {len(self.examples)} ảnh mẫu")

    def _read_json(self, name):
        p = os.path.join(self.final_dir, name)
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        return None

    def _read_examples(self):
        for d in (os.path.join(self.final_dir, "examples"), os.path.join(HERE, "examples")):
            csv = os.path.join(d, "examples.csv")
            if os.path.isfile(csv):
                import pandas as pd
                df = pd.read_csv(csv)
                return {r.image: {"name": r.image, "labels": str(r.labels), "path": os.path.join(d, r.image)}
                        for r in df.itertuples() if os.path.isfile(os.path.join(d, r.image))}
        return {}

    def info(self):
        c = self.cfg
        return {"mode": "local", "labels": pp.LABELS,
                "model": {"run_id": c.get("run_id"), "arch": c["arch"], "img_size": int(c["img_size"]),
                          "preprocess": c.get("preprocess", "none"), "device": self.device,
                          "val_sample_f1": c.get("val_sample_f1")},
                "thresholds": {l: float(t) for l, t in zip(pp.LABELS, self.thr)},
                "fallback": self.fallback, "metrics": self.metrics,
                "examples": [{"name": e["name"], "labels": e["labels"]} for e in self.examples.values()]}

    def example_bytes(self, name):
        e = self.examples.get(name)
        if not e:
            return None
        with open(e["path"], "rb") as f:
            return f.read()

    def infer(self, img, cam_label="auto"):
        t0 = time.time()
        r = pp.predict_image(self.model, self.cfg, self.thr, img, self.device, self.fallback,
                             with_cam=True, cam_label=None if cam_label in (None, "", "auto") else cam_label)
        r["timing_ms"] = round((time.time() - t0) * 1000, 1)
        return r


# ----------------------------------------------------------------------------
# Engine chuyển tiếp sang server Gradio từ xa (client)
# ----------------------------------------------------------------------------
class RemoteEngine:
    def __init__(self, url):
        from gradio_client import Client
        self.url, self.client = url, Client(url)
        self._info = self.client.predict(api_name="/info")
        print("Đã kết nối server:", url, "| mô hình:", self._info.get("model", {}).get("run_id"))

    @staticmethod
    def _path(x):
        if isinstance(x, dict):
            x = x.get("path") or x.get("url")
        return x if isinstance(x, str) and os.path.isfile(x) else None

    def info(self):
        d = dict(self._info)
        d["mode"] = f"client → {self.url}"
        return d

    def example_bytes(self, name):
        p = self._path(self.client.predict(name, api_name="/example"))
        if not p:
            return None
        with open(p, "rb") as f:
            return f.read()

    def infer(self, img, cam_label="auto"):
        from gradio_client import handle_file
        t0 = time.time()
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
            tmp = f.name
        cv2.imwrite(tmp, cv2.cvtColor(img[..., :3], cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 95])
        try:
            _, _, cam_p, view_p, info = self.client.predict(handle_file(tmp), cam_label or "auto", api_name="/predict")
        finally:
            os.remove(tmp)
        if isinstance(info, str) and os.path.isfile(info):
            with open(info, encoding="utf-8") as fh:
                info = json.load(fh)
        r = dict(info)
        r["cam_image"] = pp.read_rgb(self._path(cam_p)) if self._path(cam_p) else None
        r["view_image"] = pp.read_rgb(self._path(view_p)) if self._path(view_p) else None
        r["timing_ms_remote"] = r.get("timing_ms")
        r["timing_ms"] = round((time.time() - t0) * 1000, 1)
        return r


def public_result(r):
    """Phần JSON được của kết quả (bỏ ảnh numpy)."""
    return {k: v for k, v in r.items() if k not in ("cam_image", "view_image")}


# ----------------------------------------------------------------------------
# Giao diện Gradio (dùng ở chế độ server và làm giao diện dự phòng)
# ----------------------------------------------------------------------------
def build_gradio(engine):
    import gradio as gr

    def g_predict(img, cam_label):
        if img is None:
            raise gr.Error("Chưa có ảnh.")
        r = engine.infer(np.asarray(img)[..., :3], cam_label)
        return r["probs"], r["labels"], r.get("cam_image"), r.get("view_image"), public_result(r)

    def g_example(name):
        b = engine.example_bytes(name)
        if b is None:
            raise gr.Error("Không có ảnh mẫu này.")
        p = os.path.join(tempfile.gettempdir(), "ex_" + os.path.basename(name))
        with open(p, "wb") as f:
            f.write(b)
        return p

    with gr.Blocks(title=TITLE) as demo:
        gr.Markdown(f"## {TITLE}\nGiao diện Gradio dự phòng. Giao diện chính: trang HTML (chế độ local/client).")
        with gr.Row():
            inp = gr.Image(type="numpy", label="Ảnh lá táo")
            with gr.Column():
                cam_sel = gr.Dropdown(["auto"] + pp.LABELS, value="auto", label="Grad-CAM cho nhãn")
                btn = gr.Button("Dự đoán", variant="primary")
        with gr.Row():
            o_label = gr.Label(num_top_classes=pp.N_LABELS, label="Xác suất từng nhãn")
            o_text = gr.Textbox(label="Nhãn dự đoán")
        with gr.Row():
            o_cam = gr.Image(type="numpy", label="Grad-CAM")
            o_view = gr.Image(type="numpy", label="Ảnh mô hình nhìn thấy")
        o_json = gr.JSON(label="Chi tiết")
        btn.click(g_predict, [inp, cam_sel], [o_label, o_text, o_cam, o_view, o_json], api_name="predict")
        # Hai endpoint phụ cho chế độ client
        info_btn, info_out = gr.Button(visible=False), gr.JSON(visible=False)
        info_btn.click(lambda: engine.info(), None, info_out, api_name="info")
        ex_in, ex_btn, ex_out = gr.Textbox(visible=False), gr.Button(visible=False), gr.Image(type="filepath", visible=False)
        ex_btn.click(g_example, ex_in, ex_out, api_name="example")
    return demo


# ----------------------------------------------------------------------------
# Máy chủ web cho index.html (local / client)
# ----------------------------------------------------------------------------
def build_web(engine, demo):
    import gradio as gr
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import HTMLResponse, Response

    app = FastAPI(title=TITLE)
    cache = collections.OrderedDict()  # id -> ảnh, để xem Grad-CAM nhãn khác mà không gửi lại ảnh

    def remember(img):
        k = uuid.uuid4().hex[:12]
        cache[k] = img
        while len(cache) > 20:
            cache.popitem(last=False)
        return k

    def pack(r, k):
        out = public_result(r)
        out["id"] = k
        out["cam"] = rgb_to_dataurl(r.get("cam_image"))
        out["view"] = rgb_to_dataurl(r.get("view_image"))
        return out

    @app.get("/", response_class=HTMLResponse)
    def index():
        with open(INDEX_HTML, encoding="utf-8") as f:
            return f.read()

    @app.get("/api/info")
    def info():
        return engine.info()

    @app.get("/api/example/{name}")
    def example(name: str):
        b = engine.example_bytes(name)
        if b is None:
            raise HTTPException(404, "Không có ảnh mẫu này")
        return Response(b, media_type="image/jpeg")

    @app.post("/api/predict")
    def predict(body: dict):
        try:
            img = dataurl_to_rgb(body["image"])
        except Exception as e:
            raise HTTPException(400, f"Ảnh không hợp lệ: {e}")
        return pack(engine.infer(img, body.get("cam_label", "auto")), remember(img))

    @app.post("/api/cam")
    def cam(body: dict):
        img = cache.get(body.get("id"))
        if img is None:
            raise HTTPException(404, "Ảnh đã hết hạn trong bộ nhớ, hãy dự đoán lại")
        r = engine.infer(img, body.get("cam_label", "auto"))
        return {"cam_label": r.get("cam_label"), "cam": rgb_to_dataurl(r.get("cam_image"))}

    return gr.mount_gradio_app(app, demo, path="/gradio")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "server", "client"], default="local")
    ap.add_argument("--final", default=os.path.join(os.path.dirname(HERE), "final"),
                    help="thư mục final/ (model.pt, thresholds.json, ...)")
    ap.add_argument("--remote", default=os.environ.get("REMOTE_URL"), help="URL server (chế độ client)")
    ap.add_argument("--device", default=None)
    ap.add_argument("--share", action="store_true", help="chế độ server: tạo link công khai *.gradio.live")
    ap.add_argument("--port", type=int, default=7860)
    args = ap.parse_args()

    if args.mode == "client":
        if not args.remote:
            sys.exit("Chế độ client cần --remote <URL server>.")
        engine = RemoteEngine(args.remote)
    else:
        device = args.device
        if device is None:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
        engine = LocalEngine(args.final, device)

    demo = build_gradio(engine)
    if args.mode == "server":
        demo.queue().launch(server_name="0.0.0.0", server_port=args.port, share=args.share)
    else:
        import uvicorn
        print(f"\nMở trình duyệt: http://127.0.0.1:{args.port}   (Gradio dự phòng: /gradio)\n")
        uvicorn.run(build_web(engine, demo), host="127.0.0.1", port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
