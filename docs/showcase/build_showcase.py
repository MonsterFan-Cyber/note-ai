"""Build the note-draw showcase assets (thumbnail wall + contact sheet).

Inputs are the real outputs of ``scripts/draw.py all`` and the FlashAttention
engineering example. Regenerate the source figures first, then run this script:

    python -B -X utf8 docs/showcase/build_showcase.py \
        --atlas tests/workspace/atlas \
        --eng tests/workspace/flashAttention/engineering-v020 \
        --out docs/showcase

Only compressed thumbnails are written to ``--out``; the full-resolution
figures stay in the temporary workspace and are produced on demand.
"""
import argparse
from pathlib import Path

from PIL import Image

# (case id, caption). "ENG/overview" maps to the engineering example folder.
FEATURED = [
    ("la03-01", "线性代数：分块与循环顺序"),
    ("nm03-01", "数值方法：数值积分"),
    ("cg03-01", "计算几何：Delaunay 与 Voronoi"),
    ("gpu01-01", "GPU：GEMM 分块与配对遍历"),
    ("ENG/overview", "AI 算子：FlashAttention 工程图"),
    ("ds01-01", "数据结构：KD 树"),
]
FEATURED_WIDTH = 1400
STILLS = [("ENG/storage", "flash-attention-storage", "FlashAttention 存储与同步")]

# 5 x 6 contact sheet: one representative page per topic family, grouped by class.
CONTACT_CASES = [
    "la01", "la02", "la03", "la04", "la05", "nm01",
    "nm02", "nm03", "nm04", "cg01", "cg02", "cg03",
    "cg04", "cg05", "3d01", "3d02", "3d03", "gpu01",
    "gpu02", "gpu03", "gpu04", "ai01", "ai02", "ai03",
    "ai04", "ai05", "ds01", "ds02", "dc01", "dc02",
]
CONTACT_COLS = 6


def shrink(src, width, quality):
    image = Image.open(src).convert("RGB")
    if image.width > width:
        height = round(image.height * width / image.width)
        image = image.resize((width, height), Image.LANCZOS)
    return image


def save_jpeg(image, dst, quality):
    dst.parent.mkdir(parents=True, exist_ok=True)
    image.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return dst.stat().st_size


def resolve(spec, atlas, eng):
    if spec.startswith("ENG/"):
        return eng / (spec.split("/", 1)[1] + ".png")
    return atlas / (spec + ".png")


def contact_sheet(paths, cols, cell, quality, dst):
    thumb_w, thumb_h = cell
    rows = (len(paths) + cols - 1) // cols
    pad = 10
    width = cols * thumb_w + (cols + 1) * pad
    height = rows * thumb_h + (rows + 1) * pad
    sheet = Image.new("RGB", (width, height), "white")
    for index, path in enumerate(paths):
        image = Image.open(path).convert("RGB")
        image.thumbnail((thumb_w - 2 * pad, thumb_h - 2 * pad), Image.LANCZOS)
        col, row = index % cols, index // cols
        x = pad + col * (thumb_w + pad) + (thumb_w - image.width) // 2
        y = pad + row * (thumb_h + pad) + (thumb_h - image.height) // 2
        sheet.paste(image, (x, y))
    return save_jpeg(sheet, dst, quality)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas", type=Path, default=Path("tests/workspace/atlas"))
    parser.add_argument("--eng", type=Path,
                        default=Path("tests/workspace/flashAttention/engineering-v020"))
    parser.add_argument("--out", type=Path, default=Path("docs/showcase"))
    args = parser.parse_args(argv)
    out = args.out

    for spec, caption in FEATURED:
        src = resolve(spec, args.atlas, args.eng)
        name = "featured-" + spec.replace("/", "-").lower() + ".jpg"
        size = save_jpeg(shrink(src, FEATURED_WIDTH, 82), out / name, 82)
        print(f"{name:38} {caption}  ({size // 1024} KB)")

    for spec, name, caption in STILLS:
        src = resolve(spec, args.atlas, args.eng)
        size = save_jpeg(shrink(src, FEATURED_WIDTH, 82), out / (name + ".jpg"), 82)
        print(f"{name + '.jpg':38} {caption}  ({size // 1024} KB)")

    sheet_paths = [args.atlas / (case + "-01.png") for case in CONTACT_CASES]
    size = contact_sheet(sheet_paths, cols=CONTACT_COLS, cell=(480, 410), quality=82,
                         dst=out / "contact-sheet.jpg")
    print(f"{'contact-sheet.jpg':38} {len(sheet_paths)} cases  ({size // 1024} KB)")


if __name__ == "__main__":
    main()