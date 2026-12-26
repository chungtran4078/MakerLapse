"""Colors, fonts and the application stylesheet."""
import sys

LIGHT = {
    "ground": "#EDF1F7",
    "ink": "#17213A",
    "muted": "#56627C",
    "control": "#DAE2EE",
    "control_hover": "#CBD6E6",
    "selected": "#FFFFFF",
    "player": "#17213A",
    "focus": "#2F7FC4",
}
DARK = {
    "ground": "#141C30",
    "ink": "#E9EEF8",
    "muted": "#98A5C0",
    "control": "#232F4B",
    "control_hover": "#2F3D5F",
    "selected": "#43537C",
    "player": "#0B1120",
    "focus": "#5AA9E6",
}

# Yellow marks the next thing to do, and nothing else but the playhead.
SUN = "#FFC53D"
SUN_HOVER = "#F2B424"
ON_SUN = "#17213A"

# The player stays dark in both modes, so photos are judged on a neutral surround.
SCREEN = "#0B1120"
STRIP = "#131C31"
PLAYER_INK = "#E9EEF8"
PLAYER_MUTED = "#98A5C0"
PLAYER_DISABLED = "#3A4766"

# The system font comes first; these add the right glyph shapes for each language.
if sys.platform == "darwin":
    _CJK = {"zh": "PingFang SC", "ja": "Hiragino Sans", "ko": "Apple SD Gothic Neo"}
elif sys.platform == "win32":
    _CJK = {"zh": "Microsoft YaHei UI", "ja": "Yu Gothic UI", "ko": "Malgun Gothic"}
else:
    _CJK = {"zh": "Noto Sans CJK SC", "ja": "Noto Sans CJK JP", "ko": "Noto Sans CJK KR"}


def font_families(system_family, language):
    return [system_family] + ([_CJK[language]] if language in _CJK else [])


def stylesheet(dark):
    c = DARK if dark else LIGHT
    return f"""
    #window, QDialog, QMessageBox {{ background: {c['ground']}; }}
    QLabel {{ color: {c['ink']}; font-size: 13px; background: transparent; }}
    QLabel[role="title"] {{ font-size: 17px; font-weight: 600; }}
    QLabel[role="strong"] {{ font-size: 14px; font-weight: 600; }}
    QLabel[role="small"] {{ font-size: 12px; color: {c['muted']}; }}

    QPushButton {{
        border: 2px solid transparent; border-radius: 10px; padding: 0 14px;
        font-size: 14px; font-weight: 600; min-height: 36px;
        color: {c['ink']}; background: {c['control']};
    }}
    QPushButton:hover {{ background: {c['control_hover']}; }}
    QPushButton:focus {{ border-color: {c['focus']}; }}
    QPushButton:disabled {{ color: {c['muted']}; background: {c['control']}; }}
    QPushButton[kind="primary"] {{ color: {ON_SUN}; background: {SUN}; }}
    QPushButton[kind="primary"]:hover {{ background: {SUN_HOVER}; }}
    QPushButton[tall="true"] {{ min-height: 42px; }}

    QPushButton[kind="link"] {{
        font-size: 12px; font-weight: 400; min-height: 22px; padding: 0 6px; border-radius: 6px;
        color: {c['muted']}; background: transparent;
    }}
    QPushButton[kind="link"]:hover {{ color: {c['ink']}; background: {c['control']}; }}
    QPushButton[kind="menu"] {{ font-size: 13px; font-weight: 400; min-height: 28px; border-radius: 8px; padding: 0 12px; }}
    QPushButton[kind="menu"]::menu-indicator {{ image: none; width: 0; }}
    QPushButton[kind="segment"] {{
        font-size: 13px; font-weight: 400; min-height: 26px; padding: 0 4px; border-radius: 7px; background: transparent;
    }}
    QPushButton[kind="segment"]:checked {{ font-weight: 600; }}

    QMenu {{ background: {c['selected']}; color: {c['ink']}; border: 1px solid {c['control']}; padding: 5px; font-size: 13px; }}
    QMenu::item {{ padding: 6px 22px 6px 12px; border-radius: 5px; }}
    QMenu::item:selected {{ background: {c['control']}; }}

    #player {{ background: {c['player']}; border-radius: 16px; }}
    #player QLabel {{ color: {PLAYER_MUTED}; font-size: 12px; }}
    #player QLabel#time {{ color: {PLAYER_INK}; }}
    """
