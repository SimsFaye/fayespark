// Client side of the living room: integer scaling, time of day, weather, fire flicker,
// rain/snow particles in the window, the string lights, the clickable objects, the room sounds,
// the drinks cart (brewing, the cup on the side table, its steam or bubbles), and what Faye is doing.
import type { TimeOfDay, Weather } from '../../data/room/atmosphere';
import type { music } from '../../data/room/music';
import type { schedule, status } from '../../data/room/status';
import { RoomSound } from './sound';

type Point = number[];
type Config = {
    canvas: { width: number; height: number };
    colors: Record<string, string>;
    glass: Point[];
    fireLight: Point;
    windowLight: Point;
    focus: Point;
    hours: { time: TimeOfDay; from: number; to: number }[];
    times: Record<TimeOfDay, { tint: string; tintOpacity: number; fire: number; window: number }>;
    overcast: { tint: string; opacity: Record<TimeOfDay, number> };
    fireGlow: { color: string; inner: number; outer: number };
    windowGlow: { color: string; outer: number };
    lanterns: Point[];
    lanternGlow: { color: string; radius: number; opacity: Record<TimeOfDay, number> };
    photos: Record<string, Picture>;
    souvenirs: Record<string, Picture>;
    weathers: Weather[];
    storageKey: string;
    music: typeof music;
    drinks: Record<string, { name: string; hot: boolean; top: Point; bottom: Point }>;
    drinkKey: string;
    coolMs: number;
    text: {
        weather: Record<Weather, string>;
        windowLabel: string;
        changed: string;
        original: string;
        playing: string;
        stopped: string;
        rainOnly: string;
        brewing: string;
        ready: string;
    };
    faye: {
        actions: string[];
        schedule: typeof schedule;
        status: typeof status;
        timeZone: string;
        labels: Record<string, string>;
        roomLabel: string;
    };
};
type Picture = { src: string; caption?: string; note?: string; date?: string; original?: string };

const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

function timeOfDay(cfg: Config, override: string | null): TimeOfDay {
    if (override && override in cfg.times) return override as TimeOfDay;
    const h = new Date().getHours();
    for (const { time, from, to } of cfg.hours) {
        if ((h >= from && h < to) || (h + 24 >= from && h + 24 < to)) return time;
    }
    return 'day';
}

function storedWeather(cfg: Config, override: string | null): Weather {
    const isWeather = (w: string | null): w is Weather => !!w && (cfg.weathers as string[]).includes(w);
    if (isWeather(override)) return override;
    try {
        const saved = localStorage.getItem(cfg.storageKey);
        if (isWeather(saved)) return saved;
    } catch {
        // Storage can be blocked; the default is fine.
    }
    return 'clear';
}

