# 批量抠图（基于 rembg）—— 命令行工具

这是一个基于 `rembg` 的批量抠图命令行工具模板，支持：
- 批量处理文件夹中的图片（可递归）
- 可选保留输入目录结构
- 并行处理（多线程）
- 支持输出格式转换和保留/去除透明通道

## 文件
- `main.py` - 主程序（CLI）
- `requirements.txt` - Python 依赖
- `README.md` - 本文件
- `.github/workflows/build.yml` - 可选：GitHub Actions 自动构建（生成各平台二进制，并上传为 artifact）

## 本地使用

1. 创建并激活虚拟环境（推荐）
```bash
python -m venv .venv
source .venv/bin/activate   # macOS / Linux
.venv\Scripts\activate      # Windows