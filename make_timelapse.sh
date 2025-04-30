#!/bin/bash

# Đường dẫn đến thư mục ảnh (có thể chỉnh lại nếu muốn)
IMAGE_DIR="./Test"

# Tên ảnh phải có dạng img0001.jpg, img0002.jpg, ...
# Framerate mong muốn
FRAMERATE=1

# Tên file đầu ra
OUTPUT="timelapse_reels.mp4"

echo "Đang tạo video timelapse từ ảnh trong: $IMAGE_DIR"
cd "$IMAGE_DIR" || exit 1

ffmpeg -framerate $FRAMERATE -i photo%d.png -c:v libx264 -pix_fmt yuv420p -r $FRAMERATE "$OUTPUT"

echo "Xong! Video đã tạo: $IMAGE_DIR/$OUTPUT"

# Mở thư mục chứa ảnh/video trong Finder
open .

