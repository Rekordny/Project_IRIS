# -*- coding: utf-8 -*-
"""
HOI4 事件 / 本地化 / GFX 一体化生成器

一次输入前缀 + 编号范围，自动生成:
  1. country_event 事件代码      -> events/<out>.txt
  2. 事件本地化                  -> localisation/<lang>/<out>_l_<lang>.yml
  3. GFX (SpriteType) 注册       -> interface/<out>_gfx.txt
  (可选) 新闻事件 + 其本地化 + 其 GFX

texturefile 路径完全可自定义(前缀 + 文件名模板 + 扩展名)。
"""

import os
from pathlib import Path

SUPPORTED_EXTS = {".dds", ".png", ".jpg", ".jpeg"}
LAZY_OPTIONS = ("no", "yes")


# =====================================================================
#  模板函数
# =====================================================================

def make_event_code(prefix, n):
    return f"""country_event = {{#
    id = {prefix}.{n}
    title = {prefix}.{n}.t
    desc = {prefix}.{n}.desc
    #picture = GFX_{prefix}_{n}
    is_triggered_only = yes
    fire_only_once = yes

    option = {{
        name = {prefix}.{n}.a

        ai_chance = {{
            base = 10
        }}
    }}
}}"""


def make_news_event_code(prefix, n):
    return f"""news_event = {{#
    id = {prefix}_news.{n}
    title = {prefix}_news.{n}.t
    desc = {prefix}_news.{n}.desc
    #picture = GFX_{prefix}_news_{n}
    is_triggered_only = yes
	major = yes

    option = {{
        name = {prefix}_news.{n}.a

        ai_chance = {{
            base = 10
        }}
    }}
}}"""


def make_event_localization(prefix, n):
    return (f' {prefix}.{n}.t: ""\n'
            f' {prefix}.{n}.desc: ""\n'
            f' {prefix}.{n}.a: ""\n')


def make_news_event_localization(prefix, n):
    return (f' {prefix}_news.{n}.t: ""\n'
            f' {prefix}_news.{n}.desc: ""\n'
            f' {prefix}_news.{n}.a: ""\n')


def make_gfx_sprite(gfx_name, texture_path, lazy_load="no"):
    return f"""    SpriteType = {{
		name = "GFX_{gfx_name}"
		texturefile = "{texture_path}"
		legacy_lazy_load = {lazy_load}
	}}
"""


# =====================================================================
#  路径辅助
# =====================================================================

def collect_images(folder: Path, recursive=False):
    pattern = "**/*" if recursive else "*"
    files = [p for p in folder.glob(pattern)
             if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS]
    return sorted(files, key=lambda p: p.name.lower())


def safe_filename(text: str) -> str:
    """把前缀中的非法字符替换掉，用于输出文件名。"""
    bad = '<>:"/\\|?*'
    return "".join("_" if c in bad else c for c in text).strip() or "output"


def build_texture_path(texture_prefix: str, name_template: str,
                       n: int, ext: str) -> str:
    """
    生成单条 texturefile 路径。
    name_template 中用 {n} 表示编号；prefix 可为空。
    """
    prefix = texture_prefix.replace("\\", "/").strip().strip("/")
    filename = name_template.replace("{n}", str(n))
    if ext and not ext.startswith("."):
        ext = "." + ext
    full = f"{filename}{ext}"
    return f"{prefix}/{full}" if prefix else full


# =====================================================================
#  内容生成
# =====================================================================

def gen_event_block(prefix, n, want_event=True, want_news=False):
    out = []
    if want_event:
        out.append(make_event_code(prefix, n))
    if want_news:
        out.append(make_news_event_code(prefix, n))
    return "\n\n".join(out)


def gen_loc_block(prefix, n, want_event=True, want_news=False):
    out = []
    if want_event:
        out.append(make_event_localization(prefix, n).rstrip("\n"))
    if want_news:
        out.append(make_news_event_localization(prefix, n).rstrip("\n"))
    return "\n".join(out)


def gen_gfx_block(prefix, n, texture_prefix, name_template, ext,
                  lazy_load, want_event=True, want_news=False):
    out = []
    if want_event:
        name = f"{prefix}_{n}"
        texture = build_texture_path(texture_prefix, name_template, n, ext)
        out.append(make_gfx_sprite(name, texture, lazy_load))
    if want_news:
        name = f"{prefix}_news_{n}"
        texture = build_texture_path(texture_prefix, name_template, n, ext)
        out.append(make_gfx_sprite(name, texture, lazy_load))
    return "\n".join(out)


def generate_all(prefix, min_n, max_n,
                 want_event=True, want_news=False,
                 want_gfx=True, want_loc=True,
                 texture_prefix="", name_template=None, ext=".dds",
                 lazy_load="no"):
    """返回一个 dict: 各分块内容 + 条数。"""
    if name_template is None:
        name_template = "event_{n}" if not want_news else "{n}"

    event_parts, loc_parts, gfx_parts = [], [], []
    total = max_n - min_n + 1

    for n in range(min_n, max_n + 1):
        if want_event or want_news:
            event_parts.append(gen_event_block(prefix, n, want_event, want_news))
        if want_loc:
            loc_parts.append(gen_loc_block(prefix, n, want_event, want_news))
        if want_gfx:
            gfx_parts.append(gen_gfx_block(
                prefix, n, texture_prefix, name_template, ext,
                lazy_load, want_event, want_news))

    return {
        "total": total,
        "events": "\n\n".join(event_parts),
        "loc": "\n".join(loc_parts),
        "gfx": "\n".join(gfx_parts),
    }


