#!/usr/bin/env python3
"""
batch_remove_windows.py

用法:
  batch_remove_windows.py input_dir output_dir [--bgcolor "#ffffff"] [--bgimage path] [--workers N]

示例:
  batch_remove_windows.exe C:\images\in C:\images\out
"""
from rembg import remove
from PIL import Image
from pathlib import Path
from multiprocessing import Pool, cpu_count, freeze_support
from functools import partial
import argparse
from tqdm import tqdm

IMG_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff'}

def process_file(p, out_dir, bgcolor, bgimage):
    in_path = Path(p)
    try:
        img = Image.open(in_path).convert("RGBA")
        out_img = remove(img)  # 返回 PIL.Image（RGBA）
        if bgcolor:
            bg = Image.new("RGBA", out_img.size, bgcolor)
            bg.paste(out_img, (0,0), out_img)
            rgb = bg.convert("RGB")
            out_path = out_dir / (in_path.stem + ".jpg")
            rgb.save(out_path, quality=95)
        elif bgimage:
            bg = Image.open(bgimage).convert("RGBA")
            bg = bg.resize(out_img.size)
            bg.paste(out_img, (0,0), out_img)
            out_path = out_dir / (in_path.stem + ".png")
            bg.save(out_path)
        else:
            out_path = out_dir / (in_path.stem + ".png")
            out_img.save(out_path)
        return (str(in_path.name), "ok")
    except Exception as e:
        return (str(in_path.name), f"err:{e}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input_dir", type=Path)
    ap.add_argument("output_dir", type=Path)
    ap.add_argument("--bgcolor", type=str, default=None)
    ap.add_argument("--bgimage", type=Path, default=None)
    ap.add_argument("--workers", type=int, default=max(1, cpu_count()-1))
    args = ap.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    files = [str(p) for p in args.input_dir.iterdir() if p.suffix.lower() in IMG_EXTS]
    if not files:
        print("No images found in", args.input_dir); return

    fn = partial(process_file, out_dir=args.output_dir, bgcolor=args.bgcolor, bgimage=args.bgimage)
    results = []
    with Pool(args.workers) as pool:
        for res in tqdm(pool.imap_unordered(fn, files), total=len(files)):
            results.append(res)

    oks = [r for r in results if r[1]=="ok"]
    errs = [r for r in results if r[1]!="ok"]
    print(f"Done. OK: {len(oks)}, Err: {len(errs)}")
    if errs:
        for e in errs[:10]:
            print(" ", e)

if __name__ == "__main__":
    freeze_support()   # Windows multiprocessing safe start for frozen exe
    main()
