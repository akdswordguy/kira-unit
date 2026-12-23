"""The KIRA look: near-black panels, a lime accent, monospace labels.

Same values in light and dark mode, so the app looks the same whatever the
browser prefers. System fonts only, so nothing is fetched from the internet,
which also keeps a packaged .exe fully offline.
"""

from __future__ import annotations

import gradio as gr

INK = "#090a0b"        # page background
PANEL = "#111315"      # cards, inputs
PANEL_2 = "#16191c"    # hover / alternate rows
LINE = "#292d31"       # borders
TEXT = "#f3f2ed"
MUTED = "#92969b"
LIME = "#c7ff5e"
LIME_SOFT = "rgba(199,255,94,.10)"
LIME_LINE = "rgba(199,255,94,.45)"
RED = "#ff6b6b"
AMBER = "#ffc35e"

SANS = ["-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "Helvetica Neue",
        "Arial", "sans-serif"]
MONO = ["ui-monospace", "SFMono-Regular", "Menlo", "Monaco", "Consolas", "Liberation Mono",
        "Courier New", "monospace"]

_VARS = {
    "body_background_fill": INK,
    "body_text_color": TEXT,
    "body_text_color_subdued": MUTED,
    "background_fill_primary": INK,
    "background_fill_secondary": PANEL,
    "border_color_primary": LINE,
    "border_color_accent": LIME,
    "border_color_accent_subdued": LIME_LINE,
    "color_accent": LIME,
    "color_accent_soft": LIME_SOFT,
    "link_text_color": LIME,
    "link_text_color_hover": LIME,
    "link_text_color_visited": LIME,
    "block_background_fill": PANEL,
    "block_border_color": LINE,
    "block_border_width": "1px",
    "block_radius": "12px",
    "block_shadow": "none",
    "block_label_background_fill": "transparent",
    "block_label_text_color": LIME,
    "block_label_border_width": "0px",
    "block_label_text_size": "12px",
    "block_label_text_weight": "500",
    "block_title_text_color": MUTED,
    "block_title_background_fill": "transparent",
    "block_info_text_color": MUTED,
    "panel_background_fill": PANEL,
    "panel_border_color": LINE,
    "input_background_fill": INK,
    "input_background_fill_focus": INK,
    "input_background_fill_hover": INK,
    "input_border_color": LINE,
    "input_border_color_focus": LIME_LINE,
    "input_border_color_hover": "#3a3f44",
    "input_placeholder_color": "#5d6267",
    "input_radius": "8px",
    "input_shadow": "none",
    "input_shadow_focus": f"0 0 0 2px {LIME_SOFT}",
    "code_background_fill": INK,
    "button_primary_background_fill": LIME,
    "button_primary_background_fill_hover": "#d6ff85",
    "button_primary_text_color": INK,
    "button_primary_text_color_hover": INK,
    "button_primary_border_color": LIME,
    "button_primary_border_color_hover": "#d6ff85",
    "button_primary_shadow": "none",
    "button_secondary_background_fill": PANEL,
    "button_secondary_background_fill_hover": PANEL_2,
    "button_secondary_text_color": MUTED,
    "button_secondary_text_color_hover": TEXT,
    "button_secondary_border_color": LINE,
    "button_secondary_border_color_hover": "#3a3f44",
    "button_secondary_shadow": "none",
    "button_cancel_background_fill": PANEL,
    "button_cancel_background_fill_hover": "rgba(255,107,107,.12)",
    "button_cancel_text_color": RED,
    "button_cancel_text_color_hover": RED,
    "button_cancel_border_color": "rgba(255,107,107,.45)",
    "button_cancel_border_color_hover": RED,
    "button_border_width": "1px",
    "button_large_radius": "6px",
    "button_medium_radius": "6px",
    "button_small_radius": "4px",
    "checkbox_label_background_fill": PANEL,
    "checkbox_label_background_fill_hover": PANEL_2,
    "checkbox_label_background_fill_selected": LIME_SOFT,
    "checkbox_label_border_color": LINE,
    "checkbox_label_border_color_selected": LIME_LINE,
    "checkbox_label_border_width": "1px",
    "checkbox_label_text_color": MUTED,
    "checkbox_label_text_color_selected": LIME,
    "checkbox_background_color": INK,
    "checkbox_background_color_selected": LIME,
    "checkbox_border_color": LINE,
    "checkbox_border_color_selected": LIME,
    "table_border_color": LINE,
    "table_even_background_fill": PANEL,
    "table_odd_background_fill": INK,
    "table_row_focus": LIME_SOFT,
    "table_text_color": TEXT,
    "accordion_text_color": TEXT,
    "slider_color": LIME,
    "loader_color": LIME,
    "stat_background_fill": LIME,
    "error_background_fill": "rgba(255,107,107,.08)",
    "error_border_color": "rgba(255,107,107,.45)",
    "error_text_color": RED,
}


