"""UI strings and language selection.

The language is the one saved by the user, else the system language, else English.
"""
import json
import os
import subprocess
import sys

from .logger import get_logger

logger = get_logger(__name__)

DEFAULT_LANGUAGE = "en"
SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".makerlapse", "settings.json")

# Code -> name shown in the language menu
LANGUAGES = {
    "en": "English",
    "vi": "Tiếng Việt",
    "zh": "简体中文",
    "ja": "日本語",
    "ko": "한국어",
    "ru": "Русский",
}

TRANSLATIONS = {
    "en": {
        # Photos
        "photos_label": "Photos",
        "no_folder": "No folder chosen",
        "formats_hint": "PNG, JPG or JPEG, in filename order",
        "photo_count": "{count} photos",
        "photo_count_one": "1 photo",
        "choose_folder": "Choose folder",
        "change_folder": "Change folder",

        # Preview
        "preview_empty_title": "Turn a folder of photos into a timelapse",
        "preview_empty_hint": "Drop a folder here, or click to choose one",
        "drop_hint": "Drop to open this folder",
        "preview_failed": "These photos could not be read",
        "play_pause": "Play or pause",
        "no_images_title": "No photos in this folder",
        "no_images_hint": "Choose a folder that contains PNG or JPG files",
        "frame_of": "Photo {current} of {total}",

        # Settings
        "fps_label": "Frames per second",
        "quality_label": "Quality",
        "length_label": "Video length",
        "seconds": "{value} s",

        # Create
        "create_video": "Create video",
        "creating": "Creating… {percent}%",
        "output_hint": "Saves timelapse.mp4 in the photo folder",
        "saved": "Saved as timelapse.mp4",
        "show_in_folder": "Show in folder",

        # Problems
        "error_title": "Error",
        "error_video_failed": "The video could not be created. Details are in ~/.makerlapse/app.log",

        # ffmpeg download
        "downloading_ffmpeg": "Installing the video encoder…",
        "downloading_progress": "Downloading the video encoder: {percent}%",
        "download_complete": "Video encoder ready",
        "download_failed": "The video encoder could not be downloaded: {error}",
        "platform_not_supported": "The video encoder cannot be installed automatically on this platform.\nInstall ffmpeg manually.",

        # Menu and footer
        "menu_file": "File",
        "menu_help": "Help",
        "about": "About MakerLapse",
        "version": "Version {version}",
        "close": "Close",
        "buymeacoffee": "Buy me a coffee",
        "github": "GitHub",
    },
    "vi": {
        "photos_label": "Ảnh",
        "no_folder": "Chưa chọn thư mục",
        "formats_hint": "PNG, JPG hoặc JPEG, theo thứ tự tên tệp",
        "photo_count": "{count} ảnh",
        "choose_folder": "Chọn thư mục",
        "change_folder": "Đổi thư mục",

        "preview_empty_title": "Biến thư mục ảnh thành video timelapse",
        "preview_empty_hint": "Kéo thư mục vào đây, hoặc bấm để chọn",
        "drop_hint": "Thả để mở thư mục này",
        "preview_failed": "Không đọc được các ảnh này",
        "play_pause": "Phát hoặc tạm dừng",
        "no_images_title": "Thư mục này không có ảnh",
        "no_images_hint": "Hãy chọn thư mục có tệp PNG hoặc JPG",
        "frame_of": "Ảnh {current}/{total}",

        "fps_label": "Số khung hình mỗi giây",
        "quality_label": "Chất lượng",
        "length_label": "Độ dài video",
        "seconds": "{value} giây",

        "create_video": "Tạo video",
        "creating": "Đang tạo… {percent}%",
        "output_hint": "Lưu timelapse.mp4 vào thư mục ảnh",
        "saved": "Đã lưu timelapse.mp4",
        "show_in_folder": "Mở thư mục",

        "error_title": "Lỗi",
        "error_video_failed": "Không tạo được video. Xem chi tiết trong ~/.makerlapse/app.log",

        "downloading_ffmpeg": "Đang cài bộ mã hóa video…",
        "downloading_progress": "Đang tải bộ mã hóa video: {percent}%",
        "download_complete": "Bộ mã hóa video đã sẵn sàng",
        "download_failed": "Không tải được bộ mã hóa video: {error}",
        "platform_not_supported": "Không thể tự cài bộ mã hóa video trên hệ điều hành này.\nHãy cài ffmpeg thủ công.",

        "menu_file": "Tệp",
        "menu_help": "Trợ giúp",
        "about": "Giới thiệu MakerLapse",
        "version": "Phiên bản {version}",
        "close": "Đóng",
        "buymeacoffee": "Mời tôi ly cà phê",
        "github": "GitHub",
    },
    "zh": {
        "photos_label": "照片",
        "no_folder": "尚未选择文件夹",
        "formats_hint": "PNG、JPG 或 JPEG，按文件名排序",
        "photo_count": "{count} 张照片",
        "choose_folder": "选择文件夹",
        "change_folder": "更换文件夹",

        "preview_empty_title": "把一个文件夹的照片变成延时视频",
        "preview_empty_hint": "将文件夹拖到此处，或点击选择",
        "drop_hint": "松开即可打开此文件夹",
        "preview_failed": "无法读取这些照片",
        "play_pause": "播放或暂停",
        "no_images_title": "此文件夹中没有照片",
        "no_images_hint": "请选择包含 PNG 或 JPG 文件的文件夹",
        "frame_of": "第 {current} / {total} 张",

        "fps_label": "每秒帧数",
        "quality_label": "画质",
        "length_label": "视频时长",
        "seconds": "{value} 秒",

        "create_video": "创建视频",
        "creating": "正在创建… {percent}%",
        "output_hint": "timelapse.mp4 将保存到照片文件夹",
        "saved": "已保存为 timelapse.mp4",
        "show_in_folder": "打开文件夹",

        "error_title": "错误",
        "error_video_failed": "无法创建视频。详情见 ~/.makerlapse/app.log",

        "downloading_ffmpeg": "正在安装视频编码器…",
        "downloading_progress": "正在下载视频编码器：{percent}%",
        "download_complete": "视频编码器已就绪",
        "download_failed": "视频编码器下载失败：{error}",
        "platform_not_supported": "此平台无法自动安装视频编码器。\n请手动安装 ffmpeg。",

        "menu_file": "文件",
        "menu_help": "帮助",
        "about": "关于 MakerLapse",
        "version": "版本 {version}",
        "close": "关闭",
        "buymeacoffee": "请我喝杯咖啡",
        "github": "GitHub",
    },
    "ja": {
        "photos_label": "写真",
        "no_folder": "フォルダ未選択",
        "formats_hint": "PNG、JPG、JPEG（ファイル名順）",
        "photo_count": "写真 {count} 枚",
        "choose_folder": "フォルダを選択",
        "change_folder": "フォルダを変更",

        "preview_empty_title": "フォルダの写真をタイムラプス動画に",
        "preview_empty_hint": "フォルダをここにドロップ、またはクリックして選択",
        "drop_hint": "ドロップしてこのフォルダを開く",
        "preview_failed": "これらの写真を読み込めませんでした",
        "play_pause": "再生または一時停止",
        "no_images_title": "このフォルダには写真がありません",
        "no_images_hint": "PNG または JPG を含むフォルダを選んでください",
        "frame_of": "{total} 枚中 {current} 枚目",

        "fps_label": "フレームレート（fps）",
        "quality_label": "画質",
        "length_label": "動画の長さ",
        "seconds": "{value} 秒",

        "create_video": "動画を作成",
        "creating": "作成中… {percent}%",
        "output_hint": "写真フォルダに timelapse.mp4 を保存",
        "saved": "timelapse.mp4 を保存しました",
        "show_in_folder": "フォルダを開く",

        "error_title": "エラー",
        "error_video_failed": "動画を作成できませんでした。詳細は ~/.makerlapse/app.log をご覧ください",

        "downloading_ffmpeg": "動画エンコーダをインストール中…",
        "downloading_progress": "動画エンコーダをダウンロード中：{percent}%",
        "download_complete": "動画エンコーダの準備ができました",
        "download_failed": "動画エンコーダをダウンロードできませんでした：{error}",
        "platform_not_supported": "この環境では動画エンコーダを自動インストールできません。\nffmpeg を手動でインストールしてください。",

        "menu_file": "ファイル",
        "menu_help": "ヘルプ",
        "about": "MakerLapse について",
        "version": "バージョン {version}",
        "close": "閉じる",
        "buymeacoffee": "コーヒーをおごる",
        "github": "GitHub",
    },
    "ko": {
        "photos_label": "사진",
        "no_folder": "선택한 폴더 없음",
        "formats_hint": "PNG, JPG, JPEG (파일 이름순)",
        "photo_count": "사진 {count}장",
        "choose_folder": "폴더 선택",
        "change_folder": "폴더 변경",

        "preview_empty_title": "폴더 속 사진을 타임랩스 영상으로",
        "preview_empty_hint": "폴더를 여기에 놓거나 클릭하여 선택하세요",
        "drop_hint": "놓으면 이 폴더가 열립니다",
        "preview_failed": "이 사진들을 읽을 수 없습니다",
        "play_pause": "재생 또는 일시정지",
        "no_images_title": "이 폴더에 사진이 없습니다",
        "no_images_hint": "PNG 또는 JPG 파일이 있는 폴더를 선택하세요",
        "frame_of": "사진 {current}/{total}",

        "fps_label": "초당 프레임 수",
        "quality_label": "화질",
        "length_label": "영상 길이",
        "seconds": "{value}초",

        "create_video": "영상 만들기",
        "creating": "만드는 중… {percent}%",
        "output_hint": "사진 폴더에 timelapse.mp4로 저장",
        "saved": "timelapse.mp4로 저장했습니다",
        "show_in_folder": "폴더 열기",

        "error_title": "오류",
        "error_video_failed": "영상을 만들지 못했습니다. 자세한 내용은 ~/.makerlapse/app.log를 확인하세요",

        "downloading_ffmpeg": "영상 인코더 설치 중…",
        "downloading_progress": "영상 인코더 다운로드 중: {percent}%",
        "download_complete": "영상 인코더 준비 완료",
        "download_failed": "영상 인코더를 다운로드하지 못했습니다: {error}",
        "platform_not_supported": "이 플랫폼에서는 영상 인코더를 자동으로 설치할 수 없습니다.\nffmpeg를 직접 설치하세요.",

        "menu_file": "파일",
        "menu_help": "도움말",
        "about": "MakerLapse 정보",
        "version": "버전 {version}",
        "close": "닫기",
        "buymeacoffee": "커피 한 잔 사주기",
        "github": "GitHub",
    },
    "ru": {
        "photos_label": "Фотографии",
        "no_folder": "Папка не выбрана",
        "formats_hint": "PNG, JPG или JPEG, по имени файла",
        "photo_count": "Фото: {count}",
        "choose_folder": "Выбрать папку",
        "change_folder": "Сменить папку",

        "preview_empty_title": "Превратите папку с фото в таймлапс",
        "preview_empty_hint": "Перетащите папку сюда или нажмите, чтобы выбрать",
        "drop_hint": "Отпустите, чтобы открыть эту папку",
        "preview_failed": "Не удалось прочитать эти фотографии",
        "play_pause": "Воспроизвести или приостановить",
        "no_images_title": "В этой папке нет фотографий",
        "no_images_hint": "Выберите папку с файлами PNG или JPG",
        "frame_of": "Фото {current} из {total}",

        "fps_label": "Кадров в секунду",
        "quality_label": "Качество",
        "length_label": "Длина видео",
        "seconds": "{value} с",

        "create_video": "Создать видео",
        "creating": "Создание… {percent}%",
        "output_hint": "timelapse.mp4 сохранится в папке с фото",
        "saved": "Сохранено как timelapse.mp4",
        "show_in_folder": "Открыть папку",

        "error_title": "Ошибка",
        "error_video_failed": "Не удалось создать видео. Подробности в файле ~/.makerlapse/app.log",

        "downloading_ffmpeg": "Установка видеокодировщика…",
        "downloading_progress": "Загрузка видеокодировщика: {percent}%",
        "download_complete": "Видеокодировщик готов",
        "download_failed": "Не удалось загрузить видеокодировщик: {error}",
        "platform_not_supported": "На этой платформе видеокодировщик нельзя установить автоматически.\nУстановите ffmpeg вручную.",

        "menu_file": "Файл",
        "menu_help": "Справка",
        "about": "О программе MakerLapse",
        "version": "Версия {version}",
        "close": "Закрыть",
        "buymeacoffee": "Угостить кофе",
        "github": "GitHub",
    },
}