export function startRoom(root: HTMLElement) {
    const cfg: Config = JSON.parse(document.querySelector('[data-room-config]')!.textContent!);
    const params = new URLSearchParams(location.search);
    const frame = root.querySelector<HTMLElement>('[data-room-frame]')!;
    const stage = root.querySelector<HTMLElement>('[data-room-stage]')!;
    const status = root.querySelector<HTMLElement>('[data-room-status]')!;
    const { width: W, height: H } = cfg.canvas;

    // ---- integer scale; the mouse wheel zooms smoothly and settles on a whole multiple ----
    // While the wheel turns the stage follows a fractional scale (eased every frame, like photo_album's shelf);
    // once it stops, it glides to the nearest whole multiple so the pixels end up crisp and even.
    let base = 1;
    let scale = 1; // what is on screen now
    let target = 1; // where the easing is heading
    let scrolled = false;
    const apply = (next: number, cx = innerWidth / 2, cy = innerHeight / 2) => {
        // Keep the room pixel under (cx, cy) where it is.
        const before = frame.getBoundingClientRect();
        const px = (cx - before.left) / scale;
        const py = (cy - before.top) / scale;
        scale = next;
        frame.style.width = `${W * scale}px`;
        frame.style.height = `${H * scale}px`;
        stage.style.transform = `scale(${scale})`;
        root.dataset.zoomed = String(scale > base + 0.01);
        const after = frame.getBoundingClientRect();
        root.scrollLeft += after.left + px * scale - cx;
        root.scrollTop += after.top + py * scale - cy;
    };
    const fit = () => {
        const forced = Number(params.get('scale'));
        // Fit the height first: on a narrow phone the room may scroll sideways, but never vertically.
        const auto = Math.max(1, Math.floor(Math.min(innerHeight / H, Math.max(innerWidth / W, 1))));
        const steps = Math.round(target - base);
        base = Number.isInteger(forced) && forced > 0 ? forced : auto;
        target = base + Math.max(0, steps);
        apply(target);
        if (!scrolled && W * scale > innerWidth) {
            root.scrollLeft = cfg.focus[0] * scale - innerWidth / 2;
            scrolled = true;
        }
    };
    fit();
    addEventListener('resize', fit);

    const ZOOM_STEPS = 3; // whole multiples above the fitted scale
    const WHEEL_SPEED = 0.0025; // like photo_album: zoom by a factor of exp(-deltaY * speed)
    const EASE = 14; // per second; higher catches up faster
    const SETTLE_MS = 160; // the wheel counts as stopped after this long
    let anchor = [innerWidth / 2, innerHeight / 2];
    let zoomRaf = 0;
    let lastFrame = 0;
    let settleTimer = 0;
    let pending = 0;
    const animate = (t: number) => {
        const dt = Math.min(0.05, (t - (lastFrame || t)) / 1000);
        lastFrame = t;
        const next = scale + (target - scale) * (1 - Math.exp(-dt * EASE));
        if (Math.abs(target - next) < 0.002) {
            apply(target, anchor[0], anchor[1]);
            zoomRaf = 0;
            lastFrame = 0;
            // At a whole multiple again: let the browser repaint the room crisp at this size.
            if (Number.isInteger(target)) stage.style.willChange = '';
            return;
        }
        apply(next, anchor[0], anchor[1]);
        zoomRaf = requestAnimationFrame(animate);
    };
    const zoomTo = (next: number) => {
        target = Math.min(base + ZOOM_STEPS, Math.max(base, next));
        if (reducedMotion.matches) {
            apply(Math.round(target), anchor[0], anchor[1]);
            target = scale;
            return;
        }
        // While gliding, the stage is one GPU layer that only gets scaled. Without this the browser
        // repaints every sprite at each in-between size and big ones blank out for a frame (the flicker).
        stage.style.willChange = 'transform';
        if (!zoomRaf) zoomRaf = requestAnimationFrame(animate);
    };
    root.addEventListener(
        'wheel',
        (e) => {
            if ((e.target as Element).closest('dialog, .room-sound')) return;
            e.preventDefault(); // also stops the browser's own pinch zoom (ctrl + wheel)
            anchor = [e.clientX, e.clientY];
            const dy = e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY;
            clearTimeout(settleTimer);
            if (reducedMotion.matches) {
                // No gliding: one whole step per wheel gesture.
                pending += dy;
                settleTimer = window.setTimeout(() => {
                    if (pending) zoomTo(scale + (pending < 0 ? 1 : -1));
                    pending = 0;
                }, SETTLE_MS);
                return;
            }
            zoomTo(target * Math.exp(-dy * WHEEL_SPEED * (e.ctrlKey ? 2 : 1)));
            settleTimer = window.setTimeout(() => zoomTo(Math.round(target)), SETTLE_MS);
        },
        { passive: false },
    );

    // Zoomed in, drag with the mouse to look around. Touch keeps its native scrolling.
    let drag: { x: number; y: number; left: number; top: number; moved: boolean } | null = null;
    root.addEventListener('pointerdown', (e) => {
        if (e.pointerType !== 'mouse' || e.button !== 0 || (e.target as Element).closest('dialog, .room-sound')) return;
        drag = { x: e.clientX, y: e.clientY, left: root.scrollLeft, top: root.scrollTop, moved: false };
    });
    addEventListener('pointermove', (e) => {
        if (!drag) return;
        const dx = e.clientX - drag.x;
        const dy = e.clientY - drag.y;
        if (!drag.moved && Math.hypot(dx, dy) < 5) return;
        if (!drag.moved) root.dataset.dragging = 'true';
        drag.moved = true;
        root.scrollLeft = drag.left - dx;
        root.scrollTop = drag.top - dy;
    });
    addEventListener('pointerup', () => {
        if (drag?.moved) setTimeout(() => delete root.dataset.dragging);
        drag = null;
    });
    // The click that ends a drag shouldn't open whatever is under the mouse.
    root.addEventListener(
        'click',
        (e) => {
            if (root.dataset.dragging) e.stopPropagation();
        },
        { capture: true },
    );
    root.addEventListener('dragstart', (e) => e.preventDefault());

    // ---- time of day + weather ----
    const time = timeOfDay(cfg, params.get('time'));
    let weather = storedWeather(cfg, params.get('weather'));
    const skies = [...root.querySelectorAll<HTMLImageElement>('img[data-variant]')];
    const tintTime = root.querySelector<HTMLElement>('[data-room-tint="time"]')!;
    const tintWeather = root.querySelector<HTMLElement>('[data-room-tint="weather"]')!;
    const glowWindow = root.querySelector<HTMLElement>('[data-room-glow="window"]')!;
    const glowFire = root.querySelector<HTMLElement>('[data-room-glow="fire"]')!;
    const windowButton = root.querySelector<HTMLElement>('[data-object="window"]');
    const look = cfg.times[time];
    root.dataset.time = time;

    tintTime.style.background = look.tint;
    tintTime.style.opacity = String(look.tintOpacity);
    const [fx, fy] = cfg.fireLight;
    const g = cfg.fireGlow;
    glowFire.style.background = `radial-gradient(circle at ${fx}px ${fy}px, rgba(${g.color}, 0.9) 0, rgba(${g.color}, 0.45) ${g.inner}px, rgba(${g.color}, 0.12) ${g.outer * 0.6}px, transparent ${g.outer}px)`;
    const [wx, wy] = cfg.windowLight;
    const wg = cfg.windowGlow;
    glowWindow.style.background = `radial-gradient(ellipse at ${wx}px ${wy + 40}px, rgba(${wg.color}, 0.8) 0, rgba(${wg.color}, 0.2) ${wg.outer * 0.6}px, transparent ${wg.outer}px)`;

    // ---- string lights: a warm pool on the wall around each lantern ----
    const glowLanterns = root.querySelector<HTMLElement>('[data-room-glow="lanterns"]')!;
    const lg = cfg.lanternGlow;
    glowLanterns.style.background = cfg.lanterns
        .map(([x, y]) => `radial-gradient(circle at ${x}px ${y}px, rgba(${lg.color}, 0.5) 0, rgba(${lg.color}, 0.16) ${lg.radius * 0.45}px, transparent ${lg.radius}px)`)
        .join(',');
    glowLanterns.style.opacity = String(lg.opacity[time]);

    let statusTimer = 0;
    const say = (text: string) => {
        status.textContent = text;
        status.classList.add('is-visible');
        clearTimeout(statusTimer);
        statusTimer = window.setTimeout(() => status.classList.remove('is-visible'), 2200);
    };

    // ---- sounds: nothing plays until a click ----
    const sound = new RoomSound(cfg.music.tracks, cfg.music.musicBox, cfg.music.defaultVolume);
    const volume = root.querySelector<HTMLInputElement>('[data-sound-volume]')!;
    try {
        const saved = localStorage.getItem(cfg.music.volumeKey);
        if (saved !== null && !Number.isNaN(Number(saved))) volume.value = saved;
    } catch {
        // Storage blocked; use the default volume.
    }
    sound.setVolume(Number(volume.value));
    volume.addEventListener('input', () => {
        sound.setVolume(Number(volume.value));
        try {
            localStorage.setItem(cfg.music.volumeKey, volume.value);
        } catch {
            // Not saved.
        }
    });
    const fireButton = root.querySelector<HTMLButtonElement>('[data-sound="fire"]')!;
    const rainButton = root.querySelector<HTMLButtonElement>('[data-sound="rain"]')!;
    const toggle = (button: HTMLButtonElement, set: (on: boolean) => void) => {
        const on = button.getAttribute('aria-pressed') !== 'true';
        button.setAttribute('aria-pressed', String(on));
        set(on);
    };
    fireButton.addEventListener('click', () => toggle(fireButton, (on) => sound.setFire(on)));
    rainButton.addEventListener('click', () => toggle(rainButton, (on) => sound.setRain(on)));

    const player = root.querySelector<HTMLButtonElement>('[data-object="turntable"]');
    player?.addEventListener('click', () => {
        const on = !player.classList.contains('is-playing');
        player.classList.toggle('is-playing', on);
        player.setAttribute('aria-pressed', String(on));
        if (on) {
            sound.playMusic().catch(() => {
                player.classList.remove('is-playing');
                player.setAttribute('aria-pressed', 'false');
            });
            say(cfg.text.playing.replace('{t}', sound.musicTitle));
        } else {
            sound.stopMusic();
            say(cfg.text.stopped);
        }
    });

    const applyWeather = () => {
        const sky = `${time}-${weather === 'clear' ? 'clear' : 'overcast'}`;
        for (const img of skies) img.hidden = img.dataset.variant !== sky;
        const wet = weather !== 'clear';
        tintWeather.style.background = cfg.overcast.tint;
        tintWeather.style.opacity = wet ? String(cfg.overcast.opacity[time]) : '0';
        glowWindow.style.opacity = String(look.window * (wet ? 0.5 : 1));
        root.dataset.weather = weather;
        windowButton?.setAttribute('aria-label', cfg.text.windowLabel.replace('{w}', cfg.text.weather[weather]));
        // Rain sounds only make sense while it rains.
        rainButton.disabled = weather !== 'rain';
        rainButton.title = weather === 'rain' ? '' : cfg.text.rainOnly;
        if (weather !== 'rain' && rainButton.getAttribute('aria-pressed') === 'true') {
            rainButton.setAttribute('aria-pressed', 'false');
            sound.setRain(false);
        }
    };
    applyWeather();

    windowButton?.addEventListener('click', () => {
        weather = cfg.weathers[(cfg.weathers.indexOf(weather) + 1) % cfg.weathers.length];
        try {
            localStorage.setItem(cfg.storageKey, weather);
        } catch {
            // Not saved; it still changes for this visit.
        }
        applyWeather();
        startParticles();
        say(cfg.text.changed.replace('{w}', cfg.text.weather[weather]));
    });

    // ---- fire flicker ----
    let flickerTimer = 0;
    const flicker = () => {
        const base = look.fire;
        const motion = !reducedMotion.matches;
        glowFire.style.opacity = String(motion ? base * (0.86 + Math.random() * 0.14) : base);
        if (motion) flickerTimer = window.setTimeout(flicker, 90 + Math.random() * 120);
    };
    flicker();
    reducedMotion.addEventListener('change', () => {
        clearTimeout(flickerTimer);
        flicker();
        startParticles();
    });

    // ---- rain / snow in the window ----
    const canvas = root.querySelector<HTMLCanvasElement>('[data-room-particles]')!;
    const ctx = canvas.getContext('2d')!;
    const glass = cfg.glass;
    const xs = glass.map((p) => p[0]);
    const ys = glass.map((p) => p[1]);
    const left = Math.min(...xs);
    const right = Math.max(...xs);
    const top = Math.min(...ys);
    const bottom = Math.max(...ys);
    type Drop = { x: number; y: number; v: number; phase: number };
    let drops: Drop[] = [];
    let raf = 0;
    let last = 0;

    const clip = () => {
        ctx.beginPath();
        ctx.moveTo(glass[0][0], glass[0][1]);
        for (const p of glass.slice(1)) ctx.lineTo(p[0], p[1]);
        ctx.closePath();
        ctx.clip();
    };
    const spawn = (anywhere: boolean): Drop => ({
        x: Math.floor(left + Math.random() * (right - left)),
        y: anywhere ? top + Math.random() * (bottom - top) : top - Math.random() * 20,
        v: weather === 'rain' ? 2.5 + Math.random() * 1.5 : 0.25 + Math.random() * 0.3,
        phase: Math.random() * Math.PI * 2
    });
    const draw = (t: number) => {
        ctx.clearRect(left - 2, top - 2, right - left + 4, bottom - top + 4);
        ctx.save();
        clip();
        if (weather === 'rain') {
            ctx.fillStyle = cfg.colors.rain;
            ctx.globalAlpha = 0.7;
            for (const d of drops) ctx.fillRect(d.x, Math.round(d.y), 1, 3);
        } else {
            ctx.fillStyle = cfg.colors.snow;
            for (const d of drops) ctx.fillRect(Math.round(d.x + Math.sin(t / 900 + d.phase) * 1.5), Math.round(d.y), 1, 1);
        }
        ctx.restore();
    };
    const tick = (t: number) => {
        raf = requestAnimationFrame(tick);
        if (t - last < 33) return; // ~30 fps is plenty for pixel particles
        last = t;
        for (const d of drops) {
            d.y += d.v;
            if (d.y > bottom + 2) Object.assign(d, spawn(false));
        }
        draw(t);
    };
    function startParticles() {
        cancelAnimationFrame(raf);
        ctx.clearRect(0, 0, W, H);
        if (weather === 'clear') return;
        const count = weather === 'rain' ? 34 : 26;
        drops = Array.from({ length: count }, () => spawn(true));
        if (reducedMotion.matches) {
            draw(0); // a still frame, no movement
            return;
        }
        raf = requestAnimationFrame(tick);
    }
    startParticles();

    // ---- photo wall ----
    // Postcards from trips go up on the wall once their date has come.
    const d = new Date();
    const today = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
    for (const card of root.querySelectorAll<HTMLElement>('[data-souvenir]')) card.hidden = card.dataset.date! > today;

    const photoDialog = root.querySelector<HTMLDialogElement>('[data-room-dialog="photo"]')!;
    const photoImg = photoDialog.querySelector<HTMLImageElement>('[data-photo-img]')!;
    const original = photoDialog.querySelector<HTMLAnchorElement>('[data-photo-original]')!;
    const showPicture = (p: Picture | undefined) => {
        if (!p) return;
        photoImg.src = p.src;
        photoImg.alt = p.caption ?? '';
        photoDialog.querySelector('[data-photo-caption]')!.textContent = p.caption ?? '';
        photoDialog.querySelector('[data-photo-note]')!.textContent = p.note ?? '';
        photoDialog.querySelector('[data-photo-date]')!.textContent = p.date ?? '';
        original.hidden = !p.original;
        if (p.original) original.href = p.original;
        photoDialog.showModal();
    };
    root.addEventListener('click', (e) => {
        const el = (e.target as Element).closest<HTMLElement>('[data-photo], [data-souvenir]');
        if (!el) return;
        showPicture(el.dataset.photo ? cfg.photos[el.dataset.photo] : cfg.souvenirs[el.dataset.souvenir!]);
    });
    photoDialog.addEventListener('click', (e) => {
        if (e.target === photoDialog) photoDialog.close();
    });

    // ---- notebook -> old blog, bookshelf -> book list, cart -> drinks menu ----
    const dialogs: Record<string, string> = { notebook: 'notebook', bookshelf: 'books', cart: 'drinks', note: 'note' };
    for (const [name, id] of Object.entries(dialogs)) {
        const dialog = root.querySelector<HTMLDialogElement>(`[data-room-dialog="${id}"]`)!;
        root.querySelector(`[data-object="${name}"]`)?.addEventListener('click', () => dialog.showModal());
        dialog.addEventListener('click', (e) => {
            if (e.target === dialog) dialog.close(); // click on the backdrop
        });
    }

    startDrinks(root, cfg, say);
    startFaye(root, cfg, params.get('faye'));
}

