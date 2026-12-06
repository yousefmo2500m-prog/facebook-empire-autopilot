import numpy as np
import soundfile as sf
import imageio_ffmpeg, subprocess
from pathlib import Path

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
sfx_dir = Path('/home/user/production_vault/pro_sfx')

def load_sfx(name, target_sr=44100):
    p = sfx_dir / f"{name}.mp3"
    if not p.exists():
        return np.zeros(0, dtype=np.float32)
    data, sr = sf.read(str(p))
    if data.ndim > 1:
        data = data.mean(axis=1)
    # Simple resample if needed
    if sr != target_sr:
        from scipy import signal
        num_samples = int(len(data) * target_sr / sr)
        data = signal.resample(data, num_samples)
    return data.astype(np.float32)

# Preload real organic sound effects
sfx_dict = {
    'thunder': load_sfx('thunder_rumble'),
    'radar': load_sfx('radar_sonar'),
    'diesel': load_sfx('heavy_diesel'),
    'steps': load_sfx('echo_steps'),
    'bronze': load_sfx('bronze_reveal'),
    'stone_slide': load_sfx('stone_slide'),
    'reverb_boom': load_sfx('ancient_reverb'),
    'treasure': load_sfx('chimes_treasure'),
    'electric_zap': load_sfx('electric_zap'),
    'heartbeat': load_sfx('panic_heartbeat'),
    'rock_collapse': load_sfx('rock_collapse'),
    'portal_slam': load_sfx('portal_slam'),
}

def mix_track(speech_path, output_path, is_english=False):
    speech, sr = sf.read(str(speech_path))
    if speech.ndim > 1:
        speech = speech.mean(axis=1)
    
    total_len = len(speech)
    total_dur = total_len / sr
    foley = np.zeros(total_len, dtype=np.float32)
    
    def place(clip_name, start_sec, vol=0.8, max_dur=None):
        if clip_name not in sfx_dict: return
        clip = sfx_dict[clip_name]
        if len(clip) == 0: return
        
        start_samp = int(start_sec * sr)
        if start_samp >= total_len: return
        
        clip_len = len(clip)
        if max_dur:
            clip_len = min(clip_len, int(max_dur * sr))
            
        end_samp = min(start_samp + clip_len, total_len)
        actual_len = end_samp - start_samp
        
        # Subtle fade in/out
        c = clip[:actual_len].copy()
        fade = min(int(0.05 * sr), actual_len // 4)
        if fade > 0:
            c[:fade] *= np.linspace(0, 1, fade)
            c[-fade:] *= np.linspace(1, 0, fade)
            
        foley[start_samp:end_samp] += c * vol

    if not is_english:
        # ARABIC CUES (~72.7s)
        # 1. Desert wind & low thunder
        place('thunder', 0.2, vol=0.65)
        # 2. Subterranean radar sonar
        place('radar', 6.5, vol=0.75)
        # 3. Excavator hydraulic lifting
        place('diesel', 11.5, vol=0.70)
        # 4. Echoing footsteps down spiral stairs
        place('steps', 17.5, vol=0.80)
        # 5. Colossal bronze door discovery
        place('bronze', 22.2, vol=0.85)
        # 6. Stone door sliding open
        place('stone_slide', 26.8, vol=0.85)
        # 7. Monumental hypostyle hall reveal
        place('reverb_boom', 31.8, vol=0.80)
        # 8. Chests of gold and diamonds shimmering
        place('treasure', 37.5, vol=0.75)
        # 10. Alabaster sarcophagus shock
        place('reverb_boom', 48.2, vol=0.90)
        # 12. Lights flicker zap + fast panic heartbeat
        place('electric_zap', 60.2, vol=0.90)
        place('heartbeat', 61.2, vol=0.85)
        # 13. REAL ROCK COLLAPSE & MONOLITHIC DOOR SLAM!
        place('rock_collapse', 67.5, vol=0.95)
        place('portal_slam', 70.2, vol=1.0)
    else:
        # ENGLISH CUES (~78.0s)
        # 1. Desert wind & low thunder
        place('thunder', 0.2, vol=0.65)
        # 2. Subterranean radar sonar
        place('radar', 6.4, vol=0.75)
        # 3. Excavator lifting slab
        place('diesel', 12.0, vol=0.70)
        # 4. Steps down spiral staircase
        place('steps', 17.8, vol=0.80)
        # 5. Bronze door reveal
        place('bronze', 22.8, vol=0.85)
        # 6. Stone door slide open
        place('stone_slide', 28.2, vol=0.85)
        # 7. Hypostyle hall
        place('reverb_boom', 34.2, vol=0.80)
        # 8. Chests of diamonds & gold
        place('treasure', 40.0, vol=0.75)
        # 10. Sarcophagus reveal
        place('reverb_boom', 52.0, vol=0.90)
        # 12. Lights flicker zap + panic heartbeat
        place('electric_zap', 64.0, vol=0.90)
        place('heartbeat', 65.0, vol=0.85)
        # 13. REAL ROCK COLLAPSE & MONOLITHIC DOOR SLAM!
        place('rock_collapse', 71.0, vol=0.95)
        place('portal_slam', 74.8, vol=1.0)

    # Clean multi-track mixing
    speech_norm = speech / (np.max(np.abs(speech)) + 1e-6) * 0.90
    master = speech_norm + np.clip(foley, -0.6, 0.6) * 0.85
    master = master / (np.max(np.abs(master)) + 1e-6) * 0.95
    
    temp_wav = output_path.parent / f"temp_{output_path.stem}.wav"
    sf.write(str(temp_wav), master, sr)
    
    subprocess.run([
        ffmpeg, '-y',
        '-i', str(temp_wav),
        '-c:a', 'libmp3lame', '-b:a', '160k',
        str(output_path)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    temp_wav.unlink()
    print(f"Master mixed with REAL organic SFX: {output_path} ({output_path.stat().st_size / 1024:.1f} KB)")

# Mix both Arabic and English
mix_track(
    Path('/home/user/production_vault/test_pilot_serdab_v3/speech_full.mp3'),
    Path('/home/user/production_vault/test_pilot_serdab_v3/audio_mixed_master.mp3'),
    is_english=False
)

mix_track(
    Path('/home/user/production_vault/test_pilot_mythic_vault_en/speech_full.mp3'),
    Path('/home/user/production_vault/test_pilot_mythic_vault_en/audio_mixed_master.mp3'),
    is_english=True
)
