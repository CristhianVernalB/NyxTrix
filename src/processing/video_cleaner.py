import subprocess
import json
import os
import re
import sys
from pathlib import Path
import threading

print_lock = threading.Lock()
original_print = print

def safe_print(*args, **kwargs):
    with print_lock:
        original_print(*args, **kwargs)

print = safe_print

def get_metadata(filepath):
    """Gets metadata using ffprobe and returns it as a JSON dict."""
    cmd = [
        'ffprobe',
        '-v', 'quiet',
        '-print_format', 'json',
        '-show_format',
        '-show_streams',
        str(filepath)
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"[!] Error reading metadata for {filepath}: {e}")
        return None
    except FileNotFoundError:
        print("[!] Error: ffprobe not found. Please make sure ffmpeg/ffprobe is installed and in your PATH.")
        sys.exit(1)

def verify_cleaning(original_meta, new_meta):
    """Compares metadata to ensure it was stripped."""
    if not original_meta or not new_meta:
        return False
        
    def get_all_tags(meta):
        tags = {}
        if 'format' in meta:
            fmt = meta['format']
            if 'tags' in fmt:
                for k, v in fmt['tags'].items():
                    tags[f"Global: {k}"] = v
            # Stubborn container fields
            for stubborn in ['major_brand', 'minor_version', 'compatible_brands', 'encoder']:
                if stubborn in fmt:
                    tags[f"Format ({stubborn})"] = fmt[stubborn]
                    
        if 'streams' in meta:
            for i, stream in enumerate(meta['streams']):
                st_type = stream.get('codec_type', 'unknown')
                if 'tags' in stream:
                    for k, v in stream['tags'].items():
                        tags[f"Stream {i} ({st_type}): {k}"] = v
                # Stubborn stream fields
                for stubborn in ['handler_name', 'vendor_id', 'encoder']:
                    if stubborn in stream:
                        tags[f"Stream {i} ({st_type}) {stubborn}"] = stream[stubborn]
        return tags

    orig_tags = get_all_tags(original_meta)
    new_tags = get_all_tags(new_meta)
    
    removed_tags = {k: v for k, v in orig_tags.items() if k not in new_tags}
    modified_tags = {k: (orig_tags[k], new_tags[k]) for k in orig_tags if k in new_tags and orig_tags[k] != new_tags[k]}
    
    if removed_tags:
        print("  - Removed metadata:")
        for k, v in removed_tags.items():
            print(f"    * [-] {k}: {v}")
            
    if modified_tags:
        print("  - Modified metadata:")
        for k, (old_v, new_v) in modified_tags.items():
            print(f"    * [~] {k}: {old_v} -> {new_v}")

    if not removed_tags and not modified_tags:
        print("  - No metadata was removed or modified.")

    # Filter out safe/mandatory MP4 structural tags from the warning
    safe_patterns = [
        "major_brand", "minor_version", "compatible_brands", 
        "language: und"
    ]
    
    suspicious_tags = {}
    for k, v in new_tags.items():
        is_safe = False
        for pattern in safe_patterns:
            if pattern in k or (pattern == "language: und" and "language" in k and v == "und"):
                is_safe = True
                break
        if not is_safe:
            suspicious_tags[k] = v

    if suspicious_tags:
        print(f"  - Warning: Some metadata remains:")
        footprints = ["google", "lavf", "handbrake", "adobe", "apple", "quicktime"]
        for k, v in suspicious_tags.items():
            line = f"    * [=] {k}: {v}"
            # Highlight potential digital footprints
            if any(fp in str(v).lower() for fp in footprints):
                line += " <--- DIGITAL FOOTPRINT DETECTED!"
            print(line)
    else:
        print("  - All metadata successfully stripped.")
        
    return True

