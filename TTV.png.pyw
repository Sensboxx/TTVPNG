from concurrent.futures import ThreadPoolExecutor
import ctypes
import io
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog
import webbrowser

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    _HAS_TKINTER_DND = True
except Exception:
    DND_FILES = None
    TkinterDnD = None
    _HAS_TKINTER_DND = False

from PIL import Image, ImageDraw, ImageSequence, ImageTk

try:
    import imageio_ffmpeg
except Exception:
    imageio_ffmpeg = None

APP_NAME = "TTV.png"
AUTHOR_NAME_RU = 'Илья "Sensbox" Ковалёв'
AUTHOR_NAME_EN = 'Ilya "Sensbox" Kovalev'
AUTHOR_EMAIL = "ilyakovalev94@gmail.com"
DONATE_URL = "https://www.donationalerts.com/r/sensbox"
MAX_CLIP_SECONDS = 8.0

THEMES = {
    "night": {
        "app_bg": "#18191c",
        "card_bg": "#222429",
        "surface_bg": "#2b2d33",
        "surface_hover": "#34373f",
        "surface_active_bg": "#7c3aed",
        "surface_active_hover": "#8b5cf6",
        "border_subtle": "#363942",
        "accent_bg": "#7c3aed",
        "accent_hover": "#8b5cf6",
        "accent_light": "#a78bfa",
        "drop_bg": "#202227",
        "drop_dash": "#5b5f6d",
        "drop_dash_active": "#8b5cf6",
        "text_primary": "#f3f4f6",
        "text_secondary": "#a1a5b0",
        "text_muted": "#727682",
        "ok_bg": "#163324",
        "ok_border": "#22c55e",
        "ok_fg": "#dcfce7",
        "ok_status_fg": "#4ade80",
        "warn_bg": "#362712",
        "warn_border": "#f59e0b",
        "warn_fg": "#fef3c7",
        "warn_status_fg": "#fbbf24",
        "err_bg": "#38161a",
        "err_border": "#ef4444",
        "err_fg": "#fee2e2",
        "err_status_fg": "#f87171",
        "donate_bg": "#f59e0b",
        "donate_hover": "#fbbf24",
        "donate_fg": "#18181b",
    },
    "day": {
        "app_bg": "#f2f3f6",
        "card_bg": "#ffffff",
        "surface_bg": "#e9ebf0",
        "surface_hover": "#dfe2e9",
        "surface_active_bg": "#7c3aed",
        "surface_active_hover": "#6d28d9",
        "border_subtle": "#d4d7df",
        "accent_bg": "#7c3aed",
        "accent_hover": "#6d28d9",
        "accent_light": "#6d28d9",
        "drop_bg": "#f8f9fb",
        "drop_dash": "#9ca3af",
        "drop_dash_active": "#7c3aed",
        "text_primary": "#18181b",
        "text_secondary": "#52525b",
        "text_muted": "#71717a",
        "ok_bg": "#dcfce7",
        "ok_border": "#16a34a",
        "ok_fg": "#14532d",
        "ok_status_fg": "#15803d",
        "warn_bg": "#fef3c7",
        "warn_border": "#d97706",
        "warn_fg": "#78350f",
        "warn_status_fg": "#b45309",
        "err_bg": "#fee2e2",
        "err_border": "#dc2626",
        "err_fg": "#7f1d1d",
        "err_status_fg": "#b91c1c",
        "donate_bg": "#f59e0b",
        "donate_hover": "#fbbf24",
        "donate_fg": "#18181b",
    },
}

MODES = {
    "subs": {
        "kind": "badges",
        "sizes": [72, 36, 18],
        "sizes_text": "72×72 • 36×36 • 18×18",
        "max_bytes": 25 * 1024,
        "folder": "subs",
    },
    "rewards": {
        "kind": "badges",
        "sizes": [112, 56, 28],
        "sizes_text": "112×112 • 56×56 • 28×28",
        "max_bytes": 25 * 1024,
        "folder": "rewards",
    },
    "emotes": {
        "kind": "emotes",
        "emote_size": 512,
        "max_frames": 48,
        "sizes_text": "PNG / GIF / VIDEO • 512×512 • ≤1 MB",
        "max_bytes": 1024 * 1024,
        "folder": "emotes",
    },
}

LANGUAGES = [
    ("ru", "RU"),
    ("en", "EN"),
    ("de", "DE"),
    ("es", "ES"),
    ("it", "IT"),
    ("zh", "中文"),
]
LANG_LABELS = dict(LANGUAGES)

