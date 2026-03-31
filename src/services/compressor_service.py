import threading, os, zipfile, shutil, io, tempfile, subprocess
from pathlib import Path
from typing import Dict, Literal
from PIL import Image

from src.constants import APP_NAME, AUDIO_EXTS, IMAGE_EXTS, VIDEO_EXTS
from src.managers.tool_manager import ToolManager
from src.utils import get_media_duration, has_alpha, human_readable_size, is_animated_svg, is_tiff_bw

def _get_quality_profile(quality: Literal["highest", "medium", "low"]) -> Dict[str, object]:
    profiles = {
        # Smallest size, noticeable but still acceptable quality loss
        "highest": {
            "zip_compress_level": 9,
            "zopfli_iterations": 50,

            "jpeg_quality": 40,
            "png_optimize": True,
            "png_compress_level": 9,
            "webp_quality": 40,
            "webp_lossless": False,
            "tiff_compression": "tiff_adobe_deflate",
            "bmp_compression": "bmp_rle",
            "gif_colors": 32,          # aggressive color reduction
            "gif_dither": False,       # no dithering → smaller
            "gif_optimize": True,

            # Media
            "ffmpeg_preset": "slow",
            "crf": 30,
            "audio_kbps": 56,
        },

        # Smaller size, moderate but acceptable quality loss
        "medium": {
            "zip_compress_level": 8,
            "zopfli_iterations": 45,

            "jpeg_quality": 45,
            "png_optimize": True,
            "png_compress_level": 8,
            "webp_quality": 55,
            "webp_lossless": False,
            "tiff_compression": "tiff_adobe_deflate",
            "bmp_compression": "bmp_rle",
            "gif_colors": 64,          # fewer colors
            "gif_dither": False,
            "gif_optimize": True,

            "ffmpeg_preset": "slow",
            "crf": 27,
            "audio_kbps": 80,
        },

        # Balanced trade-off: medium file size and quality
        "low": {
            "zip_compress_level": 7,
            "zopfli_iterations": 40,

            "jpeg_quality": 60,
            "png_optimize": True,
            "png_compress_level": 7,
            "webp_quality": 70,
            "webp_lossless": False,
            "tiff_compression": "tiff_deflate",
            "bmp_compression": "bmp_rle",
            "gif_colors": 128,
            "gif_dither": True,  
            "gif_optimize": True,

            "ffmpeg_preset": "medium",
            "crf": 27,
            "audio_kbps": 96,
        },
    }

    return profiles.get(quality, profiles["medium"])

def _compress_raster_image(data: bytes, ext: str, profile: Dict[str, object], log_callback = None) -> bytes:
    """Compress raster images using Pillow with given profile settings"""
    output = io.BytesIO()

    try:
        # Verify image can be opened
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
    except Exception as e:
        if log_callback:
            log_callback(f"Data is not a valid image: {e}", "warn")
        return data
        
    try:
        # Re-open image for processing
        with Image.open(io.BytesIO(data)) as img:
            # Normalize colorspace depending on alpha
            if has_alpha(img):
                img = img.convert("RGBA")
            else:
                img = img.convert("RGB")

            # Map extension to Pillow format
            ext_map = {
                ".jpg": "JPEG",
                ".jpeg": "JPEG",
                ".png": "PNG",
                ".webp": "WEBP",
                ".tif": "TIFF",
                ".tiff": "TIFF",
                ".bmp": "BMP",
                ".gif": "GIF",
            }
            fmt = ext_map.get(ext.lower(), "JPEG")

            # Apply compression settings depending on format
            if fmt == "JPEG":
                img.save(
                    output,
                    format=fmt,
                    quality=int(profile.get("jpeg_quality", 75)),
                    progressive=True
                )
            elif fmt == "PNG":
                img.save(
                    output,
                    format=fmt,
                    optimize=bool(profile.get("png_optimize", True)),
                    compress_level=int(profile.get("png_compress_level", 6)),
                )
            elif fmt == "WEBP":
                img.save(
                    output,
                    format=fmt,
                    quality=int(profile.get("webp_quality", 75)),
                    lossless=bool(profile.get("webp_lossless", False)),
                )

            elif fmt == "TIFF":
                img.save(
                    output,
                    format=fmt,
                    compression=profile.get("tiff_compression", "tiff_deflate"),
                )

            elif fmt == "BMP":
                compression = profile.get("bmp_compression", "raw")
                if compression.lower() == "rle":
                    img.save(output, format=fmt, compression="bmp_rle")
                else:
                    img.save(output, format=fmt)

            elif fmt == "GIF":
                img = img.convert("P", palette=Image.ADAPTIVE,
                        colors=profile.get("gif_colors", 256), 
                        dither=Image.FLOYDSTEINBERG if profile.get("gif_dither", True) else Image.NONE)
                img.save(output,
                        format="GIF",
                        optimize=profile.get("gif_optimize", True),
                        save_all=True)

            else:
                # Fallback → default to JPEG
                img.save(
                    output,
                    format="JPEG",
                    quality=int(profile.get("jpeg_quality", 75)),
                    optimize=True,
                )
    except Exception as e:
        if log_callback:
            log_callback(f"Error on _compress_raster_image(): {e}", "error")

        # Fallback: return original data if compression fails
        return data

    # Return compressed data if smaller, else original
    return output.getvalue() if len(output.getvalue()) < len(data) else data