def kira_theme() -> gr.themes.Base:
    theme = gr.themes.Base(primary_hue="lime", neutral_hue="zinc", font=SANS, font_mono=MONO,
                           radius_size="md")
    import inspect
    allowed = set(inspect.signature(theme.set).parameters)
    both = {}
    for key, value in _VARS.items():
        for k in (key, key + "_dark"):
            if k in allowed:
                both[k] = value
    return theme.set(**both)


CSS = f"""
.gradio-container{{max-width:1240px !important;margin:0 auto !important;background:{INK} !important}}
footer{{opacity:.5}}

/* hero */
#k-hero{{padding:34px 8px 18px;text-align:center;border-bottom:1px solid {LINE};margin-bottom:14px}}
#k-hero .pill{{display:inline-flex;gap:8px;align-items:center;font-family:{MONO[0]},{MONO[4]},monospace;
  font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{LIME};
  border:1px solid {LINE};background:{PANEL};border-radius:6px;padding:6px 12px}}
#k-hero h1{{font-family:{MONO[0]},{MONO[4]},monospace;font-weight:900;font-size:56px;
  letter-spacing:-.02em;margin:18px 0 6px;color:{TEXT};line-height:1}}
#k-hero h1 .dot{{color:{LIME}}}
#k-hero .tag{{font-size:24px;font-weight:300;color:{TEXT};margin:6px 0 8px}}
#k-hero .sub{{font-size:15px;color:{MUTED};max-width:640px;margin:0 auto}}

/* section headers: "// 01  YOUR CODE" */
.k-step{{margin:4px 0 10px}}
.k-step .lbl{{font-family:{MONO[0]},{MONO[4]},monospace;font-size:12px;letter-spacing:.08em;
  text-transform:uppercase;color:{LIME}}}
.k-step .ttl{{font-size:22px;font-weight:700;color:{TEXT};margin-top:2px}}
.k-step .hint{{font-size:13px;color:{MUTED};margin-top:2px}}

/* block labels and buttons in mono caps, like the store */
label > span, .block .label-wrap span, button.lg, button.md, button.sm,
.tab-container button, .tabs button {{
  font-family:{MONO[0]},{MONO[4]},monospace !important;letter-spacing:.04em}}
button.lg, button.md, button.sm, .tabs button{{text-transform:uppercase}}
#k-go{{font-size:15px;font-weight:700;padding:14px 18px}}
.tabs button.selected{{color:{LIME} !important;border-color:{LIME} !important}}

/* stat cards */
.k-cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:6px 0 14px}}
.k-card{{border:1px solid {LINE};border-radius:12px;padding:16px 18px;background:{PANEL}}}
.k-card .k{{font-family:{MONO[0]},{MONO[4]},monospace;font-size:11px;text-transform:uppercase;
  letter-spacing:.08em;color:{MUTED}}}
.k-card .v{{font-size:28px;font-weight:700;margin-top:6px;line-height:1.15;color:{TEXT}}}
.k-card .s{{font-size:12px;color:{MUTED};margin-top:4px}}
.k-ok{{border-color:{LIME_LINE}}} .k-ok .v{{color:{LIME}}}
.k-bad{{border-color:rgba(255,107,107,.45)}} .k-bad .v{{color:{RED}}}
.k-warn .v{{color:{AMBER}}}

/* banners, like the "Available Now" pill */
.k-banner{{display:flex;gap:10px;align-items:flex-start;border-radius:10px;padding:10px 14px;
  margin:6px 0;border:1px solid;font-size:14px}}
.k-banner .tagp{{font-family:{MONO[0]},{MONO[4]},monospace;font-size:11px;text-transform:uppercase;
  letter-spacing:.06em;border-radius:999px;padding:2px 10px;white-space:nowrap;margin-top:1px}}
.k-info{{background:{LIME_SOFT};border-color:{LIME_LINE}}}
.k-info .tagp{{color:{INK};background:{LIME}}}
.k-err{{background:rgba(255,107,107,.08);border-color:rgba(255,107,107,.45)}}
.k-err .tagp{{color:{INK};background:{RED}}}
.k-banner code{{background:{INK};color:{LIME};padding:1px 5px;border-radius:4px}}
"""


# Always dark, whatever the browser or OS prefers (the code editor and tables pick
# their colours from this class).
FORCE_DARK_JS = "() => { document.body.classList.add('dark'); document.documentElement.classList.add('dark'); }"
