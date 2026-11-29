#!/bin/bash
# Выполняется ВНУТРИ chroot во время сборки.
set -euxo pipefail
sed -i 's/^CheckSpace/#CheckSpace/' /etc/pacman.conf
# initramfs без autodetect (иначе подхватит модули сборочной машины) + драйверы virtio для QEMU
sed -i 's/ autodetect//; s/^MODULES=.*/MODULES=(virtio_blk virtio_pci virtio_net virtio_gpu)/' /etc/mkinitcpio.conf
pacman-key --init; pacman-key --populate archlinuxarm
pacman -Syu --noconfirm --needed linux-aarch64 mkinitcpio python-pygame ttf-dejavu seatd mesa libdrm \
       pipewire pipewire-pulse sudo nano
pacman -S --noconfirm --needed box64 wine || echo "!!! box64/wine нет в репозитории ALARM — пропущено, ставить отдельно"
mkinitcpio -p linux-aarch64

echo archhub > /etc/hostname; : > /etc/fstab
echo root:root | chpasswd
id game &>/dev/null || useradd -m -G video,input,audio,seat game
echo game:game | chpasswd; install -d -o game -g game /home/game/Games
cat > /etc/systemd/network/20-wired.network <<N
[Match]
Name=en* eth*
[Network]
DHCP=yes
N
systemctl enable systemd-networkd systemd-resolved seatd archhub
pacman -Scc --noconfirm; rm -rf /var/cache/pacman/pkg/*
gpgconf --homedir /etc/pacman.d/gnupg --kill all || true; pkill gpg-agent || true; pkill dirmngr || true