def _deep_optimize_raster_image(data: bytes, ext: str, tool_manager: ToolManager, log_callback=None) -> bytes:
    """"Further optimize images using external tools (optipng, advpng, jpegtran, etc.)"""
    try:
        profile = _get_quality_profile("highest")
        ext = ext.lower()
        out_path = ""
        tmp_path = ""
        process = None
        return_code = -1
        stderr = None

        # Only JPEG supported
        if ext in [".jpg", ".jpeg"]:
            result = tool_manager.load_tool("jpegtran")
            tool_path, _, dll_error = (result['tool'], None, result['error'])

            if dll_error and log_callback:
                log_callback(dll_error, "error")
                return data

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            out_path = tmp_path + ".out"

            # Use highest optimization settings despite speed cost
            cmd = [tool_path, "-optimize", "-progressive", "-copy", "none", "-outfile", out_path, tmp_path]

            process = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)

            _, stderr = process.communicate()
            return_code = process.returncode

            if return_code not in [0, 1] and log_callback:
                last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                return data

            if os.path.exists(out_path):
                with open(out_path, "rb") as f:
                    optimized = f.read()
                if len(optimized) < len(data) and return_code in [0, 1]:
                    return optimized

            return data

        # Only PNG supported
        elif ext == ".png":
            optipng_result = tool_manager.load_tool("optipng")
            pngquant_result = tool_manager.load_tool("pngquant")
            advpng_result = tool_manager.load_tool("advpng")

            optipng, _, dll_error = (optipng_result['tool'], None, optipng_result['error'])
            if dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            pngquant, _, dll_error = (pngquant_result['tool'], None, pngquant_result['error'])
            if dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            advpng, _, dll_error = (advpng_result['tool'], None, advpng_result['error'])
            if dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            if pngquant:
                pngquant_output = tmp_path + ".q.png"
                process = subprocess.Popen(
                    [pngquant, "--quality=0-100", "--speed=1", "--force",
                    "--output", pngquant_output, tmp_path],
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                )

                _, stderr = process.communicate()
                return_code = process.returncode

                if return_code not in [0, 1] and log_callback:
                    last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                    log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                    return data

                tmp_path = pngquant_output

            if optipng:
                process = subprocess.Popen(
                    [optipng, "-o7", "-strip", "all", tmp_path],
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                )

                _, stderr = process.communicate()
                return_code = process.returncode

                if return_code not in [0, 1] and log_callback:
                    last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                    log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                    return data

            if advpng:
                process = subprocess.Popen(
                    [advpng, "-z", "-4", tmp_path],
                    text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                )

                _, stderr = process.communicate()
                return_code = process.returncode

                if return_code not in [0, 1] and log_callback:
                    last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                    log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                    return data

            with open(tmp_path, "rb") as f:
                optimized = f.read()

            return optimized if len(optimized) < len(data) and return_code in [0, 1] else data

        # Only GIF supported
        elif ext == ".gif":
            result = tool_manager.load_tool("gifsicle")
            tool_path, _, dll_error = (result['tool'], None, result['error'])

            if dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            out_path = tmp_path + ".out"

            # Use highest optimization settings despite speed cost, lossy
            cmd = [tool_path, "-O3", "--lossy=80", tmp_path, "-o", out_path]

            process = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)

            _, stderr = process.communicate()
            return_code = process.returncode

            if return_code not in [0, 1] and log_callback:
                last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                log_callback(f"Failed to deep optimize gif: <span color='red'>{last_error_line}</span>", "error")
                return data

            if os.path.exists(out_path):
                with open(out_path, "rb") as f:
                    optimized = f.read()
                if len(optimized) < len(data) and return_code in [0, 1]:
                    return optimized

            return data

        # Only TIFF supported
        elif ext in [".tif", ".tiff"]:
            tiffcp_result = tool_manager.load_tool("tiffcp")
            tiff2bw_result = tool_manager.load_tool("tiff2bw")
            tiff2rgba_result = tool_manager.load_tool("tiff2rgba")

            tiffcp, _, dll_error = (tiffcp_result['tool'], None, tiffcp_result['error'])
            if not dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            tiff2bw, _, dll_error = (tiff2bw_result['tool'], None, tiff2bw_result['error'])
            if not dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            tiff2rgba, _, dll_error = (tiff2rgba_result['tool'], None, tiff2rgba_result['error'])
            if not dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            intermediate_path = tmp_path + ".mid"
            out_path = tmp_path + ".out"
            convert_mode = "bw" if is_tiff_bw(data) else "rgba"

            try:
                # Step 1: optional color / bit depth reduction
                if convert_mode == "bw" and tiff2bw:
                    process = subprocess.Popen([tiff2bw, tmp_path, intermediate_path],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                    _, stderr = process.communicate()
                    return_code = process.returncode

                    if return_code not in [0, 1] and log_callback:
                        last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                        log_callback(f"Failed to deep optimize tiff: <span color='red'>{last_error_line}</span>", "error")
                        return data
                elif convert_mode == "rgba" and tiff2rgba:
                    process = subprocess.Popen([tiff2rgba, tmp_path, intermediate_path],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                    _, stderr = process.communicate()
                    return_code = process.returncode

                    if return_code not in [0, 1] and log_callback:
                        last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                        log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                        return data
                else:
                    intermediate_path = tmp_path 

                # Step 2: compression
                cmd = [tiffcp, "-c", "jpeg", intermediate_path, out_path]
                process = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

                _, stderr = process.communicate()
                return_code = process.returncode

                if return_code not in [0, 1] and log_callback:
                    last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                    log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                    return data

                # Step 3: read output
                if os.path.exists(out_path):
                    with open(out_path, "rb") as f:
                        optimized = f.read()
                    if len(optimized) < len(data) and return_code in [0, 1]:
                        return optimized

                return data
            finally:
                for f in [tmp_path, intermediate_path, out_path]:
                    if f and os.path.exists(f):
                        os.remove(f)

        # Only WEBP supported
        elif ext == ".webp":
            result = tool_manager.load_tool("cwebp")
            tool_path, _, dll_error = (result['tool'], None, result['error'])

            if dll_error and log_callback:
                log_callback(dll_error, 'error')
                return data

            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            out_path = tmp_path + ".out"

            cmd = [tool_path, "-q", str(profile.get("webp_quality", 75)), tmp_path, "-o", out_path]

            process = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)

            _, stderr = process.communicate()
            return_code = process.returncode

            if return_code not in [0, 1] and log_callback:
                last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
                log_callback(f"Failed to deep optimize image: <span color='red'>{last_error_line}</span>", "error")
                return data

            if os.path.exists(out_path) and return_code in [0, 1]:
                with open(out_path, "rb") as f:
                    optimized = f.read()
                if len(optimized) < len(data) and return_code in [0, 1]:
                    return optimized
        return data
    finally:
        _cleanup_tmp([tmp_path, out_path])

def _compress_svg(data: bytes, svg_name: str, tool_manager: ToolManager, log_callback=None) -> bytes:
    """
    Optimize SVGs using SVGO v4+.
    Uses aggressive optimization for static SVGs, safe optimization for animated SVGs.
    """
    try:
        # Detect animated SVG
        animated = is_animated_svg(data)
        result = tool_manager.load_tool("svgo", "svgo.config.animated.js" if animated else "svgo.config.static.js")
        svgo, config, dll_error = (result['tool'], result['config'], result['error'])

        if dll_error and log_callback:
            log_callback(dll_error, "error")
            return data

        # Use short temp path on Windows to avoid path issues
        temp_dir = tempfile.gettempdir()
        with tempfile.NamedTemporaryFile(delete=False, suffix=".svg", dir=temp_dir) as tmp:
            tmp.write(data)
            tmp_path = tmp.name

        out_path = tmp_path + ".out"
        process = None

        # Run SVGO with the selected config file
        cmd = [svgo, tmp_path, "-o", out_path, "--config", config]

        process = subprocess.Popen(
            cmd,
            text=True,
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )

        _, stderr = process.communicate()
        return_code = process.returncode

        if return_code not in [0, 1] and log_callback:
            last_error_line = stderr.strip().splitlines()[-1] if stderr else "Unknown error"
            log_callback(f"Failed to optimize SVG: <span color='red'>{last_error_line}</span>", "error")
            return data

        if os.path.exists(out_path):
            with open(out_path, "rb") as f:
                optimized = f.read()
            if len(optimized) < len(data):
                return optimized

        return data
    except Exception as e:
        if log_callback:
            last_error_line = str(e)

            if process is not None:
                last_error_line = stderr.strip().splitlines()[-1] if stderr else str(e)

            log_callback(
                f"Failed to optimize SVG {svg_name}: <span color='red'>{last_error_line}</span>",
                "error"
            )
        return data
    finally:
        _cleanup_tmp([tmp_path, out_path])

def _run_ffmpeg_on_bytes(data: bytes, ext: str, media_name: str, is_video: bool, profile: Dict[str, object], tool_manager: ToolManager, log_callback=None) -> bytes:
    """ 
    Compress given video/audio bytes based on profile settings

    Args:
        data (bytes): The bytes of the target audio/video
        ext (str): Extension of the byte (.mp4, .aac, .mp3, etc.)
        media_name (str): Filename of the audio/video
        is_video (bool): Whether the given bytes is a video or an audio
        profile (Dict[str, object]): Profile settings
        log_callback (Callable, optional): Callback for log. Defaults to None.
        process_holder (thread, optional): Process holder. Defaults to None.

    Returns:
        bytes: The compressed audio/video bytes
    """

    try:
        ffmpeg_result = tool_manager.load_tool('ffmpeg')
        ffprobe_result = tool_manager.load_tool('ffprobe')

        ffmpeg, _, dll_error = (ffmpeg_result['tool'], None, ffmpeg_result['error'])
        if dll_error and log_callback:
            log_callback(f"{dll_error}, this {'video' if is_video else 'audio'} will be left as-is...", "error")
            return data

        ffprobe, _, dll_error = (ffprobe_result['tool'], None, ffprobe_result['error'])
        if dll_error and log_callback:
            log_callback(f"{dll_error}, this {'video' if is_video else 'audio'} will be left as-is...", "error")
            return data

        suffix = ext if ext.startswith('.') else f'.{ext}'
        listener_thread = None

        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as src:
            src.write(data)
            src_path = src.name

        process = None
        dst = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        dst_path = dst.name
        dst.close()

         # Get total duration first
        total_duration = get_media_duration(ffprobe, src_path)

        if is_video:
            # Force H.264 video compression (powerpoint does not support newer codecs like H.265/HEVC or AV1)
            cmd = [
                ffmpeg, "-y", "-i", src_path,
                "-c:v", "libx264",
                "-preset", str(profile["ffmpeg_preset"]),   # speed vs compression
                "-crf", str(profile["crf"]),                # quality control
                "-c:a", "aac", "-b:a", f"{int(profile['audio_kbps'])}k",
                "-movflags", "+faststart",                  # allows progressive playback
                "-progress", "pipe:1",                      # progress info to stdout
                "-map_metadata", "-1",                      # strip all metadata
                "-profile:v", "high",
                "-level", "4.1",
                "-nostats",
                dst_path,
            ]
        else:
            # Audio only
            cmd = [
                ffmpeg, "-y", "-i", src_path,
                "-c:a", "aac", 
                "-b:a", f"{int(profile['audio_kbps'])}k",
                "-ar", "44100",                         # ensure standard sample rate (44.1kHz), helps compatibility
                "-ac", "2",                             # force stereo
                "-progress", "pipe:1",                  # progress info to stdout
                "-map_metadata", "-1",                  # strip all metadata
                "-nostats",
                dst_path,
            ]

        # Run ffmpeg and capture logs
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            text = True,
            bufsize=1
        )

        def parse_progress():
            prev_percent = -1

            for line in iter(process.stdout.readline, ''):
                if line.startswith("out_time_ms"):
                    value = line.split("=")[1].strip()
                    ms = int(value) if value.isdigit() else 0

                    seconds = ms / 1_000_000
                    percent = min(100, int((seconds / total_duration) * 100))

                    if percent != prev_percent and percent <= 100:
                        prev_percent = percent
                        log_callback(f"Compressing { 'video' if is_video else 'audio'} {media_name}: {percent}% finished...", "info")

        listener_thread = threading.Thread(target=parse_progress, daemon=True)
        listener_thread.start()

        process.wait()
        listener_thread.join(timeout=1)

        with open(dst_path, "rb") as f:
            out = f.read()

        return out
    except Exception as e:
        if log_callback:
            log_callback(f"Error occurred while compressing {'video' if is_video else 'audio'} {media_name}: {str(e)}", "error")
        return data
    finally:
        _cleanup_tmp([src_path, dst_path])
        
