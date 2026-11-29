#!/data/data/com.termux/files/usr/bin/bash
# Запуск ArchHub. Экран: VNC-клиент (bVNC/RealVNC) -> 127.0.0.1:5900
cd $HOME/archhub
termux-wake-lock
exec qemu-system-aarch64 \
  -M virt -cpu max -smp 4 -m 2560 -accel tcg,thread=multi \
  -kernel kernel -initrd initramfs -append "root=/dev/vda rw console=ttyAMA0 quiet" \
  -drive file=disk.img,if=none,format=raw,id=hd -device virtio-blk-pci,drive=hd \
  -device virtio-gpu-pci -device qemu-xhci -device usb-kbd -device usb-tablet \
  -device virtio-net-pci,netdev=n -netdev user,id=n \
  -device intel-hda -device hda-duplex -audiodev none,id=a \
  -display vnc=127.0.0.1:0 -serial mon:stdio
