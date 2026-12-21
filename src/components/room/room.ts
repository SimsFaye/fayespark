// Client side of the living room: integer scaling, time of day, weather, fire flicker,
// rain/snow particles in the window, the string lights, and the clickable objects.
import type { TimeOfDay, Weather } from '../../data/room/atmosphere';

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
    text: { weather: Record<Weather, string>; windowLabel: string; changed: string; original: string };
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

    // ---- integer scale ----
    let scale = 1;
    let scrolled = false;
    const fit = () => {
        const forced = Number(params.get('scale'));
        // Fit the height first: on a narrow phone the room may scroll sideways, but never vertically.
        const auto = Math.max(1, Math.floor(Math.min(innerHeight / H, Math.max(innerWidth / W, 1))));
        scale = Number.isInteger(forced) && forced > 0 ? forced : auto;
        frame.style.width = `${W * scale}px`;
        frame.style.height = `${H * scale}px`;
        stage.style.transform = `scale(${scale})`;
        if (!scrolled && W * scale > innerWidth) {
            root.scrollLeft = cfg.focus[0] * scale - innerWidth / 2;
            scrolled = true;
        }
    };
    fit();
    addEventListener('resize', fit);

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

    const applyWeather = () => {
        const sky = `${time}-${weather === 'clear' ? 'clear' : 'overcast'}`;
        for (const img of skies) img.hidden = img.dataset.variant !== sky;
        const wet = weather !== 'clear';
        tintWeather.style.background = cfg.overcast.tint;
        tintWeather.style.opacity = wet ? String(cfg.overcast.opacity[time]) : '0';
        glowWindow.style.opacity = String(look.window * (wet ? 0.5 : 1));
        root.dataset.weather = weather;
        windowButton?.setAttribute('aria-label', cfg.text.windowLabel.replace('{w}', cfg.text.weather[weather]));
    };
    applyWeather();

    let statusTimer = 0;
    windowButton?.addEventListener('click', () => {
        weather = cfg.weathers[(cfg.weathers.indexOf(weather) + 1) % cfg.weathers.length];
        try {
            localStorage.setItem(cfg.storageKey, weather);
        } catch {
            // Not saved; it still changes for this visit.
        }
        applyWeather();
        startParticles();
        status.textContent = cfg.text.changed.replace('{w}', cfg.text.weather[weather]);
        status.classList.add('is-visible');
        clearTimeout(statusTimer);
        statusTimer = window.setTimeout(() => status.classList.remove('is-visible'), 2200);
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

    // ---- notebook -> old blog ----
    const dialog = root.querySelector<HTMLDialogElement>('[data-room-dialog="notebook"]')!;
    root.querySelector('[data-object="notebook"]')?.addEventListener('click', () => dialog.showModal());
    dialog.addEventListener('click', (e) => {
        if (e.target === dialog) dialog.close(); // click on the backdrop
    });
}
