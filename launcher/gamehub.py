#!/usr/bin/env python3
"""ArchHub — игровая оболочка (клон GameHub) на pygame/SDL2. Работает без X/Wayland (kmsdrm)."""
import json, os, subprocess, time, glob, pygame

CFG = os.path.expanduser("~/.config/archhub"); DB = f"{CFG}/state.json"
BG, PANEL, ACC, TXT, DIM = (12, 12, 14), (32, 32, 36), (30, 120, 220), (235, 235, 240), (140, 140, 150)
TABS = ["Библиотека", "Чат", "Главная", "Статистика", "Профиль"]
STORES = ["Все", "Steam", "Epic", "+"]
MENU = ["Настройки PC-игры", "Добавить на рабочий стол", "Удалить игру", "Изменить информацию", "Клавиши и раскладка"]


class App:
    def __init__(s):
        pygame.init(); pygame.display.set_caption("ArchHub")
        s.scr = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        s.W, s.H = s.scr.get_size(); s.k = s.H / 720
        s.fonts, s.hits, s.imgs = {}, [], {}
        os.makedirs(CFG, exist_ok=True)
        s.st = {"games": [], "profile": {"name": "Player", "uid": 25759622, "steam": ""}, "playtime": {}}
        if os.path.exists(DB): s.st.update(json.load(open(DB)))
        s.tab, s.store, s.sel, s.modal, s.proc, s.t0, s.cur = 0, 0, 0, None, None, 0, None
        s.down = None; s.clock = pygame.time.Clock()

    # ---------- утилиты ----------
    def save(s): json.dump(s.st, open(DB, "w"), ensure_ascii=False, indent=1)

    def font(s, n):
        n = int(n * s.k)
        if n not in s.fonts: s.fonts[n] = pygame.font.SysFont("dejavusans,notosans", n)
        return s.fonts[n]

    def text(s, t, n, pos, c=TXT, anchor="topleft"):
        im = s.font(n).render(str(t), True, c); r = im.get_rect(**{anchor: pos}); s.scr.blit(im, r); return r

    def box(s, r, c=PANEL, rad=14, click=None, hold=None):
        r = pygame.Rect(r); pygame.draw.rect(s.scr, c, r, border_radius=int(rad * s.k))
        if click or hold: s.hits.append((r, click, hold))
        return r

    def games(s):
        n = STORES[s.store]
        return [g for g in s.st["games"] if s.store == 0 or g.get("store") == n]

    def battery(s):
        for p in glob.glob("/sys/class/power_supply/*/capacity"):
            return open(p).read().strip() + "%"
        return "AC"

    # ---------- действия ----------
    def scan(s):
        """Ищет игры в ~/Games: *.exe (через Box64+Wine) и *.sh."""
        have = {g["cmd"] for g in s.st["games"]}
        home = os.path.expanduser("~/Games")
        for p in glob.glob(f"{home}/*/*.exe") + glob.glob(f"{home}/*.exe"):
            cmd = f"box64 wine '{p}'"
            if cmd not in have:
                name = os.path.basename(os.path.dirname(p)) if os.path.dirname(p) != home else os.path.basename(p)[:-4]
                s.st["games"].append({"name": name, "cmd": cmd, "store": "Все", "desc": "", "cover": ""})
        for p in glob.glob(f"{home}/*.sh"):
            cmd = f"'{p}'"
            if cmd not in have:
                s.st["games"].append({"name": os.path.basename(p)[:-3], "cmd": cmd, "store": "Все", "desc": "", "cover": ""})
        s.save()

    def launch(s, g):
        if s.proc: return
        s.proc = subprocess.Popen(g["cmd"], shell=True); s.t0 = time.time(); s.cur = g; s.modal = None

    def poll(s):
        if s.proc and s.proc.poll() is not None:
            pt = s.st["playtime"]; pt[s.cur["name"]] = pt.get(s.cur["name"], 0) + time.time() - s.t0
            s.proc = None; s.save()

    def delete(s, g): s.st["games"].remove(g); s.sel = 0; s.modal = None; s.save()

    def desktop(s, g):
        d = os.path.expanduser("~/Desktop"); os.makedirs(d, exist_ok=True)
        f = f"{d}/{g['name']}.sh"
        open(f, "w").write(f"#!/bin/sh\n{g['cmd']}\n"); os.chmod(f, 0o755); s.modal = None

    def menu_action(s, i, g):
        if i == 0: s.modal = ("note", "Настройки PC-игры", "Box64 / Wine / DXVK: поле cmd в " + DB)
        elif i == 1: s.desktop(g)
        elif i == 2: s.delete(g)
        elif i == 3: s.modal = ("edit", g, g["name"])
        else: s.modal = ("note", "Клавиши и раскладка", "Геймпад: D-pad выбор, A запуск, X меню, B назад")

    def select(s, i, g):
        if s.sel == i: s.modal = ("detail", g)
        else: s.sel = i

    def pick_store(s, i):
        if i == 3: s.scan()
        else: s.store, s.sel = i, 0

    # ---------- отрисовка ----------
    def draw(s):
        s.hits = []; s.scr.fill(BG); s.poll()
        k = s.k; x = 24 * k
        for i, t in enumerate(TABS):
            r = s.text(t, 15, (x, 12 * k), TXT if i == s.tab else DIM)
            s.hits.append((r.inflate(20 * k, 20 * k), lambda i=i: setattr(s, "tab", i), None)); x = r.right + 26 * k
        s.text(f"{time.strftime('%H:%M')}   {s.battery()}", 14, (s.W - 24 * k, 12 * k), TXT, "topright")
        [s.draw_library, s.draw_stub, s.draw_home, s.draw_stats, s.draw_profile][s.tab]()
        if s.proc: s.text("● Игра запущена", 13, (s.W // 2, 14 * k), (90, 220, 120), "midtop")
        if s.modal: s.draw_modal()
        pygame.display.flip()

    def draw_library(s):
        W, H, k = s.W, s.H, s.k; gl = s.games()
        s.sel = min(s.sel, len(gl))
        x = 24 * k
        for i in range(max(0, s.sel - 1), len(gl) + 1):
            on = i == s.sel; h = (0.50 if on else 0.40) * H; w = h * 0.68
            if x + w > W - 40 * k: break
            r = pygame.Rect(x, 64 * k + (0.50 * H - h), w, h)
            if i == len(gl):
                s.box(r, PANEL, 16, s.scan); s.text("+", 48, r.center, DIM, "center")
            else:
                g = gl[i]; s.cover(g, r)
                s.hits.append((r, lambda i=i, g=g: s.select(i, g),
                               lambda g=g, r=r: setattr(s, "modal", ("menu", g, r.midright))))
                if on: s.text(g["name"], 13, (r.x, r.bottom + 6 * k), TXT)
            x = r.right + 14 * k
        if not gl: s.text("Нет игр — нажмите «+» (папка ~/Games)", 16, (24 * k, 0.4 * H), DIM)
        y = 0.62 * H; g = gl[s.sel] if s.sel < len(gl) else None
        s.box((24 * k, y + 20 * k, 120 * k, 36 * k), PANEL, 18, lambda: g and setattr(s, "modal", ("detail", g)))
        s.text("Подробнее", 14, (84 * k, y + 38 * k), TXT, "center")
        s.box((154 * k, y + 20 * k, 40 * k, 36 * k), PANEL, 18, lambda: g and setattr(s, "modal", ("menu", g, (200 * k, y))))
        s.text("≡", 18, (174 * k, y + 38 * k), TXT, "center")
        tw = (W - 48 * k - 30 * k) / 4
        for i, n in enumerate(STORES):
            r = s.box((24 * k + i * (tw + 10 * k), 0.83 * H, tw, 0.14 * H), ACC if i == s.store else PANEL, 14,
                      lambda i=i: s.pick_store(i))
            s.text(n, 16, r.center, TXT, "center")

    def cover(s, g, r):
        p = g.get("cover")
        if p and os.path.exists(p):
            key = (p, r.w, r.h)
            if key not in s.imgs: s.imgs[key] = pygame.transform.smoothscale(pygame.image.load(p).convert(), (r.w, r.h))
            s.scr.blit(s.imgs[key], r)
        else:
            c = [(abs(hash(g["name"]) >> n) % 120 + 40) for n in (0, 8, 16)]
            pygame.draw.rect(s.scr, c, r, border_radius=int(14 * s.k)); s.text(g["name"][:1].upper(), 40, r.center, TXT, "center")

    def draw_stub(s): s.text("Скоро", 28, (s.W // 2, s.H // 2), DIM, "center")

    def draw_home(s):
        k = s.k; s.text("Недавние игры", 20, (30 * k, 70 * k))
        top = sorted(s.st["games"], key=lambda g: -s.st["playtime"].get(g["name"], 0))[:6]
        for i, g in enumerate(top):
            y = (110 + i * 54) * k
            s.box((30 * k, y, s.W - 60 * k, 46 * k), PANEL, 10, lambda g=g: s.launch(g))
            s.text(g["name"], 16, (46 * k, y + 12 * k)); s.text("▶", 16, (s.W - 60 * k, y + 12 * k), ACC)

    def draw_stats(s):
        k = s.k; s.text("Время в играх", 20, (30 * k, 70 * k)); pt = s.st["playtime"]; m = max(pt.values(), default=1)
        for i, (n, v) in enumerate(sorted(pt.items(), key=lambda a: -a[1])[:8]):
            y = (115 + i * 44) * k; s.text(n, 14, (30 * k, y))
            s.box((260 * k, y, max(4, (s.W - 400 * k) * v / m), 26 * k), ACC, 8); s.text(f"{v / 3600:.1f} ч", 14, (s.W - 100 * k, y))

    def draw_profile(s):
        k, p = s.k, s.st["profile"]; pw = s.W * 0.4
        s.box((24 * k, 60 * k, pw, s.H - 90 * k), PANEL, 14)
        pygame.draw.circle(s.scr, (120, 220, 140), (int(70 * k), int(110 * k)), int(28 * k))
        for i, n in enumerate(["Подписки", "Подписчики", "Лайки"]):
            s.text("0", 18, (150 * k + i * 110 * k, 90 * k)); s.text(n, 12, (150 * k + i * 110 * k, 118 * k), DIM)
        s.text(p["name"], 16, (44 * k, 160 * k)); s.text(f"UID {p['uid']}", 12, (44 * k, 186 * k), DIM)
        s.box((40 * k, 220 * k, pw - 32 * k, 50 * k), BG, 10); s.text("Центр авторов", 14, (56 * k, 235 * k))
        s.box((40 * k, 280 * k, pw - 32 * k, 50 * k), BG, 10); s.text("Центр заданий", 14, (56 * k, 295 * k))
        s.box((40 * k, 345 * k, pw - 32 * k, 110 * k), BG, 10)
        s.text(f"Профиль Steam: {p['steam'] or '—'}", 14, (56 * k, 358 * k))
        s.text(f"Игр: {len(s.st['games'])}   Время: {sum(s.st['playtime'].values()) / 3600:.1f} ч", 13, (56 * k, 400 * k), DIM)
        x = s.W * 0.5
        for t in ["Посты", "Понравившиеся", "Избранное"]: x = s.text(t, 15, (x, 70 * k), DIM).right + 30 * k
        s.text("Публикаций пока нет.", 15, (s.W * 0.72, s.H * 0.4), DIM, "center")
        s.box((s.W * 0.72 - 50 * k, s.H * 0.47, 100 * k, 36 * k), PANEL, 18); s.text("Создать", 14, (s.W * 0.72, s.H * 0.47 + 18 * k), TXT, "center")

    def draw_modal(s):
        k, m = s.k, s.modal
        veil = pygame.Surface((s.W, s.H), pygame.SRCALPHA); veil.fill((0, 0, 0, 150)); s.scr.blit(veil, (0, 0))
        s.hits.append((pygame.Rect(0, 0, s.W, s.H), lambda: setattr(s, "modal", None), None))
        if m[0] == "menu":
            g, (mx, my) = m[1], m[2]
            r = pygame.Rect(min(mx, s.W - 260 * k), min(my, s.H - 250 * k), 250 * k, 236 * k)
            s.box(r, (45, 45, 50), 14, lambda: None)
            for i, n in enumerate(MENU):
                row = pygame.Rect(r.x, r.y + 6 * k + i * 45 * k, r.w, 44 * k)
                s.hits.append((row, lambda i=i: s.menu_action(i, g), None))
                s.text(n, 13, (r.x + 14 * k, row.centery), TXT, "midleft")
        elif m[0] == "detail":
            g = m[1]; r = s.box((s.W * 0.2, s.H * 0.15, s.W * 0.6, s.H * 0.6), (40, 40, 46), 18, lambda: None)
            s.text(g["name"], 22, (r.x + 30 * k, r.y + 24 * k)); s.text("Описание игры", 14, (r.x + 30 * k, r.y + 90 * k))
            s.text(g.get("desc") or "Нет описания", 12, (r.x + 30 * k, r.y + 116 * k), DIM)
            b = s.box((r.x + 30 * k, r.bottom - 70 * k, r.w - 60 * k, 48 * k), ACC, 12, lambda: s.launch(g))
            s.text("Запустить игру", 18, b.center, TXT, "center")
        elif m[0] == "edit":
            r = s.box((s.W * 0.25, s.H * 0.3, s.W * 0.5, 160 * k), (40, 40, 46), 18, lambda: None)
            s.text("Название (Enter — сохранить):", 13, (r.x + 24 * k, r.y + 24 * k), DIM)
            s.text(m[2] + "|", 20, (r.x + 24 * k, r.y + 70 * k))
        else:
            r = s.box((s.W * 0.2, s.H * 0.3, s.W * 0.6, 170 * k), (40, 40, 46), 18, lambda: None)
            s.text(m[1], 20, (r.x + 24 * k, r.y + 22 * k)); s.text(m[2], 12, (r.x + 24 * k, r.y + 80 * k), DIM)

    # ---------- ввод ----------
    def key(s, key, uni=""):
        m = s.modal
        if m and m[0] == "edit":
            if key == pygame.K_RETURN: m[1]["name"] = m[2] or m[1]["name"]; s.save(); s.modal = None
            elif key == pygame.K_BACKSPACE: s.modal = (m[0], m[1], m[2][:-1])
            elif key == pygame.K_ESCAPE: s.modal = None
            elif uni and uni.isprintable(): s.modal = (m[0], m[1], m[2] + uni)
        elif key == pygame.K_ESCAPE: s.modal = None
        elif key == pygame.K_RIGHT: s.sel = min(s.sel + 1, len(s.games()))
        elif key == pygame.K_LEFT: s.sel = max(s.sel - 1, 0)
        elif key == pygame.K_RETURN and s.sel < len(s.games()): s.launch(s.games()[s.sel])

    def fire(s, pos, kind):
        for r, c, h in reversed(s.hits):
            if r.collidepoint(pos):
                f = c if kind == 1 else (h or c)
                if f: f()
                return

    def handle(s, e):
        if e.type == pygame.QUIT: return False
        if e.type == pygame.MOUSEBUTTONDOWN:
            s.down = (e.pos, time.time(), e.button)
            if e.button == 3: s.fire(e.pos, 2); s.down = None
        elif e.type == pygame.MOUSEBUTTONUP and s.down:
            p, _, b = s.down; s.down = None; dx = e.pos[0] - p[0]
            if abs(dx) + abs(e.pos[1] - p[1]) < 20 * s.k and b == 1: s.fire(e.pos, 1)
            elif s.tab == 0 and not s.modal and dx < -60 * s.k: s.key(pygame.K_RIGHT)  # свайп влево
            elif s.tab == 0 and not s.modal and dx > 60 * s.k: s.key(pygame.K_LEFT)
        elif e.type == pygame.KEYDOWN: s.key(e.key, e.unicode)
        elif e.type == pygame.JOYHATMOTION and e.value[0]:
            s.key(pygame.K_RIGHT if e.value[0] > 0 else pygame.K_LEFT)
        elif e.type == pygame.JOYBUTTONDOWN:
            gl = s.games()
            if e.button == 0 and s.sel < len(gl): s.launch(gl[s.sel])
            elif e.button == 2 and s.sel < len(gl): s.modal = ("menu", gl[s.sel], (s.W // 2, s.H // 3))
            elif e.button == 1: s.modal = None
        return True

    def run(s):
        for i in range(pygame.joystick.get_count()): pygame.joystick.Joystick(i).init()
        go = True
        while go:
            for e in pygame.event.get(): go = s.handle(e) and go
            if s.down and time.time() - s.down[1] > 0.55:  # долгое нажатие = контекстное меню
                s.fire(s.down[0], 2); s.down = None
            s.draw(); s.clock.tick(30)
        pygame.quit()


if __name__ == "__main__":
    App().run()