TRANSLATIONS = {
    "ru": {
        "window_title": APP_NAME,
        "lang_label": "Язык",
        "mode_subs": "Значки платных подписчиков",
        "mode_rewards": "Значки наград канала (баллы)",
        "mode_emotes": "Смайлики",
        "drop_line_2": "Перетащи или нажми • Без растягивания • Прозрачный фон",
        "open_folder": "Открыть папку",
        "dialog_title": "Выбери картинку, GIF или видео",
        "status_idle": "Режим: {mode} → сохранит в output/{folder}",
        "err_format": "Неподдерживаемый формат: {name}",
        "err_video_mode": "Видео доступно только в режиме «Смайлики»: {name}",
        "err_no_ffmpeg": "Для видео установи пакет imageio-ffmpeg",
        "err_general": "{name}: {error}",
        "warn_weight": "Готово, но проверь вес: {warnings} → {out_rel}",
        "warn_item": "{name} всё ещё {kb}КБ (>{limit_kb}КБ)",
        "done_ok": "Готово: {summary} → {out_rel}",
        "author_prefix": "Автор",
        "donate_btn": "Поддержать (DonationAlerts)",
        "kb": "КБ",
        "vid_title": "Предпросмотр смайлика GIF — {name}",
        "vid_start": "Начало (с):",
        "vid_end": "Конец (с):",
        "vid_fps": "FPS:",
        "vid_loop": "Повтор (цикл)",
        "vid_play": "Играть",
        "vid_pause": "Пауза",
        "vid_convert": "Конвертировать",
        "vid_converting": "Собираю GIF...",
        "vid_cancel": "Отмена",
        "vid_info": "Фрагмент: {start:.2f}с – {end:.2f}с • Кадров: {frames} (макс. {max_s:.0f}с)",
        "vid_loading": "Обновляю предпросмотр...",
    },
    "en": {
        "window_title": APP_NAME,
        "lang_label": "Language",
        "mode_subs": "Paid Sub Badges",
        "mode_rewards": "Channel Point Reward Badges",
        "mode_emotes": "Emotes",
        "drop_line_2": "Drop or click • No stretching • Transparent background",
        "open_folder": "Open folder",
        "dialog_title": "Choose an image, GIF, or video",
        "status_idle": "Mode: {mode} → saves to output/{folder}",
        "err_format": "Unsupported format: {name}",
        "err_video_mode": "Video is only supported in Emotes mode: {name}",
        "err_no_ffmpeg": "Install imageio-ffmpeg to process videos",
        "err_general": "{name}: {error}",
        "warn_weight": "Done, check file size: {warnings} → {out_rel}",
        "warn_item": "{name} is still {kb}KB (>{limit_kb}KB)",
        "done_ok": "Done: {summary} → {out_rel}",
        "author_prefix": "Author",
        "donate_btn": "Donate (DonationAlerts)",
        "kb": "KB",
        "vid_title": "GIF Emote Preview — {name}",
        "vid_start": "Start (s):",
        "vid_end": "End (s):",
        "vid_fps": "FPS:",
        "vid_loop": "Loop playback",
        "vid_play": "Play",
        "vid_pause": "Pause",
        "vid_convert": "Convert",
        "vid_converting": "Building GIF...",
        "vid_cancel": "Cancel",
        "vid_info": "Clip: {start:.2f}s – {end:.2f}s • Frames: {frames} (max {max_s:.0f}s)",
        "vid_loading": "Updating preview...",
    },
    "de": {
        "window_title": APP_NAME,
        "lang_label": "Sprache",
        "mode_subs": "Bezahlte Abo-Abzeichen",
        "mode_rewards": "Kanalpunkte-Belohnungsabzeichen",
        "mode_emotes": "Emotes",
        "drop_line_2": "Ziehen oder klicken • Kein Strecken • Transparenter Hintergrund",
        "open_folder": "Ordner öffnen",
        "dialog_title": "Bild, GIF oder Video auswählen",
        "status_idle": "Modus: {mode} → speichert in output/{folder}",
        "err_format": "Nicht unterstütztes Format: {name}",
        "err_video_mode": "Videos werden nur im Emotes-Modus unterstützt: {name}",
        "err_no_ffmpeg": "Installiere imageio-ffmpeg für Videos",
        "err_general": "{name}: {error}",
        "warn_weight": "Fertig, Dateigröße prüfen: {warnings} → {out_rel}",
        "warn_item": "{name} ist noch {kb} KB (>{limit_kb} KB)",
        "done_ok": "Fertig: {summary} → {out_rel}",
        "author_prefix": "Autor",
        "donate_btn": "Spenden (DonationAlerts)",
        "kb": "KB",
        "vid_title": "GIF-Emote-Vorschau — {name}",
        "vid_start": "Start (s):",
        "vid_end": "Ende (s):",
        "vid_fps": "FPS:",
        "vid_loop": "Schleife",
        "vid_play": "Abspielen",
        "vid_pause": "Pause",
        "vid_convert": "Konvertieren",
        "vid_converting": "Erstelle GIF...",
        "vid_cancel": "Abbrechen",
        "vid_info": "Ausschnitt: {start:.2f}s – {end:.2f}s • Frames: {frames} (max. {max_s:.0f}s)",
        "vid_loading": "Aktualisiere Vorschau...",
    },
    "es": {
        "window_title": APP_NAME,
        "lang_label": "Idioma",
        "mode_subs": "Insignias de subs de pago",
        "mode_rewards": "Insignias de recompensas de canal (puntos)",
        "mode_emotes": "Emotes",
        "drop_line_2": "Arrastra o haz clic • Sin estirar • Fondo transparente",
        "open_folder": "Abrir carpeta",
        "dialog_title": "Elige una imagen, GIF o video",
        "status_idle": "Modo: {mode} → guarda en output/{folder}",
        "err_format": "Formato no compatible: {name}",
        "err_video_mode": "El video solo está disponible en el modo Emotes: {name}",
        "err_no_ffmpeg": "Instala imageio-ffmpeg para procesar videos",
        "err_general": "{name}: {error}",
        "warn_weight": "Listo, revisa el peso: {warnings} → {out_rel}",
        "warn_item": "{name} sigue en {kb} KB (>{limit_kb} KB)",
        "done_ok": "Listo: {summary} → {out_rel}",
        "author_prefix": "Autor",
        "donate_btn": "Donar (DonationAlerts)",
        "kb": "KB",
        "vid_title": "Vista previa de emote GIF — {name}",
        "vid_start": "Inicio (s):",
        "vid_end": "Fin (s):",
        "vid_fps": "FPS:",
        "vid_loop": "Repetir en bucle",
        "vid_play": "Reproducir",
        "vid_pause": "Pausa",
        "vid_convert": "Convertir",
        "vid_converting": "Creando GIF...",
        "vid_cancel": "Cancelar",
        "vid_info": "Recorte: {start:.2f}s – {end:.2f}s • Cuadros: {frames} (máx. {max_s:.0f}s)",
        "vid_loading": "Actualizando vista previa...",
    },
    "it": {
        "window_title": APP_NAME,
        "lang_label": "Lingua",
        "mode_subs": "Badge abbonati a pagamento",
        "mode_rewards": "Badge ricompense canale (punti)",
        "mode_emotes": "Emote",
        "drop_line_2": "Trascina o clicca • Senza allungamento • Sfondo trasparente",
        "open_folder": "Apri cartella",
        "dialog_title": "Scegli un'immagine, una GIF o un video",
        "status_idle": "Modalità: {mode} → salva in output/{folder}",
        "err_format": "Formato non supportato: {name}",
        "err_video_mode": "I video sono supportati solo nella modalità Emote: {name}",
        "err_no_ffmpeg": "Installa imageio-ffmpeg per elaborare i video",
        "err_general": "{name}: {error}",
        "warn_weight": "Fatto, controlla il peso: {warnings} → {out_rel}",
        "warn_item": "{name} è ancora {kb} KB (>{limit_kb} KB)",
        "done_ok": "Fatto: {summary} → {out_rel}",
        "author_prefix": "Autore",
        "donate_btn": "Dona (DonationAlerts)",
        "kb": "KB",
        "vid_title": "Anteprima emote GIF — {name}",
        "vid_start": "Inizio (s):",
        "vid_end": "Fine (s):",
        "vid_fps": "FPS:",
        "vid_loop": "Ripeti in loop",
        "vid_play": "Play",
        "vid_pause": "Pausa",
        "vid_convert": "Converti",
        "vid_converting": "Creo GIF...",
        "vid_cancel": "Annulla",
        "vid_info": "Clip: {start:.2f}s – {end:.2f}s • Frame: {frames} (max {max_s:.0f}s)",
        "vid_loading": "Aggiornamento anteprima...",
    },
    "zh": {
        "window_title": APP_NAME,
        "lang_label": "语言",
        "mode_subs": "付费订阅徽章",
        "mode_rewards": "频道积分奖励徽章",
        "mode_emotes": "表情",
        "drop_line_2": "拖入或点击选择 • 不拉伸 • 透明背景",
        "open_folder": "打开文件夹",
        "dialog_title": "选择图片、GIF 或视频",
        "status_idle": "模式：{mode} → 保存至 output/{folder}",
        "err_format": "不支持的格式：{name}",
        "err_video_mode": "视频仅支持在“表情”模式下使用：{name}",
        "err_no_ffmpeg": "请安装 imageio-ffmpeg 以处理视频",
        "err_general": "{name}：{error}",
        "warn_weight": "已完成，请注意文件大小：{warnings} → {out_rel}",
        "warn_item": "{name} 仍为 {kb}KB (>{limit_kb}KB)",
        "done_ok": "已完成：{summary} → {out_rel}",
        "author_prefix": "作者",
        "donate_btn": "打赏支持 (DonationAlerts)",
        "kb": "KB",
        "vid_title": "GIF 表情预览 — {name}",
        "vid_start": "开始 (秒):",
        "vid_end": "结束 (秒):",
        "vid_fps": "帧率:",
        "vid_loop": "循环播放",
        "vid_play": "播放",
        "vid_pause": "暂停",
        "vid_convert": "转换",
        "vid_converting": "正在生成 GIF...",
        "vid_cancel": "取消",
        "vid_info": "片段：{start:.2f}s – {end:.2f}s • 帧数：{frames}（上限 {max_s:.0f}s）",
        "vid_loading": "正在更新预览...",
    },
}

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".mkv", ".avi"}
SUPPORTED_INPUT_EXTENSIONS = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_VIDEO_EXTENSIONS

_PIL_IMAGE_CACHE: dict[tuple, Image.Image] = {}


def _get_cached_pil(key: tuple, builder) -> Image.Image:
    cached = _PIL_IMAGE_CACHE.get(key)
    if cached is not None:
        return cached
    img = builder()
    if len(_PIL_IMAGE_CACHE) > 256:
        _PIL_IMAGE_CACHE.clear()
    _PIL_IMAGE_CACHE[key] = img
    return img


def get_hidden_subprocess_kwargs() -> dict:
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        return {
            "creationflags": subprocess.CREATE_NO_WINDOW,
            "startupinfo": startupinfo,
        }
    return {}


def enable_windows_cleartype():
    if sys.platform != "win32":
        return
    try:
        spi_setfontsmoothing = 0x004B
        spi_setfontsmoothingtype = 0x200B
        fe_fontsmoothingcleartype = 0x0002
        spif_updateinifile = 0x01
        spif_sendchange = 0x02

        user32 = ctypes.windll.user32
        user32.SystemParametersInfoW(
            spi_setfontsmoothing, 1, None, spif_updateinifile | spif_sendchange
        )
        user32.SystemParametersInfoW(
            spi_setfontsmoothingtype,
            0,
            ctypes.c_void_p(fe_fontsmoothingcleartype),
            spif_updateinifile | spif_sendchange,
        )
    except Exception:
        pass


