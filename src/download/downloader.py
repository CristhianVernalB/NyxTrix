import subprocess
import sys
import os
import re
from pathlib import Path

def clean_links_file(file_path):
    """Limpia el archivo de enlaces eliminando texto extra y comentarios."""
    temp_file = str(file_path) + ".tmp"
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print(f"[!] No se encontró el archivo '{file_path}'.")
        return None
    
    urls = []
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        match = re.search(r'\]\((https?://[^\)]+)\)', line)
        if match:
            urls.append(match.group(1))
        else:
            match = re.search(r'(https?://[^\s\]]+)', line)
            if match:
                urls.append(match.group(1))
                
    with open(temp_file, 'w', encoding='utf-8') as f:
        for url in urls:
            f.write(url + '\n')
            
    return temp_file

def download_from_links(file_path_str, output_dir="ig", cookies_file="config/cookies.txt"):
    """Descarga videos desde un archivo de texto con enlaces."""
    file_path = Path(file_path_str)
    
    print(f"[*] Preparando para descargar enlaces desde: {file_path}")
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    temp_file = clean_links_file(file_path)
    if not temp_file:
        return False
        
    # Verificar cookies
    cookies_args = []
    if os.path.exists(cookies_file):
        cookies_args = ['--cookies', cookies_file]
    else:
        print(f"[-] Advertencia: No se encontró archivo de cookies en '{cookies_file}'. Algunas descargas pueden fallar.")
        
    # El comando de yt-dlp usando batch file (-a)
    cmd = [
        sys.executable, '-m', 'yt_dlp',
        *cookies_args,
        '-a', temp_file,
        '--replace-in-metadata', 'title', r'#\S+', '', # Elimina todos los hashtags
        '-f', 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        '-o', f'{output_dir}/%(title)s.%(ext)s'
    ]
    
    try:
        subprocess.run(cmd, check=True)
        print("\n[+] ¡Descarga masiva completada con éxito!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n[!] Error durante la descarga. Código: {e.returncode}")
        return False
    except FileNotFoundError:
        print("\n[!] Error: No se encuentra yt-dlp. ¿Está instalado?")
        return False
    finally:
        if os.path.exists(temp_file):
            os.remove(temp_file)
