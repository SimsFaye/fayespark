// The fire and the rain, synthesised with Web Audio. Each layer takes any BaseAudioContext, so the
// same code plays live in the room and renders offline when the levels are checked.
// A layer schedules its own sounds ahead of time: call schedule(until) every so often, and stop() to fade it out.

export type Layer = { schedule: (until: number) => void; stop: () => void };

// Bus levels. Rain averages about 1.5 dB under the fire; the distant thunder peaks around the fire's
// average and never reaches its louder crackles.
const FIRE_LEVEL = 0.5;
const RAIN_LEVEL = 0.035;

const buffers = new WeakMap<BaseAudioContext, { clicks: AudioBuffer[]; rain: AudioBuffer; brown: AudioBuffer }>();

function makeBuffers(ctx: BaseAudioContext) {
    let b = buffers.get(ctx);
    if (b) return b;
    const sr = ctx.sampleRate;

    // Short bursts of noise that die away within a few milliseconds; each crackle or drop picks one.
    const clicks = [2, 3, 4, 6, 9, 14].map((ms) => {
        const n = Math.floor((sr * ms) / 1000);
        const buf = ctx.createBuffer(1, n, sr);
        const d = buf.getChannelData(0);
        for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.exp((-5 * i) / n);
        return buf;
    });

    // Rain is thousands of tiny drops a second, not smooth noise (smooth noise sounds like wind).
    // Five seconds of them, wrapped so the loop has no seam; most drops are faint, a few stand out.
    const len = sr * 5;
    const rain = ctx.createBuffer(1, len, sr);
    const r = rain.getChannelData(0);
    for (let i = 0; i < len; i++) r[i] = (Math.random() * 2 - 1) * 0.08;
    for (let k = 0; k < 5 * 3000; k++) {
        const at = Math.floor(Math.random() * len);
        const amp = 0.05 + Math.random() ** 4 * 0.6;
        const n = Math.floor(sr * (0.0004 + Math.random() * 0.0025));
        for (let i = 0; i < n; i++) r[(at + i) % len] += (Math.random() * 2 - 1) * amp * Math.exp((-6 * i) / n);
    }

    // Brown noise for the thunder: deep and rolling.
    const blen = sr * 8;
    const brown = ctx.createBuffer(1, blen, sr);
    const bd = brown.getChannelData(0);
    let last = 0;
    for (let i = 0; i < blen; i++) {
        last = (last + 0.02 * (Math.random() * 2 - 1)) / 1.02;
        bd[i] = last * 3.5;
    }

    b = { clicks, rain, brown };
    buffers.set(ctx, b);
    return b;
}

function filter(ctx: BaseAudioContext, type: BiquadFilterType, freq: number, q = 0.7) {
    const f = ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = freq;
    f.Q.value = q;
    return f;
}

function burst(ctx: BaseAudioContext, dest: AudioNode, buf: AudioBuffer, t: number, level: number, freq: number, q: number) {
    const src = ctx.createBufferSource();
    src.buffer = buf;
    const band = filter(ctx, 'bandpass', freq, q);
    const g = ctx.createGain();
    g.gain.value = level;
    src.connect(band);
    band.connect(g);
    g.connect(dest);
    src.start(t);
    src.onended = () => g.disconnect();
}

function bus(ctx: BaseAudioContext, out: AudioNode, level: number, fadeIn: number) {
    const g = ctx.createGain();
    g.gain.value = 0;
    g.gain.setTargetAtTime(level, ctx.currentTime, fadeIn);
    g.connect(out);
    return g;
}

// Burning wood: only the crackles and pops, no roar of air underneath. Crackles come in little
// clusters, now and then a log pops with a lower, longer snap, and the fire has busier and calmer spells.
export function fire(ctx: BaseAudioContext, out: AudioNode): Layer {
    const { clicks } = makeBuffers(ctx);
    const g = bus(ctx, out, FIRE_LEVEL, 0.3);
    const click = (t: number, level: number, freq: number, long: boolean) =>
        burst(ctx, g, long ? clicks[3 + Math.floor(Math.random() * 3)] : clicks[Math.floor(Math.random() * 3)], t, level, freq, 1.2);

    let next = ctx.currentTime + 0.1;
    let busy = 0.5; // 0 calm .. 1 busy, drifts slowly
    return {
        schedule(until) {
            while (next < until) {
                busy = Math.min(1, Math.max(0, busy + (Math.random() - 0.5) * 0.25));
                if (Math.random() < 0.06) {
                    // A pop: a low snap, then a few sparks after it.
                    click(next, 0.9, 500 + Math.random() * 500, true);
                    for (let i = 1; i <= 3; i++) click(next + i * (0.015 + Math.random() * 0.03), 0.25, 2500 + Math.random() * 2500, false);
                } else {
                    const n = 1 + Math.floor(Math.random() * (2 + busy * 4));
                    let t = next;
                    for (let i = 0; i < n; i++) {
                        click(t, 0.15 + Math.random() * 0.4, 1200 + Math.random() * 3800, Math.random() < 0.2);
                        t += 0.006 + Math.random() * 0.03;
                    }
                }
                next += 0.05 + Math.random() * (0.6 - busy * 0.45) + (Math.random() < 0.1 ? 0.6 : 0);
            }
        },
        stop() {
            g.gain.setTargetAtTime(0, ctx.currentTime, 0.2);
            setTimeout(() => g.disconnect(), 1200);
        }
    };
}

