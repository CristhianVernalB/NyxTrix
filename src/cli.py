import argparse
import sys
from pathlib import Path
import concurrent.futures

from src.download.downloader import download_from_links
from src.processing.video_cleaner import clean_video, get_metadata
from src.ai.narrator import extract_frames_and_audio, generate_script_from_frames, generate_script_pro
from src.ai.tts import generate_tts, get_audio_duration
import subprocess
import shutil

def cmd_download(args):
    if not Path(args.archivo).exists():
        print(f"[!] No se encontró el archivo '{args.archivo}'.")
        print("Asegúrate de que la ruta sea correcta.")
        return
    download_from_links(args.archivo, output_dir="ig", cookies_file="config/cookies.txt")

def cmd_process(args):
    input_path = Path(args.input)
    
    if not input_path.exists():
        print(f"[!] Error: La ruta de entrada '{input_path}' no existe.")
        return
        
    video_extensions = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.m4v'}
    
    if input_path.is_file():
        if input_path.suffix.lower() in video_extensions:
            process_file(input_path, args)
        else:
            print(f"[!] Error: '{input_path}' no es un archivo de video soportado.")
    elif input_path.is_dir():
        pattern = "**/*" if args.recursive else "*"
        videos_to_process = [file for file in input_path.glob(pattern) if file.is_file() and file.suffix.lower() in video_extensions]
        
        if videos_to_process:
            print(f"[*] Procesando {len(videos_to_process)} videos en paralelo...")
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(process_file, file, args) for file in videos_to_process]
                for future in concurrent.futures.as_completed(futures):
                    pass
            print("\n[+] ¡Todos los videos han sido procesados exitosamente!")
        else:
            print(f"[!] No se encontraron videos soportados en '{input_path}'.")

