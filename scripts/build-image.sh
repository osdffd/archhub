#!/bin/bash
# Собирает rootfs Arch Linux ARM, настраивает его в chroot и пакует в ext4-образ. Запускать от root.
set -euxo pipefail
cd "$(dirname "$0")/.."; SRC=$PWD; W=/tmp/work; R=$W/rootfs; OUT=$SRC/out
mkdir -p "$R" "$OUT"
apt-get update && apt-get install -y e2fsprogs zstd curl libarchive-tools
[ "$(uname -m)" = aarch64 ] || apt-get install -y qemu-user-static binfmt-support

curl -fL http://os.archlinuxarm.org/os/ArchLinuxARM-aarch64-latest.tar.gz -o "$W/rootfs.tgz"
bsdtar -xpf "$W/rootfs.tgz" -C "$R"

install -D launcher/gamehub.py "$R/opt/archhub/gamehub.py"
install -D -m644 guest/archhub.service "$R/etc/systemd/system/archhub.service"
install -m755 scripts/chroot-setup.sh "$R/root/chroot-setup.sh"
[ "$(uname -m)" = aarch64 ] || cp /usr/bin/qemu-aarch64-static "$R/usr/bin/"

cleanup() { for m in proc sys dev; do umount -Rl "$R/$m" 2>/dev/null || true; done; }
trap cleanup EXIT
mount -t proc proc "$R/proc"; mount --rbind /sys "$R/sys"; mount --rbind /dev "$R/dev"
rm -f "$R/etc/resolv.conf"; echo "nameserver 1.1.1.1" > "$R/etc/resolv.conf"
chroot "$R" /root/chroot-setup.sh
cleanup

rm -f "$R/root/chroot-setup.sh" "$R/usr/bin/qemu-aarch64-static"
ln -sf /run/systemd/resolve/stub-resolv.conf "$R/etc/resolv.conf"
ls -la "$R/boot"
cp "$R/boot/Image" "$OUT/kernel"; cp "$R/boot/initramfs-linux.img" "$OUT/initramfs"

truncate -s 6G "$W/disk.img"
mkfs.ext4 -q -L archhub -d "$R" "$W/disk.img"
zstd -19 -T0 -f "$W/disk.img" -o "$OUT/disk.img.zst"
ls -lh "$OUT"
chmod -R a+rX "$OUT"
