// Sounds of the living room, all started by a click (browsers block autoplay anyway, and the room
// should be quiet until asked). The music box, fire and rain are synthesised with Web Audio,
// so they need no audio files; real tracks, if any, play through an <audio> element.

type Track = { title: string; src: string };
type MusicBox = { title: string; bpm: number; melody: [number, number][]; bass: number[] };

// Fire and rain sit under the music. The rain is a dull wash plus taps on the glass, about 4 dB
// under the fire on average and 10 dB under its louder crackles, so the fire stays in front.
const FIRE_LEVEL = 0.5;
const RAIN_LEVEL = 0.025;

const hz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);

export class RoomSound {
    private ctx: AudioContext | null = null;
    private master: GainNode | null = null;
    private volume: number;
    private audio: HTMLAudioElement | null = null;
    private trackIndex = 0;
    private boxTimer = 0;
    private boxGain: GainNode | null = null;
    private fire: { stop: () => void } | null = null;
    private rain: { stop: () => void } | null = null;
    private clicks: AudioBuffer[] = [];

    constructor(
        private tracks: Track[],
        private box: MusicBox,
        volume: number
    ) {
        this.volume = volume;
    }

    private context() {
        if (!this.ctx) {
            this.ctx = new AudioContext();
            this.master = this.ctx.createGain();
            this.master.gain.value = this.volume;
            this.master.connect(this.ctx.destination);
        }
        if (this.ctx.state === 'suspended') void this.ctx.resume();
        return { ctx: this.ctx, out: this.master! };
    }

    setVolume(v: number) {
        this.volume = v;
        if (this.master && this.ctx) this.master.gain.setTargetAtTime(v, this.ctx.currentTime, 0.05);
        if (this.audio) this.audio.volume = v;
    }

    // ---- record player ----

    get musicTitle() {
        return this.tracks.length ? this.tracks[this.trackIndex].title : this.box.title;
    }

    playMusic() {
        if (this.tracks.length) {
            if (!this.audio) {
                this.audio = new Audio();
                this.audio.addEventListener('ended', () => {
                    this.trackIndex = (this.trackIndex + 1) % this.tracks.length;
                    this.audio!.src = this.tracks[this.trackIndex].src;
                    void this.audio!.play();
                });
            }
            this.audio.volume = this.volume;
            if (!this.audio.src) this.audio.src = this.tracks[this.trackIndex].src;
            return this.audio.play();
        }
        this.playBox();
        return Promise.resolve();
    }

    stopMusic() {
        this.audio?.pause();
        clearTimeout(this.boxTimer);
        if (this.boxGain && this.ctx) {
            const g = this.boxGain;
            g.gain.setTargetAtTime(0, this.ctx.currentTime, 0.08);
            setTimeout(() => g.disconnect(), 600);
            this.boxGain = null;
        }
    }

    private playBox() {
        const { ctx, out } = this.context();
        const bus = ctx.createGain();
        bus.gain.value = 0.5;
        // A little echo so it sounds like it is in a room.
        const delay = ctx.createDelay();
        delay.delayTime.value = 0.23;
        const feedback = ctx.createGain();
        feedback.gain.value = 0.28;
        const wet = ctx.createGain();
        wet.gain.value = 0.35;
        bus.connect(out);
        bus.connect(delay);
        delay.connect(feedback);
        feedback.connect(delay);
        delay.connect(wet);
        wet.connect(out);
        this.boxGain = bus;

        const beat = 60 / this.box.bpm;
        const bar = beat * 3;
        const loop = bar * this.box.bass.length + beat * 2; // a short rest before it starts again

        const schedule = (start: number) => {
            let t = start;
            for (const [note, beats] of this.box.melody) {
                this.tine(bus, hz(note), t, 0.22);
                t += beats * beat;
            }
            this.box.bass.forEach((note, i) => this.tine(bus, hz(note), start + i * bar, 0.12));
            this.boxTimer = window.setTimeout(
                () => {
                    if (this.boxGain === bus) schedule(start + loop);
                },
                (start + loop - ctx.currentTime - 0.5) * 1000
            );
        };
        schedule(ctx.currentTime + 0.1);
    }

    // One music box tine: a sine with a quiet overtone, a quick attack and a long fade.
    private tine(dest: AudioNode, f: number, t: number, level: number) {
        const ctx = this.ctx!;
        const env = ctx.createGain();
        env.gain.setValueAtTime(0, t);
        env.gain.linearRampToValueAtTime(level, t + 0.005);
        env.gain.exponentialRampToValueAtTime(0.0005, t + 1.8);
        env.connect(dest);
        for (const [mult, amp] of [
            [1, 1],
            [3.01, 0.18],
            [5.4, 0.05]
        ]) {
            const osc = ctx.createOscillator();
            osc.frequency.value = f * mult;
            const g = ctx.createGain();
            g.gain.value = amp;
            osc.connect(g);
            g.connect(env);
            osc.start(t);
            osc.stop(t + 1.9);
        }
    }

    // ---- fire and rain ----

