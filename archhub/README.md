# ArchHub — Arch Linux ARM + своя оболочка (клон GameHub)
Образ собирает GitHub Actions; на телефоне только скачивание и запуск в QEMU.

## Один раз (в Termux, где уже выполнен gh auth login)
    cd ~/archhub-src
    git init -b main && git add -A && git commit -m init
    gh repo create archhub --public --source=. --push
    gh workflow run image.yml && sleep 8 && gh run watch      # ~15-30 мин
    bash termux/get-image.sh ВАШ_ЛОГИН/archhub
    bash ~/archhub/run.sh                                     # VNC: 127.0.0.1:5900

Обновить оболочку/систему: изменить файлы -> git commit/push -> снова gh workflow run image.yml -> get-image.sh.
Логины в образе: root/root и game/game (смените!). Игры: /home/game/Games (.exe/.sh), кнопка «+».
Для приставки: kernel + initramfs + disk.img записываются на SD/eMMC, QEMU не нужен.