def clean_video(input_path, output_path, remove_subs=False, remove_audio=False, optimize_shorts=False, uniquify=False, mirror=False, format_vertical=False, a_rate=48000, upscale=False, overlay_text=None, fontsize=60, watermark=False, watermark2=False, extreme=False, crop_top=0, crop_bottom=0, follow_text=None, hw_accel=False):
    """Cleans video metadata and optionally removes subtitles/audio tracks."""
    cmd = [
        'ffmpeg',
        '-i', str(input_path),
        '-map_metadata', '-1',       # Remove global metadata
        '-map_metadata:s:v', '-1',   # Remove video stream metadata
        '-map_metadata:s:a', '-1',   # Remove audio stream metadata
        '-map_metadata:s:s', '-1',   # Remove subtitle stream metadata
    ]
    
    # Video handling
    filters = []
    pre_filters = []
    filter_complex = None
    
    if crop_top > 0 or crop_bottom > 0:
        crop_h = 100 - crop_top - crop_bottom
        crop_y = crop_top
        pre_filters.append(f'crop=iw:ih*{crop_h/100}:0:ih*{crop_y/100}')
        
    if extreme:
        # UNIVERSAL BYPASS FORMULA: Geometric warp, histogram shift, noise, speed mutation
        pre_filters.append('crop=iw*0.82:ih*0.82')
        filters.append('lenscorrection=cx=0.5:cy=0.5:k1=-0.04:k2=0.04')
        filters.append('colorlevels=rimin=0.03:gimin=0.03:bimin=0.03:rimax=0.97:gimax=0.97:bimax=0.97')
        filters.append('eq=brightness=0.05:contrast=1.15:saturation=1.25:gamma=0.95')
        filters.append('hue=h=18')
        filters.append('noise=alls=6:allf=t')
        filters.append('unsharp=5:5:0.8:5:5:0.0')
        filters.append('fps=29.97') # Desynchronize framerate
        filters.append('setpts=(1/1.05)*PTS') # Speed up slightly by 5%
    elif uniquify:
        # Stronger changes: 5% crop, color shift, noise, vignette, 7% speedup
        pre_filters.append('crop=iw*0.95:ih*0.95')
        filters.append('eq=brightness=0.04:contrast=1.04:saturation=1.1')
        filters.append('noise=alls=2:allf=t')
        filters.append('vignette=angle=PI/5')
        filters.append('setpts=(1/1.07)*PTS')
        
    if mirror:
        pre_filters.append('hflip')
        
    if format_vertical:
        # Create a vertical 9:16 video (1080x1920) with blurred background
        pre_filter_str = f"[0:v]{','.join(pre_filters)}[pre];[pre]" if pre_filters else "[0:v]"
        
        filter_complex = (
            f"{pre_filter_str}split[original][copy];"
            "[original]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=luma_radius=25:luma_power=3[bg];"
            "[copy]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2[outv]"
        )
        
    if upscale and not format_vertical:
        filters.append('scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,pad=1920:1080:(ow-iw)/2:(oh-ih)/2')
        
    if overlay_text:
        safe_text = overlay_text.replace("'", "\\'").replace(":", "\\:")
        font_path = "C\\:/Windows/Fonts/arialbd.ttf"
        filters.append(f"drawtext=fontfile='{font_path}':text='{safe_text}':fontcolor=white:fontsize={fontsize}:x=(w-text_w)/2:y=(h/6)-(text_h/2):borderw=6:bordercolor=black")
        
    if follow_text:
        safe_follow = follow_text.replace("'", "\\'").replace(":", "\\:")
        font_path = "C\\:/Windows/Fonts/arialbd.ttf"
        filters.append(f"drawtext=fontfile='{font_path}':text='{safe_follow}':fontcolor=white@0.9:fontsize=32:x=(w-text_w)/2:y=(h/14)-(text_h/2):borderw=2:bordercolor=black")
        
    if watermark or watermark2:
        watermark_text = "NyxTrix_Beta" if watermark2 else "NyxTrix_Alpha"
        font_path = "C\\:/Windows/Fonts/arialbd.ttf"
        filters.append(f"drawtext=fontfile='{font_path}':text='{watermark_text}':fontcolor=white@0.05:fontsize=35:x=40:y='mod(t*40, h)':shadowcolor=black@0.05:shadowx=1:shadowy=1")
        
    # Codec setup
    v_codec = ['-c:v', 'h264_amf', '-quality', 'speed', '-rc', 'cqp', '-qp_i', '22', '-qp_p', '22', '-qp_b', '22'] if hw_accel else ['-c:v', 'libx264', '-preset', 'fast', '-crf', '21']
        
    if filter_complex:
        if filters:
            vf_string = ','.join(filters)
            filter_complex += f";[outv]{vf_string}[finalv]"
            cmd.extend(['-filter_complex', filter_complex, '-map', '[finalv]'])
        else:
            cmd.extend(['-filter_complex', filter_complex, '-map', '[outv]'])
        
        cmd.extend(['-map', '0:a?'])
        cmd.extend(v_codec)
    else:
        all_linear_filters = pre_filters + filters
        if all_linear_filters:
            vf_string = ','.join(all_linear_filters)
            cmd.extend(v_codec + ['-vf', vf_string])
        else:
            cmd.extend(['-c:v', 'copy'])
        
    # Audio handling
    if remove_audio:
        cmd.append('-an')
    else:
        if extreme:
            new_rate = int(a_rate * 1.05)
            cmd.extend([
                '-c:a', 'aac',
                '-b:a', '192k',
                '-af', f'asetrate={new_rate},aresample={a_rate},aecho=0.8:0.88:60:0.4'
            ])
        elif uniquify:
            new_rate = int(a_rate * 1.07)
            cmd.extend([
                '-c:a', 'aac',
                '-b:a', '192k',
                '-af', f'asetrate={new_rate},aresample={a_rate}'
            ])
        else:
            cmd.extend(['-c:a', 'copy'])
        
    # Subtitle handling
    if remove_subs:
        cmd.append('-sn')
    else:
        cmd.extend(['-c:s', 'copy'])
        
    # Nuclear Cleaning Strategy
    cmd.extend([
        '-map_chapters', '-1',        
        '-fflags', '+bitexact',       
        '-flags', '+bitexact',        
        '-brand', 'mp42',             
        '-empty_hdlr_name', 'true',   
        '-movflags', '+faststart',    
    ])
    
    stubborn_tags = [
        'encoder', 'major_brand', 'minor_version', 'compatible_brands',
        'creation_time', 'modification_time', 'handler_name', 'vendor_id',
        'composer', 'artist', 'album', 'genre', 'comment', 'description', 'title'
    ]
    
    for tag in stubborn_tags:
        cmd.extend(['-metadata', f'{tag}='])
        cmd.extend(['-metadata:s:v', f'{tag}='])
        cmd.extend(['-metadata:s:a', f'{tag}='])
        cmd.extend(['-metadata:s:s', f'{tag}='])

    if optimize_shorts:
        found_hashtags = re.findall(r'#\w+', input_path.stem)
        clean_title = re.sub(r'#\w+', '', input_path.stem).strip()
        if not clean_title:
            clean_title = input_path.stem
            
        default_hashtags = ["#shorts", "#tiktok", "#viral", "#fyp"]
        all_hashtags = found_hashtags.copy()
        for ht in default_hashtags:
            if ht not in all_hashtags:
                all_hashtags.append(ht)
                
        hashtags_str = " ".join(all_hashtags)
        
        cmd.extend([
            '-metadata', f'title={clean_title}',
            '-metadata', 'genre=Shorts',
            '-metadata', f'description={clean_title} {hashtags_str}',
            '-metadata', f'comment={clean_title} {hashtags_str}',
        ])
        
        if not watermark2:
            cmd.extend([
                '-metadata', 'artist=NyxTrix',
                '-metadata', 'copyright=NyxTrix',
                '-metadata', 'publisher=NyxTrix',
            ])

    cmd.append(str(output_path))
    
    try:
        subprocess.run(cmd + ['-y'], capture_output=True, text=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[!] Error processing {input_path}: {e.stderr}")
        return False
    except FileNotFoundError:
        print("[!] Error: ffmpeg not found.")
        sys.exit(1)
