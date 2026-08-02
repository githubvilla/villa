#!/usr/bin/env python3
"""
batch_remove_gui.py
简单 GUI 前端，用于批量抠图（基于 rembg）。
用法（开发时）：python batch_remove_gui.py
打包后双击运行即可。
"""
import os
import threading
from pathlib import Path
import PySimpleGUI as sg
from rembg import remove
from PIL import Image
from multiprocessing import cpu_count
from concurrent.futures import ThreadPoolExecutor, as_completed

IMG_EXTS = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tiff'}

def remove_bg_file(in_path, out_dir, bgcolor, bgimage):
    try:
        img = Image.open(in_path).convert("RGBA")
        out_img = remove(img)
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
        return (in_path.name, "ok", "")
    except Exception as e:
        return (in_path.name, "err", str(e))

def list_images(folder):
    p = Path(folder)
    return [p / f.name for f in p.iterdir() if f.suffix.lower() in IMG_EXTS]

def worker_submit(files, out_dir, bgcolor, bgimage, workers, window):
    total = len(files)
    done = 0
    ok = 0
    err = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(remove_bg_file, Path(f), Path(out_dir), bgcolor, bgimage): f for f in files}
        for fut in as_completed(futures):
            name, status, message = fut.result()
            done += 1
            if status == "ok":
                ok += 1
                window.write_event_value("-LOG-", f"[OK] {name}")
            else:
                err += 1
                window.write_event_value("-LOG-", f"[ERR] {name} -> {message}")
            window.write_event_value("-PROG-", (done, total, ok, err))
    window.write_event_value("-DONE-", (ok, err))

sg.theme("SystemDefault")

layout = [
    [sg.Text("输入目录（含图片）"), sg.Input(key="-IN-"), sg.FolderBrowse()],
    [sg.Text("输出目录"), sg.Input(key="-OUT-"), sg.FolderBrowse()],
    [sg.Text("背景选项"), sg.Radio("透明(默认)", "BG", default=True, key="-BG_TRANSPARENT-"),
     sg.Radio("纯色背景", "BG", key="-BG_COLOR-"), sg.Input("#ffffff", size=(10,1), key="-COLOR-")],
    [sg.Text("或背景图片"), sg.Input(key="-BG_IMAGE-"), sg.FileBrowse(file_types=(("Images", "*.png;*.jpg;*.jpeg"),))],
    [sg.Text("并行 worker 数"), sg.Slider(range=(1, max(1, cpu_count()-1)), orientation='h', key='-WORKERS-', default_value=max(1, cpu_count()-1))],
    [sg.Button("开始", key="-START-"), sg.Button("取消", key="-CANCEL-"), sg.Button("退出")],
    [sg.ProgressBar(max_value=100, orientation='h', size=(40, 20), key='-PROG_BAR-')],
    [sg.Multiline(size=(80, 15), key='-LOG-', autoscroll=True, disabled=True)]
]

window = sg.Window("批量抠图（GUI）", layout, finalize=True)

worker_thread = None
stop_flag = False

while True:
    event, values = window.read(timeout=100)
    if event == sg.WINDOW_CLOSED or event == "退出":
        break
    if event == "-START-":
        in_dir = values["-IN-"]
        out_dir = values["-OUT-"]
        if not in_dir or not out_dir:
            sg.popup("请填写输入与输出目录")
            continue
        files = list_images(in_dir)
        if not files:
            sg.popup("输入目录没有找到图片")
            continue
        # bgcolor / bgimage
        bgcolor = None
        bgimage = None
        if values["-BG_COLOR-"]:
            try:
                color = values["-COLOR-"].strip()
                if color.startswith("#"):
                    color = color.lstrip("#")
                if len(color) == 6:
                    r = int(color[0:2], 16)
                    g = int(color[2:4], 16)
                    b = int(color[4:6], 16)
                    bgcolor = (r, g, b, 255)
                else:
                    raise ValueError("颜色格式错误")
            except Exception as e:
                sg.popup("颜色格式错误，请使用 #RRGGBB")
                continue
        if values["-BG_IMAGE-"]:
            bgimage = values["-BG_IMAGE-"]

        workers = int(values['-WORKERS-'])
        window['-LOG-'].update("开始处理 %d 张图片...\n" % len(files))
        window['-PROG_BAR-'].update(0, max=len(files))
        # run in background thread to keep UI responsive
        def run_job():
            nonlocal stop_flag
            worker_submit(files, out_dir, bgcolor, bgimage, workers, window)
        stop_flag = False
        worker_thread = threading.Thread(target=run_job, daemon=True)
        worker_thread.start()
    if event == "-CANCEL-":
        # best-effort: set flag (rembg not cancellable mid-call easily)
        stop_flag = True
        window['-LOG-'].print("取消请求已发送（当前运行的任务会自然结束）")
    if event == "-LOG-":
        msg = values[event]
        window['-LOG-'].print(msg)
    if event == "-PROG-":
        done, total, ok, err = values[event]
        window['-PROG_BAR-'].update(done)
        window['-LOG-'].print(f"进度: {done}/{total} (OK:{ok} ERR:{err})")
    if event == "-DONE-":
        ok, err = values[event]
        sg.popup(f"完成：成功 {ok}，失败 {err}")
window.close()
