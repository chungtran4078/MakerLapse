# Supported languages: "en", "zh", "vi"
LANGUAGE = "vi"

TRANSLATIONS = {
    "en": {
        # Window / App
        "app_title": "Maker Lapse",
        "about_title": "About Maker Lapse",

        # Main UI
        "header": "🎬 Maker Lapse",
        "description": "Select a folder containing images (PNG, JPG, JPEG)",
        "browse_button": "📁 Select Folder",
        "folder_prefix": "Folder: {path}",
        "fps_label": "FPS:",
        "create_video_button": "Create Video",

        # Progress
        "processing": "Processing...",
        "processing_progress": "Processing: {current}/{total} frames ({percent}%)",
        "completed": "Completed! {total} frames",
        "error": "Error!",

        # Dialogs
        "warning_title": "Warning",
        "warning_no_folder": "Please select an image folder first.",
        "warning_no_images_title": "No Images Found",
        "warning_no_images": "The folder does not contain any PNG or JPG images.",
        "error_title": "Error",
        "error_ffmpeg_not_found": "ffmpeg not found at {path}",
        "error_video_failed": "Video creation failed",
        "success_title": "Success",
        "success_message": "Created video from {total} images at:\n{path}",

        # FFmpeg download
        "downloading_ffmpeg": "Downloading ffmpeg (first time only)...",
        "downloading_progress": "Downloading ffmpeg: {percent}%",
        "download_complete": "ffmpeg ready!",
        "download_failed": "Failed to download ffmpeg: {error}",
        "platform_not_supported": "Your platform is not supported for automatic ffmpeg download.\nPlease install ffmpeg manually.",
    },
    "zh": {
        # Window / App
        "app_title": "Maker Lapse",
        "about_title": "关于 Maker Lapse",

        # Main UI
        "header": "🎬 Maker Lapse",
        "description": "选择包含图片的文件夹 (PNG, JPG, JPEG)",
        "browse_button": "📁 选择文件夹",
        "folder_prefix": "文件夹: {path}",
        "fps_label": "FPS:",
        "create_video_button": "创建视频",

        # Progress
        "processing": "处理中...",
        "processing_progress": "处理中: {current}/{total} 帧 ({percent}%)",
        "completed": "完成! {total} 帧",
        "error": "错误!",

        # Dialogs
        "warning_title": "警告",
        "warning_no_folder": "请先选择图片文件夹。",
        "warning_no_images_title": "未找到图片",
        "warning_no_images": "文件夹中没有 PNG 或 JPG 图片。",
        "error_title": "错误",
        "error_ffmpeg_not_found": "在 {path} 找不到 ffmpeg",
        "error_video_failed": "视频创建失败",
        "success_title": "成功",
        "success_message": "已从 {total} 张图片创建视频：\n{path}",

        # FFmpeg download
        "downloading_ffmpeg": "正在下载 ffmpeg（仅首次）...",
        "downloading_progress": "正在下载 ffmpeg: {percent}%",
        "download_complete": "ffmpeg 已就绪!",
        "download_failed": "ffmpeg 下载失败: {error}",
        "platform_not_supported": "您的平台不支持自动下载 ffmpeg。\n请手动安装 ffmpeg。",
    },
    "vi": {
        # Window / App
        "app_title": "Maker Lapse",
        "about_title": "Giới thiệu Maker Lapse",

        # Main UI
        "header": "🎬 Maker Lapse",
        "description": "Chọn thư mục chứa ảnh (PNG, JPG, JPEG)",
        "browse_button": "📁 Chọn thư mục",
        "folder_prefix": "Thư mục: {path}",
        "fps_label": "FPS:",
        "create_video_button": "Tạo Video",

        # Progress
        "processing": "Đang xử lý...",
        "processing_progress": "Đang xử lý: {current}/{total} frames ({percent}%)",
        "completed": "Hoàn thành! {total} frames",
        "error": "Lỗi!",

        # Dialogs
        "warning_title": "Cảnh báo",
        "warning_no_folder": "Vui lòng chọn thư mục ảnh trước.",
        "warning_no_images_title": "Không tìm thấy ảnh",
        "warning_no_images": "Thư mục không chứa ảnh PNG hoặc JPG nào.",
        "error_title": "Lỗi",
        "error_ffmpeg_not_found": "Không tìm thấy ffmpeg tại {path}",
        "error_video_failed": "Tạo video thất bại",
        "success_title": "Thành công",
        "success_message": "Đã tạo video từ {total} ảnh tại:\n{path}",

        # FFmpeg download
        "downloading_ffmpeg": "Đang tải ffmpeg (chỉ lần đầu)...",
        "downloading_progress": "Đang tải ffmpeg: {percent}%",
        "download_complete": "ffmpeg sẵn sàng!",
        "download_failed": "Tải ffmpeg thất bại: {error}",
        "platform_not_supported": "Nền tảng của bạn không hỗ trợ tải tự động ffmpeg.\nVui lòng cài ffmpeg thủ công.",
    },
}


def t(key, **kwargs):
    """Get translated string by key. Supports format placeholders via kwargs."""
    text = TRANSLATIONS.get(LANGUAGE, TRANSLATIONS["en"]).get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text
