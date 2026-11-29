#!/data/data/com.termux/files/usr/bin/bash
# Запуск ArchHub в QEMU. Экран: VNC-клиент -> 127.0.0.1:5900 (в RealVNC: 127.0.0.1:0). SSH: порт 2222.
cd $HOME/archhub
termux-wake-lock
exec qemu-system-aarch64 \
  -M virt -cpu max,pauth-impdef=on -smp 4 -m 2048 -accel tcg,thread=multi \
  -kernel kernel -append "root=/dev/vda rw rootwait console=ttyAMA0 consoleblank=0" \
  -drive file=disk.img,if=none,format=raw,id=hd -device virtio-blk-pci,drive=hd \
  -device virtio-gpu-pci -device qemu-xhci -device usb-kbd -device usb-tablet \
  -device virtio-net-pci,netdev=n -netdev user,id=n,hostfwd=tcp::2222-:22 \
  -display vnc=127.0.0.1:0 -serial mon:stdio
