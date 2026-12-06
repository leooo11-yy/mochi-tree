# -*- coding: utf-8 -*-
"""把 9 张转台照片处理成 MochiTree 需要的 450x460 透明 WebP 序列。

用法（本机 Python）：
  python prepare_turn.py                     # 读 assets/turn/raw/*.png|jpg，输出 assets/turn/00..08.webp
  python prepare_turn.py --bg white          # 拍摄用纯白背景、没抠图时自动去白底
  python prepare_turn.py --reverse           # 旋转方向反了时倒序输出
  python prepare_turn.py --check             # 只检查不写文件

规则：每帧按不透明区域裁切 -> 等比缩放到高度占画布 94% -> 底边留 8px、水平居中。
"""
import argparse
from pathlib import Path

from PIL import Image

CELL_W, CELL_H = 450, 460
HEIGHT_RATIO = 0.94
BOTTOM_MARGIN = 8


def remove_white(im: Image.Image, tol: int) -> Image.Image:
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a > 0 and min(r, g, b) >= 255 - tol:
                px[x, y] = (r, g, b, 0)
    return im


def fit(im: Image.Image) -> Image.Image:
    bbox = im.getbbox()
    if bbox is None:
        raise SystemExit("整张图是透明的，检查输入")
    im = im.crop(bbox)
    target_h = int(CELL_H * HEIGHT_RATIO)
    scale = target_h / im.height
    w = max(1, round(im.width * scale))
    im = im.resize((w, target_h), Image.LANCZOS)
    if w > CELL_W:
        raise SystemExit(f"物体太宽（{w}px > {CELL_W}px），换更瘦的取景或减小 --height-ratio")
    canvas = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    x = (CELL_W - w) // 2
    y = CELL_H - BOTTOM_MARGIN - target_h
    canvas.alpha_composite(im, (x, max(0, y)))
    return canvas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--bg", choices=["none", "white"], default="none")
    ap.add_argument("--tol", type=int, default=10)
    ap.add_argument("--reverse", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    root = Path(args.root)
    raw = sorted(p for p in (root / "raw").iterdir()
                 if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"} and not p.name.startswith("."))
    if len(raw) != 9:
        raise SystemExit(f"raw/ 里需要正好 9 张（0°~320°，每 40° 一张），现在 {len(raw)} 张")
    if args.reverse:
        raw = list(reversed(raw))

    total = 0
    for i, path in enumerate(raw):
        im = Image.open(path).convert("RGBA")
        if args.bg == "white":
            im = remove_white(im, args.tol)
        out = fit(im)
        dst = root / f"{i:02d}.webp"
        if not args.check:
            out.save(dst, "WEBP", quality=90, method=6)
            size = dst.stat().st_size
            total += size
            print(f"{path.name} -> {dst.name}  {out.width}x{out.height}  {size/1024:.1f} KB")
        else:
            print(f"{path.name} ok, bbox={im.getbbox()}")
    if not args.check:
        print(f"合计 {total/1024/1024:.2f} MB；接下来把 index.html 里 9 个 <img> 的 src 指到这些文件")


if __name__ == "__main__":
    main()
