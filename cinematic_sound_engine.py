import numpy as np
import soundfile as sf
import imageio_ffmpeg, subprocess
from pathlib import Path

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

def generate_cinematic_sfx(total_dur, sr=44100, is_english=False):
    total_samples = int(total_dur * sr)
    sfx = np.zeros(total_samples, dtype=np.float32)
    
    # Helper: Add sound at start_sec
    def add_sound(arr, start_sec, vol=1.0):
        start_samp = int(start_sec * sr)
        if start_samp >= total_samples: return
        end_samp = min(start_samp + len(arr), total_samples)
        sfx[start_samp:end_samp] += arr[:end_samp - start_samp] * vol

    # 1. Hollywood Sub-Bass Braam (Trailer Horn / Heavy Impact)
    def make_braam(dur=3.0, f_start=68.0, f_end=42.0):
        n = int(dur * sr)
        t = np.linspace(0, dur, n, False)
        # Pitch glide
        freq = np.linspace(f_start, f_end, n)
        phase = 2 * np.pi * np.cumsum(freq) / sr
        
        # Harmonics + saturation
        fundamental = np.sin(phase)
        h2 = np.sin(2 * phase) * 0.5
        h3 = np.sin(3 * phase) * 0.35
        h4 = np.sin(4 * phase) * 0.2
        combined = fundamental + h2 + h3 + h4
        
        # Analog tape overdrive
        distorted = np.tanh(combined * 2.8)
        
        # Exponential decay envelope
        env = np.exp(-t * 1.4)
        # Attack
        attack_len = int(0.04 * sr)
        env[:attack_len] *= np.linspace(0, 1, attack_len)
        
        # Sub-bass sine layer (clean weight at 35Hz)
        sub = np.sin(2 * np.pi * 38 * t) * np.exp(-t * 1.8) * 0.6
        return (distorted * env * 0.8 + sub).astype(np.float32)

    # 2. Cinematic Whoosh Riser (Transition Stinger)
    def make_whoosh(dur=1.4, reverse=False):
        n = int(dur * sr)
        t = np.linspace(0, dur, n, False)
        noise = np.random.normal(0, 1, n)
        
        # Swept frequency modulation
        if not reverse:
            center_f = np.geomspace(150, 4200, n)
        else:
            center_f = np.geomspace(4200, 150, n)
            
        phase = 2 * np.pi * np.cumsum(center_f) / sr
        sweep = np.sin(phase) * 0.4 + noise * 0.6
        
        # Bell curve envelope
        env = np.sin(np.pi * t / dur) ** 2
        return (sweep * env * 0.35).astype(np.float32)

    # 3. Real Clay Crack & Stone Debris
    def make_stone_crack(dur=1.8):
        n = int(dur * sr)
        t = np.linspace(0, dur, n, False)
        
        # Sharp initial snap (transient)
        snap_len = int(0.06 * sr)
        snap = np.random.normal(0, 1, snap_len) * np.exp(-np.linspace(0, 15, snap_len))
        
        # Granular friction rumble
        friction = np.random.normal(0, 0.4, n) * (1.0 + 0.5 * np.sin(2 * np.pi * 28 * t))
        # Lowpass filter via moving average
        kernel_size = 40
        kernel = np.ones(kernel_size) / kernel_size
        rumble = np.convolve(friction, kernel, mode='same')
        
        env = np.exp(-t * 2.5)
        out = rumble * env
        out[:snap_len] += snap * 1.5
        return (out * 0.5).astype(np.float32)

    # 4. Realistic Cinematic Heartbeat (Lub-Dub)
    def make_heartbeat(num_beats=8, bpm=130):
        beat_interval = 60.0 / bpm
        hb_total_dur = num_beats * beat_interval + 1.0
        n = int(hb_total_dur * sr)
        hb_buf = np.zeros(n, dtype=np.float32)
        
        for b in range(num_beats):
            t_offset = b * beat_interval
            s_idx = int(t_offset * sr)
            
            # Lub (52 Hz)
            d1 = int(0.14 * sr)
            t1 = np.linspace(0, 0.14, d1, False)
            lub = np.sin(2 * np.pi * 52 * t1) * np.sin(np.pi * t1 / 0.14) ** 2
            
            # Dub (42 Hz) slightly later
            d2 = int(0.16 * sr)
            t2 = np.linspace(0, 0.16, d2, False)
            dub = np.sin(2 * np.pi * 42 * t2) * np.sin(np.pi * t2 / 0.16) ** 2 * 0.8
            
            if s_idx + d1 < n:
                hb_buf[s_idx:s_idx + d1] += lub * 0.7
            dub_offset = s_idx + int(0.18 * sr)
            if dub_offset + d2 < n:
                hb_buf[dub_offset:dub_offset + d2] += dub * 0.7
                
        return hb_buf

    # 5. Electric Flicker / Spark Glitch
    def make_glitch(dur=0.4):
        n = int(dur * sr)
        t = np.linspace(0, dur, n, False)
        # Random impulses
        sparks = np.random.choice([0, 1], size=n, p=[0.96, 0.04]) * np.random.normal(0, 1, n)
        buzz = np.sin(2 * np.pi * 120 * t) * 0.3
        return ((sparks + buzz) * np.exp(-t * 5.0) * 0.4).astype(np.float32)

    # 6. Tension Taiko Drums Pulse (Dark Cinematic Heart of Mystery)
    def make_taiko_hit(dur=1.2, f0=75):
        n = int(dur * sr)
        t = np.linspace(0, dur, n, False)
        f_glide = np.linspace(f0, 35, n)
        phase = 2 * np.pi * np.cumsum(f_glide) / sr
        body = np.sin(phase) + np.sin(phase * 1.5) * 0.3
        body = np.tanh(body * 2.0)
        env = np.exp(-t * 4.0)
        attack = int(0.015 * sr)
        env[:attack] = np.linspace(0, 1, attack)
        return (body * env * 0.45).astype(np.float32)

    # --- PLACEMENT ACROSS NARRATIVE TIMELINE ---
    braam_clip = make_braam(dur=3.2)
    whoosh_clip = make_whoosh(dur=1.2)
    crack_clip = make_stone_crack(dur=2.2)
    heartbeat_clip = make_heartbeat(num_beats=9, bpm=135)
    glitch_clip = make_glitch(dur=0.5)
    taiko_hit = make_taiko_hit(dur=1.5)

    # Continuous Dark Low Drone Bed
    t_full = np.linspace(0, total_dur, total_samples, False)
    drone = (np.sin(2 * np.pi * 48 * t_full) * 0.08 + 
             np.sin(2 * np.pi * 96 * t_full) * 0.04 + 
             np.sin(2 * np.pi * 144 * t_full) * 0.02)
    crescendo = np.linspace(0.7, 1.5, total_samples)
    sfx += (drone * crescendo).astype(np.float32)

    # Desert wind sweep in opening
    n_wind = int(6.0 * sr)
    wind = np.random.normal(0, 0.06, n_wind) * np.sin(np.pi * np.linspace(0, 1, n_wind)) ** 2
    add_sound(wind, 0.0)

    # Narrative Cue Timings
    if not is_english:
        # Arabic timings (~72.7s)
        # Shot 2: Radar scan ping
        add_sound(whoosh_clip, 5.8, vol=0.6)
        # Shot 3: Excavator lifting giant stone
        add_sound(braam_clip, 11.2, vol=0.7)
        # Shot 5: Colossal Bronze door revealed
        add_sound(braam_clip, 21.8, vol=0.85)
        # Shot 6: Shattering clay seal & door slide
        add_sound(crack_clip, 26.5, vol=0.9)
        add_sound(whoosh_clip, 28.0, vol=0.7)
        # Shot 7: Entering hypostyle hall
        add_sound(braam_clip, 31.4, vol=0.95)
        # Shot 8: Shimmering treasure reveal
        add_sound(whoosh_clip, 37.0, vol=0.6)
        # Shot 10: Alabaster sarcophagus reveal (Deepest Braam)
        add_sound(braam_clip, 47.8, vol=1.0)
        # Shot 12: Lights flicker & heartbeat
        add_sound(glitch_clip, 59.8, vol=0.8)
        add_sound(heartbeat_clip, 60.5, vol=0.9)
        # Shot 13: Fleeing & door slam impact
        add_sound(whoosh_clip, 66.0, vol=0.8)
        add_sound(braam_clip, 70.5, vol=1.1)
    else:
        # English timings (~77.9s)
        # Shot 2: Radar scan
        add_sound(whoosh_clip, 6.0, vol=0.6)
        # Shot 3: Excavator lifting giant slab
        add_sound(braam_clip, 11.6, vol=0.7)
        # Shot 5: Bronze door reveal
        add_sound(braam_clip, 22.5, vol=0.85)
        # Shot 6: Breaking clay seal & door slide
        add_sound(crack_clip, 27.8, vol=0.9)
        add_sound(whoosh_clip, 29.5, vol=0.7)
        # Shot 7: Entering hypostyle hall
        add_sound(braam_clip, 33.8, vol=0.95)
        # Shot 8: Treasure reveal
        add_sound(whoosh_clip, 39.5, vol=0.6)
        # Shot 10: Alabaster sarcophagus reveal
        add_sound(braam_clip, 51.6, vol=1.0)
        # Shot 12: Lights flicker & heartbeat
        add_sound(glitch_clip, 63.8, vol=0.8)
        add_sound(heartbeat_clip, 64.5, vol=0.9)
        # Shot 13: Fleeing & door slam impact
        add_sound(whoosh_clip, 70.0, vol=0.8)
        add_sound(braam_clip, 75.2, vol=1.1)

    # Add Taiko rhythm pulses during building suspense (between 30s and 60s)
    pulse_times = [18.0, 24.0, 30.0, 36.0, 42.0, 48.0, 54.0, 57.0]
    for pt in pulse_times:
        if pt < total_dur:
            add_sound(taiko_hit, pt, vol=0.55)

    return sfx

print("Cinematic Sound Engine module loaded successfully!")