def get_ui_font(size: int, weight: str = "normal", text: str = "") -> tuple[str, int, str]:
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in text)
    if sys.platform == "darwin":
        family = "PingFang SC" if has_cjk else "Helvetica Neue"
    elif sys.platform == "win32":
        family = "Microsoft YaHei UI" if has_cjk else "Segoe UI"
    else:
        family = "Noto Sans CJK SC" if has_cjk else "DejaVu Sans"
    return (family, size, weight)


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_author_name(lang: str) -> str:
    return AUTHOR_NAME_RU if lang == "ru" else AUTHOR_NAME_EN


def load_settings(settings_path: Path) -> tuple[str, str]:
    lang = "ru"
    theme = "night"
    try:
        if settings_path.exists():
            data = json.loads(settings_path.read_text(encoding="utf-8"))
            saved_lang = data.get("lang")
            saved_theme = data.get("theme")
            if saved_lang in TRANSLATIONS:
                lang = saved_lang
            if saved_theme in THEMES:
                theme = saved_theme
    except Exception:
        pass
    return lang, theme


def save_settings(settings_path: Path, lang: str, theme: str) -> None:
    try:
        settings_path.write_text(
            json.dumps({"lang": lang, "theme": theme}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def clean_dropped_path(raw_path: str) -> Path:
    cleaned = raw_path.strip()
    if cleaned.startswith("{") and cleaned.endswith("}"):
        cleaned = cleaned[1:-1]
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    return Path(cleaned)


def fit_to_square_no_stretch(rgba_img: Image.Image, target_size: int) -> Image.Image:
    w, h = rgba_img.size
    if w <= 0 or h <= 0:
        return Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))

    if w == target_size and h == target_size:
        return rgba_img

    scale = min(target_size / w, target_size / h)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))

    resample = (
        Image.Resampling.LANCZOS
        if (new_w < w or new_h < h)
        else Image.Resampling.BICUBIC
    )
    fitted = rgba_img.resize((new_w, new_h), resample)
    canvas = Image.new("RGBA", (target_size, target_size), (0, 0, 0, 0))

    offset_x = (target_size - new_w) // 2
    offset_y = (target_size - new_h) // 2
    canvas.paste(fitted, (offset_x, offset_y), fitted)
    return canvas


def save_png_under_limit(
    square_rgba: Image.Image, target_path: Path, max_bytes: int
) -> tuple[int, bool]:
    buf = io.BytesIO()
    square_rgba.save(buf, format="PNG", optimize=True, compress_level=9)
    data = buf.getvalue()
    if len(data) <= max_bytes:
        target_path.write_bytes(data)
        return len(data), True

    q_data = data
    for colors in (256, 192, 128, 96, 64, 48):
        quantized = square_rgba.quantize(
            colors=colors,
            method=Image.Quantize.FASTOCTREE,
            dither=Image.Dither.NONE,
        ).convert("RGBA")

        buf = io.BytesIO()
        quantized.save(buf, format="PNG", optimize=True, compress_level=9)
        q_data = buf.getvalue()
        if len(q_data) <= max_bytes:
            target_path.write_bytes(q_data)
            return len(q_data), True

    target_path.write_bytes(q_data)
    return len(q_data), False


def _frame_to_gif_palette_image(
    frame_rgba: Image.Image, max_colors: int, trans_template: Image.Image
) -> Image.Image:
    alpha = frame_rgba.getchannel("A")
    is_transparent = alpha.point(lambda a: 255 if a < 128 else 0, mode="L")

    rgb_q = (
        frame_rgba.convert("RGB")
        .quantize(
            colors=max(16, min(255, max_colors - 1)),
            method=Image.Quantize.FASTOCTREE,
            dither=Image.Dither.NONE,
        )
        .convert("P")
    )

    palette = rgb_q.getpalette() or []
    if len(palette) < 768:
        palette.extend([0] * (768 - len(palette)))
    palette[255 * 3 : 255 * 3 + 3] = [0, 0, 0]
    rgb_q.putpalette(palette[:768])

    combined = Image.composite(trans_template, rgb_q, is_transparent)
    combined.info["transparency"] = 255
    return combined


def build_gif_bytes(
    frames_rgba: list[Image.Image], durations_ms: list[int], max_colors: int = 256
) -> bytes:
    w, h = frames_rgba[0].size
    trans_template = Image.new("P", (w, h), 255)
    trans_template.putpalette([0] * 768)

    workers = min(8, len(frames_rgba))
    if workers > 1 and len(frames_rgba) >= 6:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            gif_frames = list(
                pool.map(
                    lambda f: _frame_to_gif_palette_image(f, max_colors, trans_template),
                    frames_rgba,
                )
            )
    else:
        gif_frames = [
            _frame_to_gif_palette_image(f, max_colors, trans_template) for f in frames_rgba
        ]

    out = io.BytesIO()
    first = gif_frames[0]
    rest = gif_frames[1:]
    first.save(
        out,
        format="GIF",
        save_all=True,
        append_images=rest,
        duration=durations_ms,
        loop=0,
        disposal=2,
        transparency=255,
        optimize=False,
    )
    return out.getvalue()


def save_frames_as_gif_under_limit(
    frames_rgba: list[Image.Image],
    durations_ms: list[int],
    out_path: Path,
    max_bytes: int,
) -> tuple[float, bool]:
    if not frames_rgba:
        raise ValueError("Empty animation frames")

    best_data = b""
    for colors in (256, 192, 128, 96, 64):
        data = build_gif_bytes(frames_rgba, durations_ms, max_colors=colors)
        best_data = data
        if len(data) <= max_bytes:
            out_path.write_bytes(data)
            return round(len(data) / 1024, 1), True

    if len(frames_rgba) > 16:
        stepped_frames = frames_rgba[::2]
        stepped_durs = [
            (durations_ms[i] + (durations_ms[i + 1] if i + 1 < len(durations_ms) else 0))
            for i in range(0, len(frames_rgba), 2)
        ]
        for colors in (192, 128, 64):
            data = build_gif_bytes(stepped_frames, stepped_durs, max_colors=colors)
            best_data = data
            if len(data) <= max_bytes:
                out_path.write_bytes(data)
                return round(len(data) / 1024, 1), True

    out_path.write_bytes(best_data)
    return round(len(best_data) / 1024, 1), False


def process_animated_emote(
    img: Image.Image,
    file_path: Path,
    output_dir: Path,
    target_size: int,
    max_frames: int,
    max_bytes: int,
) -> tuple[str, float, bool]:
    raw_frames = []
    raw_durations = []

    for frame in ImageSequence.Iterator(img):
        rgba_frame = frame.convert("RGBA")
        squared = fit_to_square_no_stretch(rgba_frame, target_size)
        raw_frames.append(squared)
        raw_durations.append(int(frame.info.get("duration", 80)))

    if not raw_frames:
        raise ValueError("Empty animation frames")

    if len(raw_frames) > max_frames:
        step = len(raw_frames) / max_frames
        indices = [min(len(raw_frames) - 1, int(i * step)) for i in range(max_frames)]
        frames = [raw_frames[i] for i in indices]
        durations = [raw_durations[i] for i in indices]
    else:
        frames = raw_frames
        durations = raw_durations

    out_name = f"{file_path.stem}_{target_size}x{target_size}.gif"
    out_path = output_dir / out_name
    kb, ok = save_frames_as_gif_under_limit(frames, durations, out_path, max_bytes)
    return out_name, kb, ok


def probe_video_duration(video_path: Path) -> float:
    if imageio_ffmpeg is None:
        raise RuntimeError("imageio-ffmpeg is not available")
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg_exe, "-i", str(video_path), "-f", "null", "-"]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        errors="replace",
        **get_hidden_subprocess_kwargs(),
    )
    stderr_text = proc.stderr or ""
    for line in stderr_text.splitlines():
        line_s = line.strip()
        if "Duration:" in line_s:
            part = line_s.split("Duration:", 1)[1].split(",", 1)[0].strip()
            try:
                h, m, s = part.split(":")
                total = float(h) * 3600 + float(m) * 60 + float(s)
                if total > 0:
                    return total
            except Exception:
                pass
    return 5.0


