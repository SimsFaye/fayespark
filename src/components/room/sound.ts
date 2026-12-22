// Sounds of the living room, all started by a click (browsers block autoplay anyway, and the room
// should be quiet until asked). The music box, fire and rain are synthesised with Web Audio,
// so they need no audio files; real tracks, if any, play through an <audio> element.

import { fire, rain } from './ambience';

type Track = { title: string; src: string };
type MusicBox = { title: string; bpm: number; melody: [number, number][]; bass: number[] };
type Running = { stop: () => void };

const hz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);

export class RoomSound {
    private ctx: AudioContext | null = null;
    private master: GainNode | null = null;
    private volume: number;
    private audio: HTMLAudioElement | null = null;
    private trackIndex = 0;
    private boxTimer = 0;
    private boxGain: GainNode | null = null;
    private fire: Running | null = null;
    private rain: Running | null = null;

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

    // ---- fire and rain (synthesised in ambience.ts) ----

    private layer(on: boolean, current: Running | null, make: typeof fire): Running | null {
        if (!on) {
            current?.stop();
            return null;
        }
        if (current) return current;
        const { ctx, out } = this.context();
        const layer = make(ctx, out);
        const tick = () => layer.schedule(ctx.currentTime + 0.4);
        tick();
        const timer = window.setInterval(tick, 150);
        return {
            stop: () => {
                clearInterval(timer);
                layer.stop();
            }
        };
    }

    setFire(on: boolean) {
        this.fire = this.layer(on, this.fire, fire);
    }

    setRain(on: boolean) {
        this.rain = this.layer(on, this.rain, rain);
    }
}