def cmd_ai_edit(args):
    input_file = Path(args.input)
    if not input_file.exists():
        print(f"[!] Archivo '{input_file}' no encontrado.")
        return
        
    temp_dir = Path("temp_ai_editor")
    temp_dir.mkdir(exist_ok=True)
    tts_audio = temp_dir / "narracion.mp3"
    
    if args.pro:
        # Lógica de ia.py (Pro)
        srt_subs = temp_dir / "subtitulos.srt"
        final_output = input_file.parent / f"pro_{input_file.name}"
        
        frames, audio_path, duration = extract_frames_and_audio(input_file, temp_dir, extract_audio=True)
        script_text = generate_script_pro(frames, audio_path, duration, args.key)
        
        if not generate_tts(script_text, str(tts_audio), str(srt_subs)):
            print("[!] Falló la generación de voz o subtítulos.")
            return
            
        print("[*] Fase 4: Aplicando magia FFmpeg (Sincronización, Bucle, Filtros y Subtítulos Amarillos)...")
        shutil.copy(str(srt_subs), "subs_temp.srt")
        
        filter_complex = (
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=luma_radius=25:luma_power=3[bg];"
            "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2[merged];"
            "[merged]crop=iw*0.95:ih*0.95,eq=brightness=0.04:contrast=1.04:saturation=1.1,noise=alls=2:allf=t,vignette=angle=PI/5,scale=1080:1920[uniquified];"
            "[uniquified]drawtext=fontfile='/Windows/Fonts/arialbd.ttf':text='NyxTrix':fontcolor=white@0.15:fontsize=35:x=40:y='mod(t*40, h)':shadowcolor=black@0.2:shadowx=2:shadowy=2[watermarked];"
            "[watermarked]subtitles=subs_temp.srt:force_style='FontName=Arial\\,FontSize=16\\,PrimaryColour=&H0000FFFF\\,Outline=2\\,Shadow=1\\,MarginV=25'[finalv];"
            "[0:a]volume=0.25[bga];"
            "[1:a]volume=1.0[ttsa];"
            "[bga][ttsa]amix=inputs=2:duration=longest[finala]"
        )
        
        tts_duration = get_audio_duration(tts_audio)
        target_duration = max(61.0, tts_duration)
        
        cmd = [
            'ffmpeg', '-y', '-stream_loop', '-1', '-i', str(input_file), '-i', str(tts_audio),
            '-filter_complex', filter_complex, '-map', '[finalv]', '-map', '[finala]',
            '-t', str(target_duration), '-c:v', 'h264_amf', '-quality', 'speed', '-rc', 'cqp',
            '-qp_i', '22', '-qp_p', '22', '-qp_b', '22', '-c:a', 'aac', '-b:a', '192k',
            '-map_metadata', '-1', '-map_chapters', '-1', '-fflags', '+bitexact', '-flags', '+bitexact',
            str(final_output)
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if os.path.exists("subs_temp.srt"):
            os.remove("subs_temp.srt")
            
        if result.returncode == 0:
            print(f"\n[🚀] ¡OBRA MAESTRA CREADA! Guardado como: {final_output}")
        else:
            print(f"[!] Error fatal de FFmpeg:\n{result.stderr}")
            
    else:
        # Lógica de edicion.py (Normal)
        sync_video = temp_dir / "sync.mp4"
        final_output = input_file.parent / f"ia_{input_file.name}"
        
        frames, _, _ = extract_frames_and_audio(input_file, temp_dir, extract_audio=False)
        script_text = generate_script_from_frames(frames, args.key)
        
        if not generate_tts(script_text, str(tts_audio)):
            print("[!] Falló la generación de voz.")
            return
            
        print("[*] Fase 4: Recortando el video y sincronizando la nueva voz...")
        cmd = [
            'ffmpeg', '-y', '-i', str(input_file), '-i', str(tts_audio),
            '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-shortest', str(sync_video)
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        print("[*] Fase 5: Aplicando filtros anti-copyright (Blur, Vertical, Watermark)...")
        # Aquí reutilizamos procesar en vez de llamar a v_copy directamente
        # Creamos un pseudo-args object
        class Args: pass
        p_args = Args()
        p_args.output = str(input_file.parent)
        p_args.prefix = "ia_"
        p_args.uniquify = True
        p_args.mirror = False
        p_args.format_vertical = True
        p_args.upscale = False
        p_args.text = None
        p_args.fontsize = 60
        p_args.watermark = False
        p_args.watermark2 = True
        p_args.extreme = False
        p_args.crop_top = 0
        p_args.crop_bottom = 0
        p_args.follow_text = None
        p_args.remove_subs = False
        p_args.remove_audio = False
        p_args.shorts = False
        p_args.hw_accel = False
        
        process_file(sync_video, p_args)

def main():
    parser = argparse.ArgumentParser(description="NyxTrix - Herramienta de Procesamiento y Automatización Multimedia")
    subparsers = parser.add_subparsers(dest="command", help="Comandos disponibles")
    
    # --- Comando Download ---
    parser_dl = subparsers.add_parser("download", help="Descargar videos desde un archivo de texto con enlaces")
    parser_dl.add_argument("archivo", help="Ruta al archivo txt (ej: config/enlaces.txt)", nargs='?', default="config/enlaces.txt")
    
    # --- Comando Process ---
    parser_pr = subparsers.add_parser("process", help="Limpiar metadatos, formatear y evadir copyright")
    parser_pr.add_argument("input", help="Archivo de video o directorio de entrada")
    parser_pr.add_argument("-o", "--output", help="Directorio de salida", default=None)
    parser_pr.add_argument("-r", "--recursive", help="Procesar carpetas recursivamente", action="store_true")
    parser_pr.add_argument("--uniquify", help="Aplicar bypass básico (crop 5%, ruido, viñeta, speedup 7%)", action="store_true")
    parser_pr.add_argument("--extreme", help="Aplicar bypass extremo (warp, hue shift, reverb)", action="store_true")
    parser_pr.add_argument("--format-vertical", help="Formatear a 9:16 para TikTok/Reels", action="store_true")
    parser_pr.add_argument("--mirror", help="Voltear horizontalmente", action="store_true")
    parser_pr.add_argument("--watermark", help="Añadir marca de agua por defecto", action="store_true")
    parser_pr.add_argument("--watermark2", help="Añadir marca de agua secundaria", action="store_true")
    parser_pr.add_argument("--text", help="Añadir texto estilo meme en la parte superior", type=str)
    parser_pr.add_argument("--follow-text", help="Añadir texto pequeño (ej: 'Síguenos')", type=str)
    parser_pr.add_argument("--crop-top", help="Recortar % superior (ej: 15 para quitar marcas)", type=int, default=0)
    parser_pr.add_argument("--crop-bottom", help="Recortar % inferior", type=int, default=0)
    parser_pr.add_argument("--prefix", help="Prefijo (default: cleaned_)", default="cleaned_")
    parser_pr.add_argument("--remove-audio", help="Quitar audio", action="store_true")
    parser_pr.add_argument("--remove-subs", help="Quitar subtitulos", action="store_true")
    parser_pr.add_argument("--shorts", help="Optimizar tags para Shorts", action="store_true")
    parser_pr.add_argument("--upscale", help="Reescalar a 1080p", action="store_true")
    parser_pr.add_argument("--fontsize", help="Tamaño de fuente del texto", type=int, default=60)
    parser_pr.add_argument("--hw-accel", help="Usar aceleración AMD AMF (h264_amf)", action="store_true")
    
    # --- Comando AI Edit ---
    parser_ai = subparsers.add_parser("ai-edit", help="Usar Gemini y Edge TTS para narrar videos")
    parser_ai.add_argument("input", help="Video original")
    parser_ai.add_argument("-k", "--key", help="Gemini API Key", default=None)
    parser_ai.add_argument("--pro", help="Usar modo PRO (Video de 1 minuto, Subtítulos en pantalla, Sincronización perfecta)", action="store_true")

    args = parser.parse_args()
    
    if args.command == "download":
        cmd_download(args)
    elif args.command == "process":
        cmd_process(args)
    elif args.command == "ai-edit":
        cmd_ai_edit(args)
    else:
        parser.print_help()