# =====================================================================
#  输出路径规划 (HOI4 mod 目录结构)
# =====================================================================

def plan_output_paths(out_root: Path, safe_prefix: str, lang: str):
    return {
        "events": out_root / "events" / f"{safe_prefix}_events.txt",
        "loc": out_root / "localisation" / lang / f"{safe_prefix}_l_{lang}.yml",
        "gfx": out_root / "interface" / f"{safe_prefix}_gfx.txt",
    }


# =====================================================================
#  交互辅助
# =====================================================================

def ask(prompt_text, default=""):
    suffix = f" [默认: {default}]" if default else ""
    val = input(f"{prompt_text}{suffix}: ").strip().strip('"')
    return val or default


def ask_yn(prompt_text, default=False):
    d = "Y/n" if default else "y/N"
    ans = input(f"{prompt_text} ({d}): ").strip().lower()
    return default if not ans else ans in ("y", "yes", "是")


def ask_int(prompt_text, default=None):
    while True:
        raw = ask(prompt_text, "" if default is None else str(default))
        try:
            return int(raw)
        except ValueError:
            print("请输入有效的整数！")


# =====================================================================
#  主程序
# =====================================================================

def main():
    print("=" * 60)
    print("        HOI4 事件 / 本地化 / GFX 一体化生成器")
    print("=" * 60)

    # ---------------- 1. 基本信息 ----------------
    prefix = ask("事件命名前缀 (例如 NIS_live 或 SKR_sankin) ")
    if not prefix:
        print("错误: 前缀不能为空。")
        return

    min_n = ask_int("最小编号")
    max_n = ask_int("最大编号")
    if max_n < min_n:
        print("错误: 最大编号不能小于最小编号。")
        return

    print("\n生成内容:")
    want_event = ask_yn("  生成 country_event 事件代码", True)
    want_news = ask_yn("  同时生成 news_event 新闻事件", False)
    want_loc = ask_yn("  生成本地化", True)
    want_gfx = ask_yn("  生成 GFX 注册", True)

    if not (want_event or want_news or want_loc or want_gfx):
        print("未选择任何内容，退出。")
        return

    # ---------------- 2. GFX 参数 (可跳过) ----------------
    texture_prefix = ""
    name_template = "event_{n}"
    ext = ".dds"
    lazy_load = "no"

    if want_gfx:
        print("\n--- GFX 注册参数 ---")
        texture_prefix = ask(
            "texturefile 路径前缀", "gfx/event_pictures")
        name_template = ask(
            "文件名模板(用 {n} 表示编号)", "event_{n}")
        if "{n}" not in name_template:
            print("警告: 模板中没有 {n}，将对所有编号生成相同文件名。")
        ext = ask("图片扩展名", ".dds")
        if not ext.startswith("."):
            ext = "." + ext
        lazy_load = ask("legacy_lazy_load (no/yes)", "no")
        if lazy_load not in LAZY_OPTIONS:
            print("无效值，使用 no。")
            lazy_load = "no"

    # ---------------- 3. 输出根目录 ----------------
    default_root = str(Path.cwd() / "output")
    out_root = Path(ask("\n输出根目录(将按 events/interface/localisation 分层)",
                        default_root)).expanduser()

    lang = "english"
    if want_loc:
        lang = ask("本地化语言代码 (english / simp_chinese 等)", "english")

    # ---------------- 4. 生成 ----------------
    data = generate_all(
        prefix, min_n, max_n,
        want_event, want_news, want_gfx, want_loc,
        texture_prefix, name_template, ext, lazy_load,
    )

    paths = plan_output_paths(out_root, safe_filename(prefix), lang)
    written = []

    def write(path: Path, content: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        # yml 文件需要 BOM 头，HOI4 才识别
        encoding = "utf-8-sig" if path.suffix == ".yml" else "utf-8"
        path.write_text(content, encoding=encoding)
        written.append(path)

    if (want_event or want_news) and data["events"].strip():
        write(paths["events"], data["events"] + "\n")
    if want_loc and data["loc"].strip():
        write(paths["loc"], data["loc"] + "\n")
    if want_gfx and data["gfx"].strip():
        write(paths["gfx"], data["gfx"] + "\n")

    # ---------------- 5. 报告 ----------------
    print("\n" + "-" * 60)
    print(f"处理编号: {min_n} ~ {max_n}  (共 {data['total']} 条)")
    print("已生成文件:")
    for p in written:
        print(f"  {p}")
    if data["total"] > 1 and name_template and "{n}" not in name_template and want_gfx:
        print("\n[提示] GFX 文件名模板缺少 {n}，所有条目 texturefile 相同。")
    print("\n完成。")


if __name__ == "__main__":
    main()