def extract_video_frames(
    video_path: Path,
    start_sec: float,
    end_sec: float,
    fps: int,
    target_size: int,
    max_frames: int,
    output_size: int | None = None,
) -> tuple[list[Image.Image], list[int]]:
    if imageio_ffmpeg is None:
        raise RuntimeError("imageio-ffmpeg is not available")

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    safe_start = max(0.0, float(start_sec))
    raw_duration = max(0.2, min(MAX_CLIP_SECONDS, float(end_sec) - safe_start))
    safe_fps = max(1, min(20, int(fps)))
    out_px = output_size if output_size else target_size

    vf_filter = (
        f"fps={safe_fps},"
        f"scale={out_px}:{out_px}:force_original_aspect_ratio=decrease:flags=lanczos:in_range=pc:out_range=pc,"
        f"pad={out_px}:{out_px}:(ow-iw)/2:(oh-ih)/2:color=black@0,format=rgba"
    )

    cmd = [
        ffmpeg_exe,
        "-ss",
        f"{safe_start:.3f}",
        "-t",
        f"{raw_duration:.3f}",
        "-i",
        str(video_path),
        "-vf",
        vf_filter,
        "-threads",
        "0",
        "-f",
        "image2pipe",
        "-pix_fmt",
        "rgba",
        "-vcodec",
        "rawvideo",
        "-loglevel",
        "error",
        "-",
    ]

    proc = subprocess.run(
        cmd,
        capture_output=True,
        check=True,
        **get_hidden_subprocess_kwargs(),
    )
    raw = proc.stdout

    frame_bytes = out_px * out_px * 4
    if frame_bytes <= 0 or len(raw) < frame_bytes:
        raise ValueError("Failed to decode video segment")

    total_decoded = len(raw) // frame_bytes
    frames_rgba = [
        Image.frombytes("RGBA", (out_px, out_px), raw[i * frame_bytes : (i + 1) * frame_bytes])
        for i in range(total_decoded)
    ]

    if len(frames_rgba) > max_frames:
        step = len(frames_rgba) / max_frames
        indices = [min(len(frames_rgba) - 1, int(i * step)) for i in range(max_frames)]
        frames_rgba = [frames_rgba[idx] for idx in indices]

    frame_duration_ms = max(40, int(round(1000 / safe_fps)))
    durations_ms = [frame_duration_ms] * len(frames_rgba)
    return frames_rgba, durations_ms