def _system_locale():
    """Return the system UI language as a tag such as "vi-VN", or ""."""
    try:
        if sys.platform == "darwin":
            # Apps opened from Finder get no LANG variable, so ask the system.
            out = subprocess.run(
                ["defaults", "read", "-g", "AppleLanguages"],
                capture_output=True, text=True, timeout=2,
            ).stdout
            return out.strip("()\n ").split(",")[0].strip('" \n')
        if sys.platform == "win32":
            import ctypes
            import locale
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return locale.windows_locale.get(lang_id, "")
    except Exception as e:
        logger.warning("Could not read the system language: %s", e)
        return ""
    return os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""


def _initial_language():
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            saved = json.load(f).get("language")
        if saved in LANGUAGES:
            return saved
    except FileNotFoundError:
        pass
    except Exception as e:
        logger.warning("Could not read %s: %s", SETTINGS_FILE, e)
    code = _system_locale()[:2].lower()
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


_language = _initial_language()


def get_language():
    return _language


def set_language(code):
    """Switch language and remember it for the next launch."""
    global _language
    _language = code
    try:
        os.makedirs(os.path.dirname(SETTINGS_FILE), exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump({"language": code}, f)
    except OSError as e:
        logger.warning("Could not save %s: %s", SETTINGS_FILE, e)


def t(key, **kwargs):
    """Get translated string by key. Supports format placeholders via kwargs."""
    table = TRANSLATIONS[_language]
    if kwargs.get("count") == 1 and key + "_one" in table:
        key += "_one"
    text = table.get(key, TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key))
    return text.format(**kwargs) if kwargs else text
