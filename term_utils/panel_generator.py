# term_utils/panel_generator.py
import base64
import io
import os

from songs_utils.button_generator import (
    generate_button_well_png,
    generate_icon_png,
    generate_keycap_png,
    generate_panel_png,
)
from songs_utils.fader_generator import (
    generate_panel_knob_png,
    generate_panel_track_png,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "term")


def save_term_panel_assets():
    """Генерирует HD-ассеты боковой консоли, фейдера масштаба и триггер-пэда подтверждения для словаря."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    panel_dark = generate_panel_png(light_theme=False, with_dividers=False)
    panel_light = generate_panel_png(light_theme=True, with_dividers=False)

    track_img, track_meta = generate_panel_track_png()
    knob_img, knob_meta = generate_panel_knob_png()

    well_dark = generate_button_well_png(light_theme=False)
    up_dark, up_meta = generate_keycap_png(pressed=False, light_theme=False)
    down_dark, down_meta = generate_keycap_png(pressed=True, light_theme=False)

    well_light = generate_button_well_png(light_theme=True)
    up_light, _ = generate_keycap_png(pressed=False, light_theme=True)
    down_light, _ = generate_keycap_png(pressed=True, light_theme=True)

    back_icon = generate_icon_png("back")

    def to_b64(img):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("utf-8")

    out_path = os.path.join(OUTPUT_DIR, "term_panel_assets.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('"""HD-текстуры боковой рэковой панели, фейдера и триггер-пэда для экрана термина."""\n\n')
        f.write(f"PANEL_SIZE = {panel_dark.size}\n")
        f.write(f"TRACK_SIZE = {track_img.size}\n")
        f.write(f"TRACK_META = {repr(track_meta)}\n")
        f.write(f"KNOB_SIZE = {knob_img.size}\n")
        f.write(f"KNOB_META = {repr(knob_meta)}\n")
        f.write(f"BUTTON_SIZE = {well_dark.size}\n")
        f.write(f"UP_META = {repr(up_meta)}\n")
        f.write(f"DOWN_META = {repr(down_meta)}\n\n")
        f.write(f'PANEL_DARK_B64 = "{to_b64(panel_dark)}"\n')
        f.write(f'PANEL_LIGHT_B64 = "{to_b64(panel_light)}"\n\n')
        f.write(f'TRACK_PNG_BASE64 = "{to_b64(track_img)}"\n')
        f.write(f'KNOB_PNG_BASE64 = "{to_b64(knob_img)}"\n\n')
        f.write(f'WELL_DARK_B64 = "{to_b64(well_dark)}"\n')
        f.write(f'KEY_UP_DARK_B64 = "{to_b64(up_dark)}"\n')
        f.write(f'KEY_DOWN_DARK_B64 = "{to_b64(down_dark)}"\n\n')
        f.write(f'WELL_LIGHT_B64 = "{to_b64(well_light)}"\n')
        f.write(f'KEY_UP_LIGHT_B64 = "{to_b64(up_light)}"\n')
        f.write(f'KEY_DOWN_LIGHT_B64 = "{to_b64(down_light)}"\n\n')
        f.write(f'BACK_ICON_B64 = "{to_b64(back_icon)}"\n')

    init_path = os.path.join(OUTPUT_DIR, "__init__.py")
    with open(init_path, "w", encoding="utf-8") as f:
        f.write("from . import term_panel_assets\n")

    print(f"[OK] Сгенерированы ассеты боковой панели термина: {out_path}")


if __name__ == "__main__":
    save_term_panel_assets()
