#!/usr/bin/env python3
"""
批量抠图 CLI 工具（基于 rembg）。
用法示例：
  python main.py -i input_dir -o output_dir --recursive --preserve-structure
"""
import argparse
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO
from multiprocessing import cpu_count
from PIL import Image, ImageOps
from rembg import remove
from tqdm import tqdm

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}

def ensure_parent(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

def process_image(in_path: Path, out_path: Path, keep_alpha: bool, out_format: str):
    try:
        with open(in_path, "rb") as f:
            input_bytes = f.read()
        result_bytes = remove(input_bytes)
        img = Image.open(BytesIO(result_bytes)).convert("RGBA")

        if not keep_alpha:
            # 合成到白色背景（如果需要输出不带 alpha 的格式）
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[3])  # 3 is alpha
            img = bg
        else:
            # 保留 RGBA
            img = img

        ensure_parent(out_path)
        save_args = {}
        save_path = out_path
        fmt = out_format or ( "PNG" if keep_alpha else img.format or "PNG" )
        if fmt.upper() == "JPG":
            fmt = "JPEG"
        # Pillow needs mode "RGB" for JPEG
        if fmt.upper() in ("JPEG", "JPG") and img.mode == "RGBA":
            img = img.convert("RGB")
        img.save(save_path, format=fmt)
        return (in_path, out_path, None)
    except Exception as e:
        return (in_path, out_path, str(e))

def collect_files(input_dir: Path, recursive: bool):
    if recursive:
        for p in input_dir.rglob("*"):
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXT:
                yield p
    else:
        for p in input_dir.iterdir():
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXT:
                yield p

def main():
    p = argparse.ArgumentParser(description="批量抠图工具（基于 rembg）")
    p.add_argument("-i", "--input", required=True, help="输入目录（或单文件）")
    p.add_argument("-o", "--output", required=True, help="输出目录（或单文件）")
    p.add_argument("-r", "--recursive", action="store_true", help="递归处理子目录")
    p.add_argument("-p", "--preserve-structure", action="store_true", help="在输出目录保留输入目录结构")
    p.add_argument("--keep-alpha", action="store_true", help="保留透明通道（输出 PNG），否则合成到白色背景")
    p.add_argument("--format", choices=["png","jpg","jpeg","webp","bmp","tiff"], help="指定输出格式（默认 PNG 或根据 keep-alpha 决定）")
    p.add_argument("--workers", type=int, default=max(1, cpu_count()-1), help="并发线程数（默认 CPU-1）")
    args = p.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)

    items = []
    if input_path.is_file():
        # 单文件模式
        out_file = output_path
        if output_path.is_dir():
            out_file = output_path / input_path.name
        items = [(input_path, out_file)]
    else:
        if not input_path.is_dir():
            raise SystemExit("输入路径不存在")
        files = list(collect_files(input_path, args.recursive))
        if not files:
            raise SystemExit("找不到支持的图片文件")
        for f in files:
            if args.preserve_structure:
                rel = f.relative_to(input_path)
                out_file = output_path / rel
            else:
                out_file = output_path / f.name
            # 如果保留扩展名但要求格式转换，则替换扩展
            if args.format:
                out_file = out_file.with_suffix("." + args.format.lower())
            items.append((f, out_file))

    total = len(items)
    print(f"待处理文件: {total}, 并发线程: {args.workers}")

    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = { ex.submit(process_image, inp, out, args.keep_alpha, args.format): (inp, out) for inp,out in items }
        for fut in tqdm(as_completed(futures), total=total):
            inp, out = futures[fut]
            inp, out, err = fut.result()
            if err:
                results.append((inp, out, err))

    if results:
        print("\n以下文件处理失败：")
        for inp,out,err in results:
            print(f"{inp} -> {out} : {err}")
    else:
        print("\n全部完成。")

if __name__ == "__main__":
    main()