// ---- Faye ----
// What she does is worked out from Faye's clock alone (date + slot number as the seed), so every visitor
// sees the same thing at the same moment without a server. ?faye=<action|away> forces one, for testing.

// FNV-1a, mapped to [0, 1).
function hash01(text: string): number {
    let h = 0x811c9dc5;
    for (let i = 0; i < text.length; i++) {
        h ^= text.charCodeAt(i);
        h = Math.imul(h, 0x01000193);
    }
    return (h >>> 0) / 2 ** 32;
}

// The date and minute of the day where Faye is.
function fayeClock(timeZone: string, now = new Date()) {
    const parts = Object.fromEntries(
        new Intl.DateTimeFormat('en-CA', { timeZone, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
            .formatToParts(now)
            .map((p) => [p.type, p.value])
    );
    return { date: `${parts.year}-${parts.month}-${parts.day}`, minute: Number(parts.hour) * 60 + Number(parts.minute) };
}

export function fayeAction(f: Config['faye'], now = new Date()): string {
    const { date, minute } = fayeClock(f.timeZone, now);
    const { mode, until } = f.status;
    if (mode === 'away' && (!until || date < until)) return 'away';
    if (mode !== 'home' && mode !== 'away' && hash01(`${date}#away`) < f.schedule.awayChance) return 'away';
    const slot = Math.floor(minute / f.schedule.slotMinutes);
    const hour = Math.floor(minute / 60);
    const span = f.schedule.hours.find((h) => hour >= h.from && hour < h.to);
    const options = Object.entries(span?.weights ?? {}).filter(([a, w]) => w > 0 && f.actions.includes(a));
    if (!options.length) return f.actions[0];
    const total = options.reduce((sum, [, w]) => sum + w, 0);
    let pick = hash01(`${date}#${slot}`) * total;
    for (const [action, w] of options) {
        pick -= w;
        if (pick < 0) return action;
    }
    return options[options.length - 1][0];
}

function startFaye(root: HTMLElement, cfg: Config, forced: string | null) {
    const f = cfg.faye;
    const layers = [...root.querySelectorAll<HTMLElement>('[data-faye]')];
    // Things that go away with one of her states: the blanket while she sleeps under it, the coat while she is out.
    const hiders = [...root.querySelectorAll<HTMLElement>('[data-hide-when]')];
    const stage = root.querySelector<HTMLElement>('[data-room-stage]')!;
    const valid = (a: string | null): a is string => !!a && (a === 'away' || f.actions.includes(a));
    let current = '';
    const update = () => {
        const action = valid(forced) ? forced : fayeAction(f);
        if (action === current) return;
        current = action;
        for (const el of layers) el.classList.toggle('is-here', el.dataset.faye === action);
        for (const el of hiders) el.classList.toggle('is-gone', el.dataset.hideWhen === action);
        root.dataset.faye = action;
        stage.setAttribute('aria-label', `${f.roomLabel} ${f.labels[action] ?? ''}`.trim());
    };
    update();
    // Check twice a minute; a new slot starts every slotMinutes.
    setInterval(update, 30_000);
}

// ---- drinks cart ----
// Pick a drink, it brews on the cart, then the cup waits on the side table for the rest of the visit
// (sessionStorage). Hot drinks steam for cfg.coolMs, lemonade fizzes.
type Poured = { id: string; at: number };

function startDrinks(root: HTMLElement, cfg: Config, say: (text: string) => void) {
    const dialog = root.querySelector<HTMLDialogElement>('[data-room-dialog="drinks"]')!;
    const cart = root.querySelector<HTMLButtonElement>('[data-object="cart"]');
    const brews = new Map([...root.querySelectorAll<HTMLElement>('[data-brew]')].map((el) => [el.dataset.brew!, el]));
    const cups = new Map([...root.querySelectorAll<HTMLElement>('[data-cup]')].map((el) => [el.dataset.cup!, el]));
    const canvas = root.querySelector<HTMLCanvasElement>('[data-room-steam]')!;
    const ctx = canvas.getContext('2d')!;
    let poured: Poured | null = null;
    let busy = false;

    try {
        const saved = JSON.parse(sessionStorage.getItem(cfg.drinkKey) ?? 'null');
        if (saved && saved.id in cfg.drinks && typeof saved.at === 'number') poured = saved;
    } catch {
        // Nothing saved, or storage blocked.
    }

    // Steam: single pixels that rise from the cup, sway and fade. Bubbles: pixels that rise inside the glass.
    type Bit = { x: number; y: number; age: number; life: number; phase: number };
    let bits: Bit[] = [];
    let raf = 0;
    let last = 0;
    const steaming = () => !!poured && cfg.drinks[poured.id].hot && Date.now() - poured.at < cfg.coolMs;
    const fizzing = () => !!poured && !cfg.drinks[poured.id].hot;
    const tick = (t: number) => {
        raf = requestAnimationFrame(tick);
        if (t - last < 33) return;
        last = t;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        if (!poured || !(steaming() || fizzing())) {
            cancelAnimationFrame(raf); // gone cold
            return;
        }
        const drink = cfg.drinks[poured.id];
        const [tx, ty] = drink.top;
        const [bx, by] = drink.bottom;
        if (drink.hot) {
            if (bits.length < 7 && Math.random() < 0.25) {
                bits.push({ x: tx + (Math.random() - 0.5) * 2, y: ty - 1, age: 0, life: 40 + Math.random() * 25, phase: Math.random() * 6 });
            }
            ctx.fillStyle = cfg.colors.steam;
            for (const b of bits) {
                b.age++;
                ctx.globalAlpha = 0.6 * (1 - b.age / b.life);
                ctx.fillRect(Math.floor(b.x + Math.sin(b.age / 9 + b.phase) * 1.3), Math.floor(b.y - b.age * 0.3), 1, 1);
            }
        } else {
            if (bits.length < 3 && Math.random() < 0.08) {
                bits.push({ x: bx + Math.round((Math.random() - 0.5) * 2), y: by - 1, age: 0, life: (by - ty) / 0.15, phase: 0 });
            }
            ctx.fillStyle = cfg.colors.fizz;
            ctx.globalAlpha = 0.85;
            for (const b of bits) {
                b.age++;
                ctx.fillRect(Math.floor(b.x), Math.floor(b.y - b.age * 0.15), 1, 1);
            }
        }
        ctx.globalAlpha = 1;
        bits = bits.filter((b) => b.age < b.life);
    };
    const startBits = () => {
        cancelAnimationFrame(raf);
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        bits = [];
        if (reducedMotion.matches || !(steaming() || fizzing())) return;
        raf = requestAnimationFrame(tick);
    };
    reducedMotion.addEventListener('change', startBits);

    const showCup = () => {
        for (const [id, el] of cups) el.hidden = id !== poured?.id;
        startBits();
    };
    showCup();

    const finish = (id: string) => {
        const el = brews.get(id)!;
        el.hidden = true;
        el.classList.remove('is-brewing');
        el.style.backgroundPosition = '';
        poured = { id, at: Date.now() };
        try {
            sessionStorage.setItem(cfg.drinkKey, JSON.stringify(poured));
        } catch {
            // Not kept after a reload.
        }
        busy = false;
        cart?.removeAttribute('aria-busy');
        showCup();
        say(cfg.text.ready.replace('{d}', cfg.drinks[id].name.toLowerCase()));
    };

    const brew = (id: string) => {
        if (busy) return;
        busy = true;
        cart?.setAttribute('aria-busy', 'true');
        poured = null; // the old cup is cleared away
        showCup();
        const el = brews.get(id)!;
        say(cfg.text.brewing.replace('{d}', cfg.drinks[id].name.toLowerCase()));
        el.hidden = false;
        if (reducedMotion.matches) {
            el.style.backgroundPosition = 'var(--sheet) 0'; // the full cup for a moment, no animation
            setTimeout(() => finish(id), 800);
            return;
        }
        el.classList.remove('is-brewing');
        void el.offsetWidth; // restart the animation
        el.classList.add('is-brewing');
        el.addEventListener(
            'animationend',
            () => setTimeout(() => finish(id), 700), // it holds the full cup for a moment first
            { once: true }
        );
    };

    for (const button of dialog.querySelectorAll<HTMLButtonElement>('[data-drink]')) {
        button.addEventListener('click', () => {
            dialog.close();
            brew(button.dataset.drink!);
        });
    }
}