def process_image_file(
    file_path: Path, output_dir: Path, mode: dict
) -> list[tuple[str, float, bool]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []

    with Image.open(file_path) as img:
        is_animated = getattr(img, "is_animated", False) and getattr(img, "n_frames", 1) > 1

        if mode["kind"] == "badges":
            rgba_img = img.convert("RGBA")
            for size in mode["sizes"]:
                square_img = fit_to_square_no_stretch(rgba_img, size)
                out_name = f"{file_path.stem}_{size}x{size}.png"
                out_path = output_dir / out_name
                byte_len, ok = save_png_under_limit(square_img, out_path, mode["max_bytes"])
                results.append((out_name, round(byte_len / 1024, 1), ok))
        else:
            target_size = mode["emote_size"]
            if is_animated:
                out_name, kb, ok = process_animated_emote(
                    img,
                    file_path,
                    output_dir,
                    target_size=target_size,
                    max_frames=mode["max_frames"],
                    max_bytes=mode["max_bytes"],
                )
                results.append((out_name, kb, ok))
            else:
                rgba_img = img.convert("RGBA")
                square_img = fit_to_square_no_stretch(rgba_img, target_size)
                out_name = f"{file_path.stem}_{target_size}x{target_size}.png"
                out_path = output_dir / out_name
                byte_len, ok = save_png_under_limit(square_img, out_path, mode["max_bytes"])
                results.append((out_name, round(byte_len / 1024, 1), ok))

    return results


def get_mode_title(lang: str, mode_key: str) -> str:
    t = TRANSLATIONS[lang]
    return {
        "subs": t["mode_subs"],
        "rewards": t["mode_rewards"],
        "emotes": t["mode_emotes"],
    }[mode_key]


def _hex_to_rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def render_clean_pill_pil(
    width: int,
    height: int,
    bg_hex: str,
    parent_bg_hex: str,
    border_hex: str | None = None,
    radius: int = 8,
) -> Image.Image:
    key = ("pill", width, height, bg_hex, parent_bg_hex, border_hex, radius)

    def _build() -> Image.Image:
        scale = 4
        w_px = width * scale
        h_px = height * scale
        r_px = min(radius, height // 2) * scale

        img = Image.new("RGBA", (w_px, h_px), _hex_to_rgba(parent_bg_hex, 255))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle(
            [0, 0, w_px - 1, h_px - 1],
            radius=r_px,
            fill=_hex_to_rgba(bg_hex, 255),
            outline=_hex_to_rgba(border_hex, 255) if border_hex else None,
            width=scale if border_hex else 0,
        )
        return img.resize((width, height), Image.Resampling.LANCZOS)

    return _get_cached_pil(key, _build)


def render_clean_pill(
    width: int,
    height: int,
    bg_hex: str,
    parent_bg_hex: str,
    border_hex: str | None = None,
    radius: int = 8,
) -> ImageTk.PhotoImage:
    return ImageTk.PhotoImage(
        render_clean_pill_pil(width, height, bg_hex, parent_bg_hex, border_hex, radius)
    )


def render_theme_circle(
    diameter: int,
    is_night: bool,
    bg_hex: str,
    fg_hex: str,
    border_hex: str,
    parent_bg_hex: str,
) -> ImageTk.PhotoImage:
    key = ("theme", diameter, is_night, bg_hex, fg_hex, border_hex, parent_bg_hex)

    def _build() -> Image.Image:
        scale = 4
        size_px = diameter * scale
        img = Image.new("RGBA", (size_px, size_px), _hex_to_rgba(parent_bg_hex, 255))
        draw = ImageDraw.Draw(img)

        c = size_px / 2.0
        r = (diameter / 2.0) - 1.0
        r_px = r * scale

        draw.ellipse(
            [c - r_px, c - r_px, c + r_px, c + r_px],
            fill=_hex_to_rgba(bg_hex, 255),
            outline=_hex_to_rgba(border_hex, 255),
            width=max(2, scale),
        )

        fg = _hex_to_rgba(fg_hex, 255)
        if is_night:
            sun_r = 4.5 * scale
            draw.ellipse(
                [c - sun_r, c - sun_r, c + sun_r, c + sun_r],
                outline=fg,
                width=max(2, scale // 2),
            )
            for deg in range(0, 360, 45):
                rad = math.radians(deg)
                x1 = c + math.cos(rad) * (6.8 * scale)
                y1 = c + math.sin(rad) * (6.8 * scale)
                x2 = c + math.cos(rad) * (9.2 * scale)
                y2 = c + math.sin(rad) * (9.2 * scale)
                draw.line([x1, y1, x2, y2], fill=fg, width=max(2, scale // 2))
        else:
            moon_r = 7.5 * scale
            draw.ellipse([c - moon_r, c - moon_r, c + moon_r, c + moon_r], fill=fg)
            draw.ellipse(
                [
                    c - moon_r + 4.5 * scale,
                    c - moon_r - 1.8 * scale,
                    c + moon_r + 4.5 * scale,
                    c + moon_r - 1.8 * scale,
                ],
                fill=_hex_to_rgba(bg_hex, 255),
            )

        return img.resize((diameter, diameter), Image.Resampling.LANCZOS)

    return ImageTk.PhotoImage(_get_cached_pil(key, _build))


class CleanPillButton(tk.Canvas):
    def __init__(
        self,
        parent,
        width: int,
        height: int,
        command=None,
        with_folder_icon: bool = False,
        with_heart_icon: bool = False,
        font_size: int = 9,
        font_weight: str = "normal",
        radius: int = 8,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.btn_w = width
        self.btn_h = height
        self.command = command
        self.with_folder_icon = with_folder_icon
        self.with_heart_icon = with_heart_icon
        self.font_size = font_size
        self.font_weight = font_weight
        self.radius = radius
        self._photo = None
        self._hovered = False
        self._cfg = {}
        self._disabled = False
        self._last_drawn_state = None

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def set_disabled(self, disabled: bool):
        self._disabled = disabled
        self.configure(cursor="" if disabled else "hand2")
        self._redraw()

    def _on_enter(self, _event):
        if self._disabled:
            return
        self._hovered = True
        self._redraw()

    def _on_leave(self, _event):
        self._hovered = False
        self._redraw()

    def _on_click(self, _event):
        if not self._disabled and callable(self.command):
            self.command()

    def update_style(
        self,
        text: str,
        bg: str,
        hover_bg: str,
        fg: str,
        parent_bg: str,
        border: str | None = None,
    ):
        self._cfg = {
            "text": text,
            "bg": bg,
            "hover_bg": hover_bg,
            "fg": fg,
            "parent_bg": parent_bg,
            "border": border,
        }
        self.configure(bg=parent_bg)
        self._redraw()

    def _redraw(self):
        cfg = self._cfg
        if not cfg:
            return
        bg = cfg["hover_bg"] if (self._hovered and not self._disabled) else cfg["bg"]
        state_key = (
            cfg["text"],
            bg,
            cfg["fg"],
            cfg["parent_bg"],
            cfg["border"],
            self._disabled,
        )
        if state_key == self._last_drawn_state and self._photo is not None:
            return
        self._last_drawn_state = state_key

        self._photo = render_clean_pill(
            width=self.btn_w,
            height=self.btn_h,
            bg_hex=bg,
            parent_bg_hex=cfg["parent_bg"],
            border_hex=cfg["border"],
            radius=self.radius,
        )
        self.delete("all")
        cx = self.btn_w // 2
        cy = self.btn_h // 2
        self.create_image(cx, cy, image=self._photo)

        font_spec = get_ui_font(self.font_size, self.font_weight, cfg["text"])
        text_id = self.create_text(
            cx,
            cy,
            text=cfg["text"],
            font=font_spec,
            fill=cfg["fg"],
        )

        if self.with_folder_icon or self.with_heart_icon:
            bbox = self.bbox(text_id)
            icon_gap = 7
            icon_w = 13
            shift_x = (icon_w + icon_gap) // 2

            self.move(text_id, shift_x, 0)
            bbox = self.bbox(text_id)
            text_left = bbox[0] if bbox else (cx - 35)
            icon_x = text_left - icon_gap - icon_w

            if self.with_folder_icon:
                fy = cy - 4
                self.create_rectangle(
                    icon_x, fy + 2, icon_x + 12, fy + 10, outline=cfg["fg"], width=1
                )
                self.create_rectangle(
                    icon_x, fy, icon_x + 6, fy + 3, outline=cfg["fg"], width=1
                )
            elif self.with_heart_icon:
                hx = icon_x + 6
                hy = cy
                self.create_oval(hx - 4, hy - 4, hx, hy, fill=cfg["fg"], outline="")
                self.create_oval(hx, hy - 4, hx + 4, hy, fill=cfg["fg"], outline="")
                self.create_polygon(
                    hx - 4, hy - 1, hx + 4, hy - 1, hx, hy + 5, fill=cfg["fg"], outline=""
                )


def open_video_emote_preview_dialog(
    parent: tk.Misc,
    video_path: Path,
    output_dir: Path,
    mode: dict,
    lang: str,
    theme_key: str,
    on_done,
):
    t = TRANSLATIONS[lang]
    th = THEMES[theme_key]
    total_dur = max(0.5, round(probe_video_duration(video_path), 2))
    default_end = min(total_dur, 2.5)
    if default_end <= 0.2:
        default_end = total_dur

    target_size = mode["emote_size"]
    max_frames = mode["max_frames"]
    max_bytes = mode["max_bytes"]
    preview_px = 256

    win = tk.Toplevel(parent)
    win.title(t["vid_title"].format(name=video_path.name))
    win.geometry("490x530")
    win.minsize(450, 490)
    win.configure(bg=th["app_bg"])
    win.transient(parent)
    win.grab_set()

    preview_tk_frames: list[ImageTk.PhotoImage] = []
    preview_durations: list[int] = []
    frame_index = 0
    is_playing = True
    is_busy = False
    anim_job = None
    debounce_job = None

    container = tk.Frame(win, bg=th["app_bg"])
    container.pack(fill="both", expand=True, padx=14, pady=12)

    preview_canvas = tk.Canvas(
        container,
        width=preview_px,
        height=preview_px,
        bg=th["card_bg"],
        highlightthickness=1,
        highlightbackground=th["border_subtle"],
        bd=0,
    )
    preview_canvas.pack(pady=(0, 8))
    canvas_img_id = preview_canvas.create_image(preview_px // 2, preview_px // 2)

    info_label = tk.Label(
        container,
        text="",
        font=get_ui_font(9, "normal"),
        fg=th["text_secondary"],
        bg=th["app_bg"],
    )
    info_label.pack(pady=(0, 8))

    controls_card = tk.Frame(
        container,
        bg=th["card_bg"],
        highlightthickness=1,
        highlightbackground=th["border_subtle"],
    )
    controls_card.pack(fill="x", pady=(0, 10), padx=2)

    start_var = tk.DoubleVar(value=0.0)
    end_var = tk.DoubleVar(value=default_end)
    fps_var = tk.IntVar(value=12)

    def _clamp_range(_val=None):
        s_val = max(0.0, min(total_dur - 0.2, float(start_var.get())))
        e_val = float(end_var.get())
        if e_val <= s_val + 0.2:
            e_val = min(total_dur, s_val + 0.5)
        if e_val - s_val > MAX_CLIP_SECONDS:
            e_val = min(total_dur, s_val + MAX_CLIP_SECONDS)
        start_var.set(round(s_val, 2))
        end_var.set(round(e_val, 2))

    row1 = tk.Frame(controls_card, bg=th["card_bg"])
    row1.pack(fill="x", padx=10, pady=(8, 4))
    tk.Label(
        row1,
        text=t["vid_start"],
        font=get_ui_font(9, "normal"),
        fg=th["text_secondary"],
        bg=th["card_bg"],
        width=12,
        anchor="w",
    ).pack(side="left")
    start_scale = tk.Scale(
        row1,
        from_=0.0,
        to=total_dur,
        resolution=0.05,
        orient="horizontal",
        variable=start_var,
        bg=th["card_bg"],
        fg=th["text_primary"],
        highlightthickness=0,
        troughcolor=th["surface_bg"],
        activebackground=th["accent_bg"],
    )
    start_scale.pack(side="left", fill="x", expand=True)

    row2 = tk.Frame(controls_card, bg=th["card_bg"])
    row2.pack(fill="x", padx=10, pady=(2, 6))
    tk.Label(
        row2,
        text=t["vid_end"],
        font=get_ui_font(9, "normal"),
        fg=th["text_secondary"],
        bg=th["card_bg"],
        width=12,
        anchor="w",
    ).pack(side="left")
    end_scale = tk.Scale(
        row2,
        from_=0.1,
        to=total_dur,
        resolution=0.05,
        orient="horizontal",
        variable=end_var,
        bg=th["card_bg"],
        fg=th["text_primary"],
        highlightthickness=0,
        troughcolor=th["surface_bg"],
        activebackground=th["accent_bg"],
    )
    end_scale.pack(side="left", fill="x", expand=True)

    row3 = tk.Frame(controls_card, bg=th["card_bg"])
    row3.pack(fill="x", padx=10, pady=(2, 8))
    tk.Label(
        row3,
        text=t["vid_fps"],
        font=get_ui_font(9, "normal"),
        fg=th["text_secondary"],
        bg=th["card_bg"],
    ).pack(side="left")
    fps_spin = tk.Spinbox(
        row3,
        from_=1,
        to=20,
        width=5,
        textvariable=fps_var,
        font=get_ui_font(9, "normal"),
        bg=th["surface_bg"],
        fg=th["text_primary"],
        buttonbackground=th["surface_hover"],
        relief="flat",
    )
    fps_spin.pack(side="left", padx=(6, 16))

    loop_var = tk.BooleanVar(value=True)
    loop_cb = tk.Checkbutton(
        row3,
        text=t["vid_loop"],
        variable=loop_var,
        font=get_ui_font(9, "normal"),
        fg=th["text_primary"],
        bg=th["card_bg"],
        selectcolor=th["surface_bg"],
        activebackground=th["card_bg"],
        activeforeground=th["text_primary"],
        highlightthickness=0,
    )
    loop_cb.pack(side="left")

    def show_frame(idx: int):
        if not preview_tk_frames:
            return
        safe_idx = idx % len(preview_tk_frames)
        preview_canvas.itemconfigure(canvas_img_id, image=preview_tk_frames[safe_idx])

    def rebuild_preview_frames():
        nonlocal preview_tk_frames, preview_durations, frame_index
        if not win.winfo_exists():
            return

        _clamp_range()
        s_val = float(start_var.get())
        e_val = float(end_var.get())
        fps_val = max(1, min(20, int(fps_var.get() or 12)))

        try:
            frames, durs = extract_video_frames(
                video_path,
                s_val,
                e_val,
                fps_val,
                target_size,
                max_frames,
                output_size=preview_px,
            )
            if not win.winfo_exists():
                return
            preview_durations = durs
            preview_tk_frames = [ImageTk.PhotoImage(f) for f in frames]
            frame_index = 0
            info_label.configure(
                text=t["vid_info"].format(
                    start=s_val,
                    end=e_val,
                    frames=len(preview_tk_frames),
                    max_s=MAX_CLIP_SECONDS,
                )
            )
            show_frame(0)
        except Exception as exc:
            if not win.winfo_exists():
                return
            preview_canvas.delete("err_txt")
            preview_canvas.create_text(
                preview_px // 2,
                preview_px // 2,
                text=str(exc),
                fill=th["err_status_fg"],
                font=get_ui_font(8, "normal"),
                tags="err_txt",
            )

    def schedule_rebuild(_event=None):
        nonlocal debounce_job
        if not win.winfo_exists() or is_busy:
            return
        _clamp_range()
        if debounce_job is not None:
            win.after_cancel(debounce_job)
        info_label.configure(text=t["vid_loading"])
        debounce_job = win.after(140, rebuild_preview_frames)

    def tick_animation():
        nonlocal frame_index, anim_job
        if not win.winfo_exists():
            return
        if is_playing and not is_busy and preview_tk_frames:
            show_frame(frame_index)
            delay = preview_durations[frame_index % len(preview_durations)]
            frame_index += 1
            if frame_index >= len(preview_tk_frames):
                if loop_var.get():
                    frame_index = 0
                else:
                    frame_index = len(preview_tk_frames) - 1
            anim_job = win.after(delay, tick_animation)
        else:
            anim_job = win.after(90, tick_animation)

    def toggle_play():
        nonlocal is_playing
        if is_busy:
            return
        is_playing = not is_playing
        btn_play.update_style(
            text=t["vid_pause"] if is_playing else t["vid_play"],
            bg=th["surface_bg"],
            hover_bg=th["surface_hover"],
            fg=th["text_primary"],
            parent_bg=th["app_bg"],
            border=th["border_subtle"],
        )

    def cleanup_jobs():
        nonlocal anim_job, debounce_job
        if anim_job is not None:
            win.after_cancel(anim_job)
            anim_job = None
        if debounce_job is not None:
            win.after_cancel(debounce_job)
            debounce_job = None

    def set_busy_state(busy: bool):
        nonlocal is_busy
        is_busy = busy
        btn_convert.set_disabled(busy)
        btn_cancel.set_disabled(busy)
        btn_play.set_disabled(busy)
        btn_convert.update_style(
            text=t["vid_converting"] if busy else t["vid_convert"],
            bg=th["surface_bg"] if busy else th["accent_bg"],
            hover_bg=th["surface_bg"] if busy else th["accent_hover"],
            fg=th["text_secondary"] if busy else "#ffffff",
            parent_bg=th["app_bg"],
            border=th["border_subtle"] if busy else None,
        )

    def do_convert():
        if is_busy:
            return
        _clamp_range()
        s_val = float(start_var.get())
        e_val = float(end_var.get())
        fps_val = max(1, min(20, int(fps_var.get() or 12)))

        cleanup_jobs()
        set_busy_state(True)
        info_label.configure(text=t["vid_converting"])

        def _worker():
            try:
                frames, durs = extract_video_frames(
                    video_path,
                    s_val,
                    e_val,
                    fps_val,
                    target_size,
                    max_frames,
                    output_size=target_size,
                )
                output_dir.mkdir(parents=True, exist_ok=True)
                out_name = f"{video_path.stem}_{target_size}x{target_size}.gif"
                out_path = output_dir / out_name
                kb, ok = save_frames_as_gif_under_limit(frames, durs, out_path, max_bytes)

                def _finish_ok():
                    if win.winfo_exists():
                        win.destroy()
                    on_done([(out_name, kb, ok)], None)

                parent.after(0, _finish_ok)
            except Exception as exc:
                err_msg = str(exc)

                def _finish_err():
                    if win.winfo_exists():
                        win.destroy()
                    on_done([], err_msg)

                parent.after(0, _finish_err)

        threading.Thread(target=_worker, daemon=True).start()

    def do_cancel():
        if is_busy:
            return
        cleanup_jobs()
        win.destroy()
        on_done([], None)

    btns_row = tk.Frame(container, bg=th["app_bg"])
    btns_row.pack(fill="x", pady=(4, 0))

    btn_play = CleanPillButton(
        btns_row, width=105, height=32, font_size=9, command=toggle_play
    )
    btn_play.pack(side="left")
    btn_play.update_style(
        text=t["vid_pause"],
        bg=th["surface_bg"],
        hover_bg=th["surface_hover"],
        fg=th["text_primary"],
        parent_bg=th["app_bg"],
        border=th["border_subtle"],
    )

    btn_convert = CleanPillButton(
        btns_row, width=155, height=32, font_size=9, command=do_convert
    )
    btn_convert.pack(side="right", padx=(6, 0))
    btn_convert.update_style(
        text=t["vid_convert"],
        bg=th["accent_bg"],
        hover_bg=th["accent_hover"],
        fg="#ffffff",
        parent_bg=th["app_bg"],
    )

    btn_cancel = CleanPillButton(
        btns_row, width=100, height=32, font_size=9, command=do_cancel
    )
    btn_cancel.pack(side="right")
    btn_cancel.update_style(
        text=t["vid_cancel"],
        bg=th["surface_bg"],
        hover_bg=th["surface_hover"],
        fg=th["text_secondary"],
        parent_bg=th["app_bg"],
        border=th["border_subtle"],
    )

    start_scale.configure(command=schedule_rebuild)
    end_scale.configure(command=schedule_rebuild)
    fps_spin.configure(command=schedule_rebuild)
    fps_spin.bind("<Return>", schedule_rebuild)
    fps_spin.bind("<FocusOut>", schedule_rebuild)

    win.protocol("WM_DELETE_WINDOW", do_cancel)
    rebuild_preview_frames()
    tick_animation()


def _create_root_window() -> tuple[tk.Tk, bool]:
    if _HAS_TKINTER_DND and TkinterDnD is not None:
        try:
            return TkinterDnD.Tk(), True
        except Exception:
            pass
    return tk.Tk(), False


def main():
    enable_windows_cleartype()

    app_dir = get_app_dir()
    base_output_dir = app_dir / "output"
    settings_path = app_dir / "settings.json"
    icon_ico_path = app_dir / "icon.ico"
    icon_png_path = app_dir / "icon.png"

    current_mode_key = "subs"
    current_lang, current_theme = load_settings(settings_path)
    reset_timer_id = None
    feedback_override = None
    theme_icon_photo = None
    drop_bg_photo = None
    app_icon_photo = None

    root, dnd_enabled = _create_root_window()
    root.title(TRANSLATIONS[current_lang]["window_title"])
    root.geometry("760x505")
    root.minsize(740, 480)

    if sys.platform == "win32" and icon_ico_path.exists():
        try:
            root.iconbitmap(default=str(icon_ico_path))
        except Exception:
            pass

    icon_source = icon_png_path if icon_png_path.exists() else (icon_ico_path if icon_ico_path.exists() else None)
    if icon_source is not None:
        try:
            with Image.open(icon_source) as icon_img:
                app_icon_photo = ImageTk.PhotoImage(icon_img.convert("RGBA"))
            root.iconphoto(True, app_icon_photo)
        except Exception:
            pass

    main_container = tk.Frame(root)
    main_container.pack(fill="both", expand=True, padx=16, pady=(12, 12))

    top_panel = tk.Frame(main_container)
    top_panel.pack(fill="x", pady=(0, 8))

    lang_caption = tk.Label(top_panel, text="", font=get_ui_font(9, "normal"))
    lang_caption.pack(side="left", padx=(2, 8))

    lang_buttons = {}
    for code, _label in LANGUAGES:
        b = CleanPillButton(
            top_panel,
            width=36,
            height=26,
            font_size=9,
            font_weight="normal",
            radius=7,
        )
        b.pack(side="left", padx=(0, 3))
        lang_buttons[code] = b

    btn_open_folder = CleanPillButton(
        top_panel,
        width=165,
        height=28,
        font_size=9,
        font_weight="normal",
        with_folder_icon=True,
        radius=7,
    )
    btn_open_folder.pack(side="right")

    modes_bar = tk.Frame(main_container)
    modes_bar.pack(fill="x", pady=(0, 10))

    btn_subs = CleanPillButton(
        modes_bar, width=225, height=36, font_size=9, font_weight="normal", radius=8
    )
    btn_subs.pack(side="left", expand=True, padx=(0, 4))

    btn_rewards = CleanPillButton(
        modes_bar, width=245, height=36, font_size=9, font_weight="normal", radius=8
    )
    btn_rewards.pack(side="left", expand=True, padx=(4, 4))

    btn_emotes = CleanPillButton(
        modes_bar, width=145, height=36, font_size=9, font_weight="normal", radius=8
    )
    btn_emotes.pack(side="left", expand=True, padx=(4, 0))

    drop_canvas = tk.Canvas(
        main_container,
        highlightthickness=0,
        bd=0,
        cursor="hand2",
    )
    drop_canvas.pack(fill="both", expand=True, pady=(0, 6))

    status_label = tk.Label(
        main_container,
        text="",
        font=get_ui_font(9, "normal"),
        justify="center",
    )
    status_label.pack(pady=(0, 6))

    footer_block = tk.Frame(main_container)
    footer_block.pack(fill="x")

    btn_theme = tk.Canvas(
        footer_block,
        width=36,
        height=36,
        highlightthickness=0,
        bd=0,
        cursor="hand2",
    )
    btn_theme.pack(side="left", anchor="sw", padx=(2, 0))

    footer_center = tk.Frame(footer_block)
    footer_center.pack(expand=True)

    author_label = tk.Label(
        footer_center,
        text="",
        font=get_ui_font(8, "normal"),
        justify="center",
    )
    author_label.pack()

    mail_label = tk.Label(
        footer_center,
        text="",
        font=get_ui_font(8, "normal"),
        justify="center",
    )
    mail_label.pack(pady=(1, 5))

    btn_donate = CleanPillButton(
        footer_center,
        width=215,
        height=30,
        font_size=9,
        font_weight="normal",
        with_heart_icon=True,
        radius=8,
        command=lambda: webbrowser.open(DONATE_URL),
    )
    btn_donate.pack()

    mode_buttons = {
        "subs": btn_subs,
        "rewards": btn_rewards,
        "emotes": btn_emotes,
    }

    def get_current_output_dir() -> Path:
        return base_output_dir / MODES[current_mode_key]["folder"]

    def open_output_folder():
        out_dir = get_current_output_dir()
        out_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(out_dir))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(out_dir)])
        else:
            subprocess.Popen(["xdg-open", str(out_dir)])

    def draw_drop_zone():
        nonlocal drop_bg_photo
        th = THEMES[current_theme]
        t = TRANSLATIONS[current_lang]
        mode = MODES[current_mode_key]
        mode_name = get_mode_title(current_lang, current_mode_key)

        w = max(200, drop_canvas.winfo_width())
        h = max(130, drop_canvas.winfo_height())

        fill_color = feedback_override[0] if feedback_override else th["drop_bg"]
        border_color = feedback_override[1] if feedback_override else th["drop_dash"]
        text_color = feedback_override[2] if feedback_override else th["text_primary"]
        icon_accent = th["accent_light"] if current_theme == "night" else th["accent_bg"]

        key = ("drop_box", w, h, fill_color, border_color, th["app_bg"])

        def _build_box() -> Image.Image:
            scale = 2
            w_px = w * scale
            h_px = h * scale
            pad = 2 * scale
            r = 12 * scale

            img = Image.new("RGBA", (w_px, h_px), _hex_to_rgba(th["app_bg"], 255))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle(
                [pad, pad, w_px - pad - 1, h_px - pad - 1],
                radius=r,
                fill=_hex_to_rgba(fill_color, 255),
                outline=_hex_to_rgba(border_color, 255),
                width=max(2, scale),
            )
            return img.resize((w, h), Image.Resampling.LANCZOS)

        drop_bg_photo = ImageTk.PhotoImage(_get_cached_pil(key, _build_box))

        drop_canvas.configure(bg=th["app_bg"])
        drop_canvas.delete("all")
        drop_canvas.create_image(w // 2, h // 2, image=drop_bg_photo)

        cx = w // 2
        cy = h // 2 - 20

        drop_canvas.create_oval(cx - 18, cy - 5, cx + 3, cy + 12, outline=icon_accent, width=1)
        drop_canvas.create_oval(cx - 6, cy - 13, cx + 12, cy + 9, outline=icon_accent, width=1)
        drop_canvas.create_oval(cx + 2, cy - 7, cx + 20, cy + 12, outline=icon_accent, width=1)
        drop_canvas.create_rectangle(cx - 14, cy + 3, cx + 16, cy + 12, fill=fill_color, outline="")
        drop_canvas.create_line(cx - 14, cy + 12, cx + 16, cy + 12, fill=icon_accent, width=1)
        drop_canvas.create_line(cx + 1, cy + 9, cx + 1, cy - 2, fill=icon_accent, width=1)
        drop_canvas.create_line(cx - 4, cy + 2, cx + 1, cy - 3, fill=icon_accent, width=1)
        drop_canvas.create_line(cx + 6, cy + 2, cx + 1, cy - 3, fill=icon_accent, width=1)

        drop_canvas.create_text(
            cx,
            cy + 32,
            text=mode_name,
            font=get_ui_font(11, "normal", mode_name),
            fill=text_color,
        )
        drop_canvas.create_text(
            cx,
            cy + 55,
            text=t["drop_line_2"],
            font=get_ui_font(9, "normal", t["drop_line_2"]),
            fill=th["text_secondary"] if not feedback_override else text_color,
        )
        drop_canvas.create_text(
            cx,
            cy + 76,
            text=mode["sizes_text"],
            font=get_ui_font(9, "normal", mode["sizes_text"]),
            fill=icon_accent if not feedback_override else text_color,
        )

    def clear_feedback():
        nonlocal feedback_override, reset_timer_id
        reset_timer_id = None
        feedback_override = None
        refresh_ui()

    def schedule_feedback_reset(delay_ms: int):
        nonlocal reset_timer_id
        if reset_timer_id is not None:
            root.after_cancel(reset_timer_id)
        reset_timer_id = root.after(delay_ms, clear_feedback)

    def show_result_feedback(summary_parts: list[str], warnings: list[str], errors: list[str]):
        nonlocal feedback_override
        t = TRANSLATIONS[current_lang]
        th = THEMES[current_theme]
        mode = MODES[current_mode_key]
        out_rel = f"output/{mode['folder']}"

        if errors:
            feedback_override = (
                th["err_bg"],
                th["err_border"],
                th["err_fg"],
                " | ".join(errors),
                th["err_status_fg"],
            )
            draw_drop_zone()
            status_label.configure(text=feedback_override[3], fg=feedback_override[4])
            schedule_feedback_reset(2000)
        elif warnings:
            msg = t["warn_weight"].format(warnings=" | ".join(warnings), out_rel=out_rel)
            feedback_override = (
                th["warn_bg"],
                th["warn_border"],
                th["warn_fg"],
                msg,
                th["warn_status_fg"],
            )
            draw_drop_zone()
            status_label.configure(text=msg, fg=feedback_override[4])
            schedule_feedback_reset(2400)
        elif summary_parts:
            msg = t["done_ok"].format(summary="; ".join(summary_parts), out_rel=out_rel)
            feedback_override = (
                th["ok_bg"],
                th["ok_border"],
                th["ok_fg"],
                msg,
                th["ok_status_fg"],
            )
            draw_drop_zone()
            status_label.configure(text=msg, fg=feedback_override[4])
            schedule_feedback_reset(1700)

    def handle_paths(raw_paths: list[str] | tuple[str, ...]):
        if not raw_paths:
            return

        t = TRANSLATIONS[current_lang]
        mode = MODES[current_mode_key]
        out_dir = get_current_output_dir()

        summary_parts = []
        warnings = []
        errors = []
        video_to_preview: Path | None = None

        for raw in raw_paths:
            file_path = clean_dropped_path(str(raw))
            if not file_path.exists() or not file_path.is_file():
                continue
            ext = file_path.suffix.lower()

            if ext in SUPPORTED_VIDEO_EXTENSIONS:
                if current_mode_key != "emotes":
                    errors.append(t["err_video_mode"].format(name=file_path.name))
                    continue
                if imageio_ffmpeg is None:
                    errors.append(t["err_no_ffmpeg"])
                    continue
                if video_to_preview is None:
                    video_to_preview = file_path
                continue

            if ext not in SUPPORTED_IMAGE_EXTENSIONS:
                errors.append(t["err_format"].format(name=file_path.name))
                continue

            try:
                file_results = process_image_file(file_path, out_dir, mode)
                sizes_info = ", ".join(f"{kb}{t['kb']}" for _, kb, _ in file_results)
                summary_parts.append(f"{file_path.stem} ({sizes_info})")

                limit_kb = mode["max_bytes"] // 1024
                for out_name, kb, ok in file_results:
                    if not ok:
                        warnings.append(
                            t["warn_item"].format(name=out_name, kb=kb, limit_kb=limit_kb)
                        )
            except Exception as exc:
                errors.append(t["err_general"].format(name=file_path.name, error=exc))

        if video_to_preview is not None:
            def _after_video(vid_results, vid_error):
                if vid_error:
                    errors.append(t["err_general"].format(name=video_to_preview.name, error=vid_error))
                elif vid_results:
                    sizes_info = ", ".join(f"{kb}{t['kb']}" for _, kb, _ in vid_results)
                    summary_parts.append(f"{video_to_preview.stem} ({sizes_info})")
                    limit_kb = mode["max_bytes"] // 1024
                    for out_name, kb, ok in vid_results:
                        if not ok:
                            warnings.append(
                                t["warn_item"].format(name=out_name, kb=kb, limit_kb=limit_kb)
                            )
                show_result_feedback(summary_parts, warnings, errors)

            open_video_emote_preview_dialog(
                parent=root,
                video_path=video_to_preview,
                output_dir=out_dir,
                mode=mode,
                lang=current_lang,
                theme_key=current_theme,
                on_done=_after_video,
            )
            return

        show_result_feedback(summary_parts, warnings, errors)

    def pick_files_dialog(_event=None):
        t = TRANSLATIONS[current_lang]
        filetypes = (
            [
                ("Images, GIF & Video", "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.mp4 *.webm *.mov *.mkv *.avi"),
                ("All files", "*.*"),
            ]
            if current_mode_key == "emotes"
            else [
                ("Images & GIF", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"),
                ("All files", "*.*"),
            ]
        )
        selected = filedialog.askopenfilenames(
            parent=root,
            title=t["dialog_title"],
            filetypes=filetypes,
        )
        if selected:
            handle_paths(selected)

    def refresh_ui():
        nonlocal theme_icon_photo
        t = TRANSLATIONS[current_lang]
        th = THEMES[current_theme]
        mode = MODES[current_mode_key]
        mode_name = get_mode_title(current_lang, current_mode_key)

        root.title(t["window_title"])
        root.configure(bg=th["app_bg"])
        main_container.configure(bg=th["app_bg"])
        top_panel.configure(bg=th["app_bg"])
        modes_bar.configure(bg=th["app_bg"])
        footer_block.configure(bg=th["app_bg"])
        footer_center.configure(bg=th["app_bg"])

        lang_caption.configure(
            text=t["lang_label"],
            font=get_ui_font(9, "normal", t["lang_label"]),
            fg=th["text_secondary"],
            bg=th["app_bg"],
        )

        for code, b in lang_buttons.items():
            b.command = lambda c=code: set_lang(c)
            is_active = code == current_lang
            b.update_style(
                text=LANG_LABELS[code],
                bg=th["surface_active_bg"] if is_active else th["surface_bg"],
                hover_bg=th["surface_active_hover"] if is_active else th["surface_hover"],
                fg="#ffffff" if is_active else th["text_secondary"],
                parent_bg=th["app_bg"],
                border=None if is_active else th["border_subtle"],
            )

        btn_open_folder.command = open_output_folder
        btn_open_folder.update_style(
            text=t["open_folder"],
            bg=th["surface_bg"],
            hover_bg=th["surface_hover"],
            fg=th["text_primary"],
            parent_bg=th["app_bg"],
            border=th["border_subtle"],
        )

        for key, btn in mode_buttons.items():
            btn.command = lambda k=key: set_mode(k)
            is_active = key == current_mode_key
            btn.update_style(
                text=get_mode_title(current_lang, key),
                bg=th["accent_bg"] if is_active else th["surface_bg"],
                hover_bg=th["accent_hover"] if is_active else th["surface_hover"],
                fg="#ffffff" if is_active else th["text_secondary"],
                parent_bg=th["app_bg"],
                border=None if is_active else th["border_subtle"],
            )

        btn_donate.update_style(
            text=t["donate_btn"],
            bg=th["donate_bg"],
            hover_bg=th["donate_hover"],
            fg=th["donate_fg"],
            parent_bg=th["app_bg"],
            border=None,
        )

        btn_theme.configure(bg=th["app_bg"])
        theme_icon_photo = render_theme_circle(
            diameter=32,
            is_night=(current_theme == "night"),
            bg_hex=th["surface_bg"],
            fg_hex=th["accent_light"] if current_theme == "night" else th["text_primary"],
            border_hex=th["border_subtle"],
            parent_bg_hex=th["app_bg"],
        )
        btn_theme.delete("all")
        btn_theme.create_image(18, 18, image=theme_icon_photo)

        draw_drop_zone()

        status_text = (
            feedback_override[3]
            if feedback_override
            else t["status_idle"].format(mode=mode_name, folder=mode["folder"])
        )
        status_label.configure(
            text=status_text,
            font=get_ui_font(9, "normal", status_text),
            fg=feedback_override[4] if feedback_override else th["text_secondary"],
            bg=th["app_bg"],
        )

        author_text = f"{t['author_prefix']}: {get_author_name(current_lang)}"
        author_label.configure(
            text=author_text,
            font=get_ui_font(8, "normal", author_text),
            fg=th["text_secondary"],
            bg=th["app_bg"],
        )

        mail_text = f"mail: {AUTHOR_EMAIL}"
        mail_label.configure(
            text=mail_text,
            font=get_ui_font(8, "normal", mail_text),
            fg=th["text_muted"],
            bg=th["app_bg"],
        )

    def toggle_theme(_event=None):
        nonlocal current_theme
        current_theme = "day" if current_theme == "night" else "night"
        save_settings(settings_path, current_lang, current_theme)
        refresh_ui()

    def set_mode(mode_key: str):
        nonlocal current_mode_key
        current_mode_key = mode_key
        refresh_ui()

    def set_lang(lang_code: str):
        nonlocal current_lang
        if lang_code in TRANSLATIONS:
            current_lang = lang_code
            save_settings(settings_path, current_lang, current_theme)
            refresh_ui()

    btn_theme.bind("<Button-1>", toggle_theme)
    drop_canvas.bind("<Configure>", lambda _e: draw_drop_zone())
    drop_canvas.bind("<Button-1>", pick_files_dialog)

    if dnd_enabled and DND_FILES is not None:
        def on_drop(event):
            paths = root.tk.splitlist(event.data)
            handle_paths(paths)

        try:
            drop_canvas.drop_target_register(DND_FILES)
            drop_canvas.dnd_bind("<<Drop>>", on_drop)
        except Exception:
            pass

    refresh_ui()
    root.mainloop()


if __name__ == "__main__":
    main()