def _cleanup_tmp(target_paths):
    for path in target_paths:
        if os.path.exists(path):
            try: os.remove(path)
            except Exception: pass

def compress_pptx(input_path, output_path, quality, tool_manager: ToolManager, log_callback=None, progress_callback=None, toast_callback=None) -> bool:
    app_dir = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local" / "share") / APP_NAME
    tmp_dir = app_dir / "temp"

    # Make sure temp dir exists
    tmp_dir.mkdir(parents=True, exist_ok=True)
    
    # Clean up stale *.tmp files from previous compressions (if there are any left-over *.tmp files)
    for stale_tmp_file in tmp_dir.glob("*.tmp"):
        stale_tmp_file.unlink(missing_ok=True)

    tmp_out = tmp_dir / (Path(output_path).name + ".tmp")

    try:
        log_callback(f"Compressing {os.path.basename(input_path)}...", "info")
        profile = _get_quality_profile(quality)

        with zipfile.ZipFile(input_path, 'r') as src_zip:
            items = src_zip.infolist()
            total = max(1, len(items))

            with zipfile.ZipFile(tmp_out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=profile['zip_compress_level']) as dst_zip:
                for idx, info in enumerate(items):
                    lower = info.filename.lower()
                    data = src_zip.read(info.filename)
                    compressed_data = data

                    try:
                        old_size = info.file_size
                        old_size_hr = human_readable_size(old_size)

                        # Image files
                        if lower.endswith(IMAGE_EXTS):
                            log_callback(f"Compressing {info.filename}...", "info")

                            if lower.endswith(".svg"):
                                compressed_data = _compress_svg(data, info.filename, tool_manager, log_callback)

                                new_size = len(compressed_data)
                                if (new_size < old_size):
                                    new_size_hr = human_readable_size(new_size)
                                    log_callback(f"Compressed svg image: {info.filename} <span style='color:#22c55e; font-weight: bold;'>({old_size_hr} → {new_size_hr})</span>", "success")
                                else:
                                    log_callback(f"SVG image: {info.filename} is already compressed", "success")
                            else:
                                compressed_data = _compress_raster_image(data, os.path.splitext(lower)[1], profile, log_callback)

                                if quality == "highest":
                                    compressed_data = _deep_optimize_raster_image(compressed_data, os.path.splitext(lower)[1], tool_manager, log_callback)

                                new_size = len(compressed_data)
                                if (new_size < old_size):
                                    new_size_hr = human_readable_size(new_size)
                                    log_callback(f"Compressed image: {info.filename} <span style='color:#22c55e; font-weight: bold;'>({old_size_hr} → {new_size_hr})</span>", "success")
                                else:
                                    log_callback(f"Image: {info.filename} is already compressed", "success")

                        # Video files
                        elif lower.endswith(VIDEO_EXTS):
                            log_callback(f"Compressing {info.filename}...", "info")
                            compressed_data = _run_ffmpeg_on_bytes(data, os.path.splitext(lower)[1], info.filename, is_video=True, profile=profile, log_callback=log_callback, tool_manager=tool_manager)
                            
                            new_size = len(compressed_data)
                            if (new_size < old_size):
                                new_size_hr = human_readable_size(new_size)
                                log_callback(f"Compressed video: {info.filename} <span style='color:#22c55e; font-weight: bold;'>({old_size_hr} → {new_size_hr})</span>", "success")
                            else:
                                log_callback(f"Video: {info.filename} is already compressed", "success")

                        # Audio files
                        elif lower.endswith(AUDIO_EXTS):
                            log_callback(f"Compressing {info.filename}...", "info")
                            compressed_data = _run_ffmpeg_on_bytes(data, os.path.splitext(lower)[1], info.filename, is_video=False, profile=profile, log_callback=log_callback, tool_manager=tool_manager)

                            new_size = len(compressed_data)
                            if (new_size < old_size):
                                new_size_hr = human_readable_size(new_size)
                                log_callback(f"Compressed audio: {info.filename} <span style='color:#22c55e; font-weight: bold;'>({old_size_hr} → {new_size_hr})</span>", "success")
                            else:
                                log_callback(f"Audio: {info.filename} is already compressed", "success")

                        else:
                            log_callback(f"Preserved file: {info.filename}...", "info")
                            
                    except Exception as e:
                        if log_callback:
                            log_callback(f"Failed to process {info.filename}: {e}", "error")

                    dst_zip.writestr(info.filename, compressed_data)

                    if progress_callback:
                        progress_callback(int((idx + 1) / total * 99))

        if os.path.exists(output_path):
            if log_callback:
                log_callback(f"Cleaning up temporary files...", "info")
            os.remove(output_path)
            
        shutil.move(tmp_out, output_path)

        if log_callback:
            final_size = os.path.getsize(output_path)
            log_callback(f"Compression done, new size: <span style='color:#22c55e; font-weight: bold;'>{human_readable_size(final_size)}</span>", "success")
        
        if progress_callback:
            progress_callback(100)

        return True
    except Exception as e:
        if log_callback:
            log_callback(f"Compression failed: <span style='color:#ef4444;'>{str(e)}</span>", "error")

        if toast_callback:
            toast_callback("Compression Failed", f"Cause: {str(e)}", 'error', 5000)

        return False
    finally:
        # Post-cleanup process
        _cleanup_tmp([tmp_out])