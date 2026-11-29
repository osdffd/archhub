#!/data/data/com.termux/files/usr/bin/bash
# Скачивает готовый образ из релиза GitHub и ставит run.sh.   Использование: bash get-image.sh ИМЯ/archhub
set -e
REPO=${1:?укажите репозиторий: bash get-image.sh <user>/archhub}
pkg install -y qemu-system-aarch64-headless qemu-utils e2fsprogs zstd gh
mkdir -p ~/archhub && cd ~/archhub
RUN=$(gh run list -R "$REPO" --workflow image.yml --status success -L 1 --json databaseId -q ".[0].databaseId"); gh run download "$RUN" -R "$REPO" -n archhub-image -D .
zstd -d -f --rm disk.img.zst -o disk.img
truncate -s 12G disk.img; e2fsck -fy disk.img || true; resize2fs disk.img   # место под игры
cp ~/archhub-src/termux/run.sh .
echo "Готово: bash ~/archhub/run.sh, затем VNC на 127.0.0.1:5900"
