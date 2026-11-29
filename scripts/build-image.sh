#!/bin/bash
# Собирает rootfs Arch Linux ARM, настраивает его в chroot и пакует в ext4-образ. Запускать от root.
set -euxo pipefail
cd "$(dirname "$0")/.."; SRC=$PWD; W=/tmp/work; R=$W/rootfs; OUT=$SRC/out
mkdir -p "$R" "$OUT"
apt-get update && apt-get install -y e2fsprogs zstd curl libarchive-tools mtools dosfstools fdisk qemu-efi-aarch64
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

# --- образ диска: GPT + EFI-раздел (systemd-boot) + корень ext4. Грузится как обычный UEFI-диск. ---
PARTUUID=2c6b8a3e-5f1d-4c7a-9b0e-4a1f6d3c8e21
ESP_MB=${ESP_MB:-256}; TOTAL_MB=${TOTAL_MB:-6144}; ROOT_MB=$((TOTAL_MB - ESP_MB - 2))
SDB="$R/usr/lib/systemd/boot/efi/systemd-bootaa64.efi"
if [ ! -f "$SDB" ]; then apt-get install -y systemd-boot-efi; SDB=/usr/lib/systemd/boot/efi/systemd-bootaa64.efi; fi
[ -f "$SDB" ] || { echo "нет systemd-bootaa64.efi"; exit 1; }
truncate -s ${ROOT_MB}M "$W/root.img"; mkfs.ext4 -q -L archhub -d "$R" "$W/root.img"
truncate -s ${ESP_MB}M "$W/esp.img"; mkfs.vfat -F32 -n ESP "$W/esp.img" >/dev/null
mmd -i "$W/esp.img" ::/EFI ::/EFI/BOOT ::/loader ::/loader/entries
mcopy -i "$W/esp.img" "$SDB" ::/EFI/BOOT/BOOTAA64.EFI
mcopy -i "$W/esp.img" "$R/boot/Image" ::/Image
printf 'default archhub.conf\ntimeout 0\n' > "$W/loader.conf"
printf 'title ArchHub\nlinux /Image\noptions root=PARTUUID=%s rw rootwait console=ttyAMA0 consoleblank=0\n' "$PARTUUID" > "$W/archhub.conf"
mcopy -i "$W/esp.img" "$W/loader.conf" ::/loader/loader.conf
mcopy -i "$W/esp.img" "$W/archhub.conf" ::/loader/entries/archhub.conf
truncate -s ${TOTAL_MB}M "$W/disk.img"
sfdisk "$W/disk.img" <<SFDISK
label: gpt
start=1MiB, size=${ESP_MB}MiB, type=U
start=$((ESP_MB + 1))MiB, size=${ROOT_MB}MiB, type=L, uuid=$PARTUUID
SFDISK
dd if="$W/esp.img" of="$W/disk.img" bs=1M seek=1 conv=notrunc,sparse status=none
dd if="$W/root.img" of="$W/disk.img" bs=1M seek=$((ESP_MB + 1)) conv=notrunc,sparse status=none
cp "$W/disk.img" "$OUT/disk.img"
cp /usr/share/qemu-efi-aarch64/QEMU_EFI.fd "$OUT/QEMU_EFI.fd"
ls -lh "$OUT"
chmod -R a+rX "$OUT"