// Steady rain outside the window: the patter of many small drops (bright, slightly muffled by the
// glass), a soft body underneath, single drops tapping on the pane, and once in a while a low,
// distant roll of thunder.
export function rain(ctx: BaseAudioContext, out: AudioNode): Layer {
    const { clicks, rain: patterBuf, brown } = makeBuffers(ctx);
    const g = bus(ctx, out, RAIN_LEVEL, 0.5);

    const patter = ctx.createBufferSource();
    patter.buffer = patterBuf;
    patter.loop = true;
    const hp = filter(ctx, 'highpass', 450);
    const lp = filter(ctx, 'lowpass', 6500);
    const patterGain = ctx.createGain();
    patterGain.gain.value = 1;
    patter.connect(hp);
    hp.connect(lp);
    lp.connect(patterGain);
    patterGain.connect(g);

    // The body: the same drops, lower, so the rain has some weight.
    const body = ctx.createBufferSource();
    body.buffer = patterBuf;
    body.loop = true;
    body.playbackRate.value = 0.5;
    const bodyBand = filter(ctx, 'bandpass', 380, 0.6);
    const bodyGain = ctx.createGain();
    bodyGain.gain.value = 0.7;
    body.connect(bodyBand);
    bodyBand.connect(bodyGain);
    bodyGain.connect(g);

    patter.start();
    body.start(ctx.currentTime, 2.3); // offset, so the two loops do not line up

    const thunderOut = ctx.createGain();
    thunderOut.gain.value = 1;
    thunderOut.connect(g);
    const thunder = (t: number) => {
        const dur = 7;
        const src = ctx.createBufferSource();
        src.buffer = brown;
        const lp1 = filter(ctx, 'lowpass', 320);
        const lp2 = filter(ctx, 'lowpass', 260);
        // Starts a touch brighter and sinks into a dull rumble.
        lp1.frequency.setValueAtTime(320, t);
        lp1.frequency.exponentialRampToValueAtTime(140, t + dur);
        const env = ctx.createGain();
        const points = dur * 50;
        const curve = new Float32Array(points);
        const peak = 0.45 + Math.random() * 0.25;
        const rolls: [number, number][] = [[0, 1]];
        for (let k = 0, at = 0; k < 2 + Math.floor(Math.random() * 3); k++) {
            at += 0.5 + Math.random() * 1.1;
            rolls.push([at, 0.4 + Math.random() * 0.6]);
        }
        for (let i = 0; i < points; i++) {
            const s = i / 50;
            let v = 0;
            for (const [at, a] of rolls) if (s > at) v += a * (1 - Math.exp(-(s - at) / 0.25)) * Math.exp(-(s - at) / 1.4);
            curve[i] = v * peak * Math.min(1, (points - 1 - i) / 25);
        }
        env.gain.value = 0;
        env.gain.setValueCurveAtTime(curve, t, dur);
        src.connect(lp1);
        lp1.connect(lp2);
        lp2.connect(env);
        env.connect(thunderOut);
        src.start(t, Math.random() * 0.5);
        src.stop(t + dur);
        src.onended = () => env.disconnect();
    };

    let nextDrop = ctx.currentTime + 0.2;
    let nextThunder = ctx.currentTime + 8 + Math.random() * 10;
    return {
        schedule(until) {
            while (nextDrop < until) {
                burst(ctx, g, clicks[1 + Math.floor(Math.random() * 2)], nextDrop, 0.08 + Math.random() * 0.2, 1400 + Math.random() * 1800, 6);
                nextDrop += 0.04 + Math.random() * 0.22;
            }
            while (nextThunder < until) {
                thunder(nextThunder);
                nextThunder += 30 + Math.random() * 45;
            }
        },
        stop() {
            g.gain.cancelScheduledValues(ctx.currentTime);
            g.gain.setTargetAtTime(0, ctx.currentTime, 0.3);
            setTimeout(() => {
                patter.stop();
                body.stop();
                g.disconnect();
            }, 1500);
        }
    };
}
