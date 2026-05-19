import os
import sys
import subprocess
from pathlib import Path

try:
    from google import genai
    from PIL import Image
except ImportError:
    print("[!] Faltan librerías. Asegúrate de instalar todo corriendo:")
    print("    pip install google-genai pillow")
    sys.exit(1)

def extract_frames_and_audio(video_path, output_dir, num_frames=3, extract_audio=True):
    """Extrae fotogramas clave y opcionalmente el audio de un video."""
    print(f"[*] Fase 1: Extrayendo {num_frames} imágenes clave del video para Gemini...")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    frames = []
    dur_cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(video_path)]
    try:
        duration_str = subprocess.check_output(dur_cmd).decode('utf-8').strip()
        duration = float(duration_str)
    except:
        duration = 10.0 # fallback
        
    interval = duration / (num_frames + 1)
    
    # 1. Extraer fotogramas clave
    for i in range(1, num_frames + 1):
        time_mark = interval * i
        frame_path = os.path.join(output_dir, f"frame_{i}.jpg")
        cmd = ['ffmpeg', '-y', '-ss', str(time_mark), '-i', str(video_path), '-vframes', '1', '-q:v', '2', frame_path]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(frame_path):
            frames.append(frame_path)
            
    # 2. Extraer pista de audio si se solicita
    audio_path = None
    if extract_audio:
        print("    - Extrayendo audio ligero para contexto adicional...")
        audio_path = os.path.join(output_dir, "context_audio.mp3")
        cmd_audio = ['ffmpeg', '-y', '-i', str(video_path), '-q:a', '5', '-map', '0:a?', audio_path]
        subprocess.run(cmd_audio, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        if not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1000:
            audio_path = None
            
    return frames, audio_path, duration

def get_gemini_api_key(passed_key=None):
    api_key = passed_key or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n" + "="*70)
        print("🚫 ERROR FATAL: FALTA TU API KEY DE GEMINI")
        print("Para que la IA 'vea' el video y escriba el guion, necesitas una API Key.\n")
        print("1. Ve a: https://aistudio.google.com/app/apikey (Es gratis)")
        print("2. Crea una clave y cópiala.")
        print("3. Puedes pasarla al script usando el parámetro -k:")
        print("   python main.py ai-edit tu_video.mp4 -k \"TU_CLAVE_AQUI\"")
        print("="*70 + "\n")
        sys.exit(1)
    return api_key

def generate_script_from_frames(frames_paths, passed_key=None):
    """Genera un guion corto basado solo en imágenes."""
    api_key = get_gemini_api_key(passed_key)
    client = genai.Client(api_key=api_key)
    print("[*] Fase 2: Conectando con Gemini para escribir un guion viral corto...")
    
    images = [Image.open(p) for p in frames_paths]
    
    prompt = (
        "Eres un narrador de TikTok experto en hacer videos virales que retienen a la audiencia. "
        "Mira estas imágenes secuenciales extraídas de un video y escribe un guion MUY CORTO (máximo 15 segundos hablados). "
        "Haz que suene intrigante, divertido o sorprendente. "
        "REGLA DE ORO: Escribe ÚNICAMENTE las palabras que el narrador dirá. "
        "NO incluyas introducciones, ni acotaciones visuales, ni corchetes, ni títulos."
    )
    
    try:
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=[prompt] + images
        )
        texto = response.text.strip()
        print(f"\n📝 Guion Generado:\n{texto}\n")
        return texto
    except Exception as e:
        print(f"[!] Error al generar el guion con la IA: {e}")
        sys.exit(1)

def generate_script_pro(frames_paths, audio_path, duration, passed_key=None):
    """Genera un guion sincronizado matemáticamente con la duración usando frames y audio."""
    import time
    api_key = get_gemini_api_key(passed_key)
    client = genai.Client(api_key=api_key)
    
    uploaded_audio = None
    if audio_path:
        print("    - Subiendo pista de audio a la IA...")
        uploaded_audio = client.files.upload(file=str(audio_path))
        while uploaded_audio.state.name == "PROCESSING":
            time.sleep(2)
            uploaded_audio = client.files.get(name=uploaded_audio.name)
            
        if uploaded_audio.state.name == "FAILED":
            uploaded_audio = None
            print("    - Falló la subida del audio, continuando solo con imágenes.")

    print(f"[*] Fase 2: Escribiendo guion sincronizado matemáticamente ({int(duration)} segundos)...")
    
    images = [Image.open(p) for p in frames_paths]
    word_count = int(duration * 2.2) # ~130 palabras por minuto
    
    contents = [
        "Eres un narrador experto de TikTok. "
        "Escucha atentamente el audio y mira las imágenes clave de este video. Escribe un guion atrapante sobre la historia. "
        f"EL VIDEO DURA EXACTAMENTE {int(duration)} SEGUNDOS. Tienes que escribir un guion que un humano tarde exactamente ese tiempo en leer. "
        f"Por lo tanto, DEBES escribir un texto continuo de aproximadamente {word_count} palabras. "
        "Narra los eventos poco a poco, detalla cada momento sin adelantarte a la acción, para llenar todo el tiempo de manera continua. "
        "REGLA DE ORO: Escribe ÚNICAMENTE las palabras que el narrador dirá. "
        "NO incluyas corchetes, acotaciones visuales, ni introducciones."
    ]
    
    if uploaded_audio:
        contents.append(uploaded_audio)
    contents.extend(images)
    
    try:
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=contents
        )
        texto = response.text.strip()
        print(f"\n📝 Guion Generado (Longitud: {len(texto)} caracteres):\n{texto[:150]}... [Continúa]\n")
        
        # Cleanup
        if uploaded_audio:
            try:
                client.files.delete(name=uploaded_audio.name)
            except:
                pass
                
        return texto
    except Exception as e:
        print(f"[!] Error al generar el guion: {e}")
        sys.exit(1)