    private noise(seconds: number) {
        const ctx = this.ctx!;
        const buf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * seconds), ctx.sampleRate);
        const data = buf.getChannelData(0);
        for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.loop = true;
        return src;
    }

    // Short bursts of noise that die away within a few milliseconds; each crackle picks one.
    private clickBuffers() {
        if (!this.clicks.length) {
            const ctx = this.ctx!;
            for (const ms of [2, 3, 4, 6, 9, 14]) {
                const n = Math.floor((ctx.sampleRate * ms) / 1000);
                const buf = ctx.createBuffer(1, n, ctx.sampleRate);
                const data = buf.getChannelData(0);
                for (let i = 0; i < n; i++) data[i] = (Math.random() * 2 - 1) * Math.exp((-5 * i) / n);
                this.clicks.push(buf);
            }
        }
        return this.clicks;
    }

    private click(dest: AudioNode, t: number, level: number, freq: number, long: boolean) {
        const ctx = this.ctx!;
        const bufs = this.clickBuffers();
        const src = ctx.createBufferSource();
        src.buffer = long ? bufs[3 + Math.floor(Math.random() * 3)] : bufs[Math.floor(Math.random() * 3)];
        const band = ctx.createBiquadFilter();
        band.type = 'bandpass';
        band.frequency.value = freq;
        band.Q.value = 1.2;
        const g = ctx.createGain();
        g.gain.value = level;
        src.connect(band);
        band.connect(g);
        g.connect(dest);
        src.start(t);
        src.onended = () => g.disconnect();
    }

    // Burning wood: only the crackles and pops, no roar of air underneath. Crackles come in little
    // clusters, now and then a log pops with a lower, longer snap, and the fire has busier and calmer spells.
    setFire(on: boolean) {
        if (!on) {
            this.fire?.stop();
            this.fire = null;
            return;
        }
        if (this.fire) return;
        const { ctx, out } = this.context();
        const bus = ctx.createGain();
        bus.gain.value = 0;
        bus.gain.setTargetAtTime(FIRE_LEVEL, ctx.currentTime, 0.3);
        bus.connect(out);

        let next = ctx.currentTime + 0.1;
        let busy = 0.5; // 0 calm .. 1 busy, drifts slowly
        const schedule = () => {
            const until = ctx.currentTime + 0.4;
            while (next < until) {
                busy = Math.min(1, Math.max(0, busy + (Math.random() - 0.5) * 0.25));
                if (Math.random() < 0.06) {
                    // A pop: a low snap, then a few sparks after it.
                    this.click(bus, next, 0.9, 500 + Math.random() * 500, true);
                    for (let i = 1; i <= 3; i++) {
                        this.click(bus, next + i * (0.015 + Math.random() * 0.03), 0.25, 2500 + Math.random() * 2500, false);
                    }
                } else {
                    const n = 1 + Math.floor(Math.random() * (2 + busy * 4));
                    let t = next;
                    for (let i = 0; i < n; i++) {
                        this.click(bus, t, 0.15 + Math.random() * 0.4, 1200 + Math.random() * 3800, Math.random() < 0.2);
                        t += 0.006 + Math.random() * 0.03;
                    }
                }
                next += 0.05 + Math.random() * (0.6 - busy * 0.45) + (Math.random() < 0.1 ? 0.6 : 0);
            }
        };
        schedule();
        const timer = window.setInterval(schedule, 150);

        this.fire = {
            stop: () => {
                clearInterval(timer);
                bus.gain.setTargetAtTime(0, ctx.currentTime, 0.2);
                setTimeout(() => bus.disconnect(), 1200);
            }
        };
    }

    setRain(on: boolean) {
        if (!on) {
            this.rain?.stop();
            this.rain = null;
            return;
        }
        if (this.rain) return;
        const { ctx, out } = this.context();
        const gain = ctx.createGain();
        gain.gain.value = 0;
        gain.gain.setTargetAtTime(RAIN_LEVEL, ctx.currentTime, 0.5);
        gain.connect(out);

        // Rain heard from inside, through the glass: a soft, dull wash below 600 Hz, so it stays
        // out of the range of the crackles, and the rain comes and goes a little.
        const src = this.noise(3);
        const high = ctx.createBiquadFilter();
        high.type = 'highpass';
        high.frequency.value = 120;
        const low = ctx.createBiquadFilter();
        low.type = 'lowpass';
        low.frequency.value = 600;
        low.Q.value = 0.5;
        const wash = ctx.createGain();
        wash.gain.value = 0.5;
        const lfo = ctx.createOscillator();
        lfo.frequency.value = 0.07;
        const depth = ctx.createGain();
        depth.gain.value = 0.12;
        lfo.connect(depth);
        depth.connect(wash.gain);
        src.connect(high);
        high.connect(low);
        low.connect(wash);
        wash.connect(gain);
        src.start();
        lfo.start();

        // Now and then a drop taps on the window: short, quiet, a little tonal.
        let next = ctx.currentTime + 0.2;
        const schedule = () => {
            const until = ctx.currentTime + 0.4;
            while (next < until) {
                this.drop(gain, next, 0.04 + Math.random() * 0.1, 1400 + Math.random() * 1800);
                next += 0.06 + Math.random() * 0.3;
            }
        };
        schedule();
        const timer = window.setInterval(schedule, 150);

        this.rain = {
            stop: () => {
                clearInterval(timer);
                gain.gain.cancelScheduledValues(ctx.currentTime);
                gain.gain.setTargetAtTime(0, ctx.currentTime, 0.3);
                setTimeout(() => {
                    src.stop();
                    lfo.stop();
                    gain.disconnect();
                }, 1500);
            }
        };
    }

    private drop(dest: AudioNode, t: number, level: number, freq: number) {
        const ctx = this.ctx!;
        const src = ctx.createBufferSource();
        src.buffer = this.clickBuffers()[1 + Math.floor(Math.random() * 2)];
        const band = ctx.createBiquadFilter();
        band.type = 'bandpass';
        band.frequency.value = freq;
        band.Q.value = 6;
        const g = ctx.createGain();
        g.gain.value = level;
        src.connect(band);
        band.connect(g);
        g.connect(dest);
        src.start(t);
        src.onended = () => g.disconnect();
    }
}
