import os
import sys
import subprocess

def generate_tts(text, output_audio, output_subs=None):
    """Genera audio a partir de texto usando Edge TTS y opcionalmente subtítulos."""
    print("[*] Generando voz humana usando Microsoft Edge TTS...")
    safe_text = text.replace('\n', ' ').replace('"', '').replace("'", "")
    
    cmd = [
        sys.executable, '-m', 'edge_tts',
        '-v', 'es-MX-JorgeNeural',
        '-t', safe_text,
        '--write-media', output_audio
    ]
    
    if output_subs:
        cmd.extend(['--write-subtitles', output_subs])
        
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    if output_subs:
        return os.path.exists(output_audio) and os.path.exists(output_subs)
    return os.path.exists(output_audio)

def get_audio_duration(file_path):
    """Obtiene la duración de un archivo de audio/video."""
    cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(file_path)]
    try:
        return float(subprocess.check_output(cmd).decode('utf-8').strip())
    except:
        return 61.0
