# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Deterministic Ultra-HD Mermaid Video & GIF Generator.
Integrates Playwright Chromium headless virtual-clock frame capture
with asynchronous hardware-accelerated FFmpeg streaming pipelines.
"""
from __future__ import annotations

import asyncio
import io
import json
import logging
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from playwright.async_api import async_playwright, Browser, Page

from inkpress.converter import secure_route_interceptor
from inkpress.mermaid import INKPRESS_MERMAID_THEMES

logger = logging.getLogger("inkpress.video")

RESOLUTION_PRESETS: Dict[str, Dict[str, Tuple[int, int]]] = {
    "16:9": {
        "4k": (3840, 2160),
        "1080p": (1920, 1080),
        "720p": (1280, 720),
    },
    "9:16": {
        "4k": (2160, 3840),
        "1080p": (1080, 1920),
        "720p": (720, 1280),
    },
    "1:1": {
        "4k": (2160, 2160),
        "1080p": (1080, 1080),
        "720p": (720, 720),
    },
    "4:3": {
        "4k": (2880, 2160),
        "1080p": (1440, 1080),
        "720p": (960, 720),
    },
}


@dataclass
class VideoConfig:
    diagram: str
    direction: str = "left-to-right"  # left-to-right, right-to-left, top-to-bottom, bottom-to-top, ken_burns, node_walkthrough, radial, topological
    speed: float = 1.0
    fps: int = 60
    quality: str = "4k"  # 4k, 1080p, 720p
    aspect: str = "16:9"  # 16:9, 9:16, 1:1, 4:3
    format: str = "mp4"  # mp4, gif, webm
    theme: str = "oled_pitch_black"
    duration: Optional[float] = None
    hold_seconds: float = 2.0
    background: str = "void"
    custom_width: Optional[int] = None
    custom_height: Optional[int] = None
    codec: str = "auto"  # auto, nvenc, libx264, videotoolbox, qsv, vp9

    def canvas_background(self) -> str:
        presets = {
            "void": "#050508",
            "slate": "#0f172a",
            "sunset": "#2b1055",
            "aurora": "#0c0c0c",
            "paper": "#f8fafc",
        }
        value = (self.background or "void").strip()
        if value.startswith("#") and len(value) in (4, 7):
            return value
        return presets.get(value.lower(), "#050508")

    @property
    def resolution(self) -> Tuple[int, int]:
        if self.custom_width and self.custom_height:
            return (self.custom_width, self.custom_height)
        preset_aspect = RESOLUTION_PRESETS.get(self.aspect, RESOLUTION_PRESETS["16:9"])
        return preset_aspect.get(self.quality.lower(), preset_aspect["1080p"])

    @property
    def target_fps(self) -> int:
        if self.format == "gif":
            return min(self.fps, 30)
        return self.fps


def find_ffmpeg() -> str:
    """Locate FFmpeg binary on system PATH or fallback directories."""
    resolved = shutil.which("ffmpeg")
    if resolved:
        return resolved
    windows_candidates = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
    ]
    for cand in windows_candidates:
        if Path(cand).exists():
            return cand
    raise RuntimeError(
        "FFmpeg executable not found. Please ensure FFmpeg is installed and added to system PATH."
    )


class FFmpegEncoderProbe:
    """Detects available hardware and software video encoders."""

    _cached_encoders: Optional[List[str]] = None

    @classmethod
    def get_supported_encoders(cls) -> List[str]:
        if cls._cached_encoders is not None:
            return cls._cached_encoders
        ffmpeg_bin = find_ffmpeg()
        try:
            res = subprocess.run(
                [ffmpeg_bin, "-encoders"],
                capture_output=True,
                text=True,
                check=False,
            )
            stdout = res.stdout
            encoders = []
            if "h264_nvenc" in stdout:
                encoders.append("h264_nvenc")
            if "hevc_nvenc" in stdout:
                encoders.append("hevc_nvenc")
            if "h264_videotoolbox" in stdout:
                encoders.append("h264_videotoolbox")
            if "h264_qsv" in stdout:
                encoders.append("h264_qsv")
            if "libx264" in stdout:
                encoders.append("libx264")
            if "libvpx-vp9" in stdout:
                encoders.append("libvpx-vp9")
            cls._cached_encoders = encoders
            return encoders
        except Exception as err:
            logger.warning(f"Could not query FFmpeg encoders: {err}")
            cls._cached_encoders = ["libx264"]
            return cls._cached_encoders


def build_ffmpeg_command(
    config: VideoConfig,
    width: int,
    height: int,
    output_path: Optional[Path] = None,
) -> Tuple[List[str], str]:
    """Constructs the optimized FFmpeg command line arguments and chosen encoder."""
    ffmpeg_bin = find_ffmpeg()
    fps = config.target_fps
    theme_info = INKPRESS_MERMAID_THEMES.get(config.theme, INKPRESS_MERMAID_THEMES["oled_pitch_black"])
    bg_hex = theme_info["bg"].replace("#", "0x")

    cmd = [
        ffmpeg_bin,
        "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", str(fps),
        "-i", "-",
    ]

    out_fmt = config.format.lower()
    target_dest = str(output_path) if output_path else "-"

    if out_fmt == "gif":
        filter_str = (
            f"[0:v] scale=w={width}:h={height}:force_original_aspect_ratio=decrease:flags=lanczos+accurate_rnd,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},"
            f"split [s0][s1];"
            f"[s0] palettegen=max_colors=256:stats_mode=full:reserve_transparent=0 [p];"
            f"[s1][p] paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
        )
        cmd.extend([
            "-filter_complex", filter_str,
            "-f", "gif",
            target_dest,
        ])
        return cmd, "gif_palette"

    video_filter = (
        f"scale=w={width}:h={height}:force_original_aspect_ratio=decrease:flags=lanczos+accurate_rnd,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={bg_hex},"
        f"format=yuv420p"
    )
    cmd.extend(["-vf", video_filter])

    encoders = FFmpegEncoderProbe.get_supported_encoders()
    chosen_codec = config.codec.lower()

    if out_fmt == "webm":
        cmd.extend([
            "-c:v", "libvpx-vp9",
            "-crf", "20",
            "-b:v", "0",
            "-f", "webm",
            target_dest,
        ])
        return cmd, "libvpx-vp9"

    # Default MP4 (H.264)
    if chosen_codec in ("auto", "nvenc") and "h264_nvenc" in encoders:
        cmd.extend([
            "-c:v", "h264_nvenc",
            "-preset", "p7",
            "-tune", "hq",
            "-cq", "18",
            "-profile:v", "high",
            "-level", "5.1",
            "-color_range", "1",
            "-colorspace", "bt709",
            "-color_primaries", "bt709",
            "-color_trc", "bt709",
            "-movflags", "+faststart",
            "-f", "mp4",
            target_dest,
        ])
        return cmd, "h264_nvenc"

    if chosen_codec in ("auto", "videotoolbox") and "h264_videotoolbox" in encoders:
        cmd.extend([
            "-c:v", "h264_videotoolbox",
            "-b:v", "18M",
            "-profile:v", "high",
            "-color_range", "1",
            "-colorspace", "bt709",
            "-color_primaries", "bt709",
            "-color_trc", "bt709",
            "-movflags", "+faststart",
            "-f", "mp4",
            target_dest,
        ])
        return cmd, "h264_videotoolbox"

    if chosen_codec in ("auto", "qsv") and "h264_qsv" in encoders:
        cmd.extend([
            "-c:v", "h264_qsv",
            "-global_quality", "18",
            "-profile:v", "high",
            "-movflags", "+faststart",
            "-f", "mp4",
            target_dest,
        ])
        return cmd, "h264_qsv"

    # CPU libx264 Fallback
    cmd.extend([
        "-c:v", "libx264",
        "-preset", "slow",
        "-crf", "18",
        "-profile:v", "high",
        "-level", "5.1",
        "-color_range", "1",
        "-colorspace", "bt709",
        "-color_primaries", "bt709",
        "-color_trc", "bt709",
        "-movflags", "+faststart",
        "-f", "mp4",
        target_dest,
    ])
    return cmd, "libx264"


def build_animation_html(config: VideoConfig) -> str:
    """Generates the HTML/JS deterministic animation harness."""
    theme_info = INKPRESS_MERMAID_THEMES.get(config.theme, INKPRESS_MERMAID_THEMES["oled_pitch_black"])
    escaped_diagram = json.dumps(config.diagram)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: {config.canvas_background()};
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  #viewport-wrapper {{
    position: relative;
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 48px;
  }}
  #diagram-container {{
    display: inline-block;
    position: relative;
    max-width: 92%;
    max-height: 92%;
  }}
  #diagram-container svg {{
    display: block;
    width: 100%;
    height: auto;
    overflow: visible;
  }}
</style>
</head>
<body>
<div id="viewport-wrapper">
  <div id="diagram-container" class="mermaid"></div>
</div>

<script>
window.__inkpressReady = false;
window.__inkpressError = "";
window.__elementsTimeline = [];
window.__svgMetrics = null;

const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
const easeInOutCubic = (t) => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const easeInOutQuint = (t) => t < 0.5 ? 16 * Math.pow(t, 5) : 1 - Math.pow(-2 * t + 2, 5) / 2;
const clamp = (val, min, max) => Math.min(Math.max(val, min), max);

(async () => {{
  const container = document.getElementById("diagram-container");
  container.textContent = {escaped_diagram};

  try {{
    mermaid.initialize({{
      startOnLoad: false,
      securityLevel: "strict",
      theme: "{theme_info['mermaid_theme']}",
      themeVariables: {json.dumps(theme_info.get('themeVariables', {{}}))}
    }});

    await mermaid.run({{ nodes: [container] }});

    const svg = container.querySelector("svg");
    if (!svg) throw new Error("SVG element was not rendered by Mermaid");

    const nodes = Array.from(svg.querySelectorAll(".node, .cluster, .subgraph"));
    const edgePaths = Array.from(svg.querySelectorAll(".edgePath path.path, .edge-thickness-normal, .flowchart-link"));
    const edgeLabels = Array.from(svg.querySelectorAll(".edgeLabel"));

    const svgBBox = svg.getBoundingClientRect();
    const centerX = svgBBox.left + svgBBox.width / 2;
    const centerY = svgBBox.top + svgBBox.height / 2;

    const pathItems = edgePaths.map((p) => {{
      let length = 100;
      try {{ length = p.getTotalLength() || 100; }} catch (e) {{}}
      p.style.strokeDasharray = `${{length}} ${{length}}`;
      p.style.strokeDashoffset = `${{length}}`;
      p.style.transition = "none";
      const bbox = p.getBoundingClientRect();
      return {{
        el: p,
        type: "edge",
        length: length,
        x: bbox.left,
        y: bbox.top,
        dist: Math.hypot(bbox.left - centerX, bbox.top - centerY)
      }};
    }});

    const nodeItems = nodes.map((n) => {{
      n.style.opacity = "0";
      n.style.transformOrigin = "center center";
      n.style.transition = "none";
      const bbox = n.getBoundingClientRect();
      return {{
        el: n,
        type: "node",
        x: bbox.left,
        y: bbox.top,
        dist: Math.hypot(bbox.left - centerX, bbox.top - centerY)
      }};
    }});

    const direction = "{config.direction}".toLowerCase();
    const sortFn = (a, b) => {{
      if (direction === "top-to-bottom" || direction === "pan_tb") return a.y - b.y;
      if (direction === "bottom-to-top" || direction === "pan_bt") return b.y - a.y;
      if (direction === "right-to-left" || direction === "pan_rl") return b.x - a.x;
      if (direction === "radial") return a.dist - b.dist;
      return a.x - b.x; // Default: left-to-right / pan_lr
    }};

    nodeItems.sort(sortFn);
    pathItems.sort(sortFn);

    const totalCount = nodeItems.length + pathItems.length;
    let rank = 0;

    const timeline = [];
    nodeItems.forEach((item) => {{
      const start = (rank / Math.max(totalCount, 1)) * 0.75;
      const duration = 0.20;
      timeline.push({{ ...item, start, end: start + duration }});
      rank++;
    }});

    pathItems.forEach((item) => {{
      const start = (rank / Math.max(totalCount, 1)) * 0.75;
      const duration = 0.22;
      timeline.push({{ ...item, start, end: start + duration }});
      rank++;
    }});

    edgeLabels.forEach((el) => {{ el.style.opacity = "0"; }});

    window.__elementsTimeline = timeline;
    window.__edgeLabels = edgeLabels;
    window.__totalNodes = nodeItems.length;
    window.__svgMetrics = {{ width: svgBBox.width, height: svgBBox.height }};

    window.__seekFrame(0.0);
    window.__inkpressReady = true;
  }} catch (err) {{
    window.__inkpressError = String(err);
    window.__inkpressReady = true;
  }}
}})();

window.__seekFrame = function(progress) {{
  const timeline = window.__elementsTimeline || [];
  const edgeLabels = window.__edgeLabels || [];
  const container = document.getElementById("diagram-container");

  // 1. Progressive Node & Edge Reveal
  timeline.forEach((item) => {{
    const localT = clamp((progress - item.start) / (item.end - item.start), 0.0, 1.0);
    const eased = easeOutCubic(localT);

    if (item.type === "node") {{
      item.el.style.opacity = eased.toString();
      const scale = 0.8 + (0.2 * eased);
      item.el.style.transform = `scale(${{scale}})`;
    }} else if (item.type === "edge") {{
      const offset = item.length * (1 - eased);
      item.el.style.strokeDashoffset = offset.toString();
    }}
  }});

  edgeLabels.forEach((lbl) => {{
    const labelProgress = clamp((progress - 0.35) / 0.45, 0.0, 1.0);
    lbl.style.opacity = easeOutCubic(labelProgress).toString();
  }});

  // 2. Cinematic Camera Pan & Zoom Trajectory
  if (container) {{
    const dir = "{config.direction}".toLowerCase();
    const travelT = clamp((progress - 0.07) / 0.70, 0.0, 1.0);
    const smoothT = easeInOutQuint(travelT);

    let camZoom = 1.0;
    let camPanX = 0;
    let camPanY = 0;

    if (dir === "ken_burns" || dir === "cinematic") {{
      camZoom = 1.55 - 0.55 * easeInOutCubic(progress);
      camPanX = (1 - smoothT) * 140;
      camPanY = (1 - smoothT) * 70;
    }} else if (dir === "pan_lr" || dir === "left-to-right") {{
      camZoom = 1.32 - 0.32 * easeOutCubic(progress);
      camPanX = (1 - smoothT) * 220 - 40;
    }} else if (dir === "pan_rl" || dir === "right-to-left") {{
      camZoom = 1.32 - 0.32 * easeOutCubic(progress);
      camPanX = (smoothT - 1) * 220 + 40;
    }} else if (dir === "pan_tb" || dir === "top-to-bottom") {{
      camZoom = 1.32 - 0.32 * easeOutCubic(progress);
      camPanY = (1 - smoothT) * 160 - 30;
    }} else if (dir === "pan_bt" || dir === "bottom-to-top") {{
      camZoom = 1.32 - 0.32 * easeOutCubic(progress);
      camPanY = (smoothT - 1) * 160 + 30;
    }} else if (dir === "node_walkthrough") {{
      const angle = progress * Math.PI * 2;
      const settle = clamp((progress - 0.78) / 0.22, 0, 1);
      camZoom = 1.38 - 0.38 * easeInOutCubic(settle);
      camPanX = Math.cos(angle) * 90 * (1 - settle);
      camPanY = Math.sin(angle) * 70 * (1 - settle);
    }}

    container.style.transform = `translate(${{camPanX}}px, ${{camPanY}}px) scale(${{camZoom}})`;
    container.style.transformOrigin = "center center";
  }}
}};
</script>
</body>
</html>"""


class MermaidVideoRenderer:
    """Renders Mermaid diagram to Ultra-HD video or GIF frame-by-frame deterministically."""

    def __init__(self, config: VideoConfig) -> None:
        self.config = config

    async def render_to_file(
        self,
        output_path: Path,
        progress_callback: Optional[Callable[[float], None]] = None,
    ) -> Path:
        """Executes the Playwright + FFmpeg streaming pipeline to a destination file."""
        output_path = output_path.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        width, height = self.config.resolution
        fps = self.config.target_fps

        base_anim_duration = self.config.duration or max(4.0, 3.5 / self.config.speed)
        hold_duration = self.config.hold_seconds
        total_duration = base_anim_duration + hold_duration
        total_frames = int(math.ceil(total_duration * fps))

        html_content = build_animation_html(self.config)
        ffmpeg_cmd, encoder_used = build_ffmpeg_command(self.config, width, height, output_path)

        logger.info(
            f"Starting render: {width}x{height} @ {fps}fps ({total_frames} frames) "
            f"using encoder '{encoder_used}' -> {output_path.name}"
        )

        ffmpeg_proc = await asyncio.create_subprocess_exec(
            *ffmpeg_cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        async with async_playwright() as p:
            dsf = 2.0 if self.config.quality == "4k" and width <= 3840 else 1.0
            vp_w = int(width / dsf)
            vp_h = int(height / dsf)

            browser: Browser = await p.chromium.launch(
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--force-color-profile=srgb",
                ]
            )
            context = await browser.new_context(
                viewport={"width": vp_w, "height": vp_h},
                device_scale_factor=dsf,
            )
            page: Page = await context.new_page()
            await page.route("**/*", secure_route_interceptor)
            await page.set_content(html_content, wait_until="networkidle", timeout=30000)

            await page.wait_for_function("window.__inkpressReady === true", timeout=25000)
            err = await page.evaluate("window.__inkpressError || ''")
            if err:
                await context.close()
                await browser.close()
                if ffmpeg_proc.stdin:
                    ffmpeg_proc.stdin.close()
                await ffmpeg_proc.wait()
                raise RuntimeError(f"Mermaid rendering error: {err}")

            try:
                for frame_idx in range(total_frames):
                    current_time = frame_idx / fps
                    if current_time <= base_anim_duration:
                        anim_progress = current_time / base_anim_duration
                    else:
                        anim_progress = 1.0

                    await page.evaluate(f"window.__seekFrame({anim_progress})")
                    frame_bytes = await page.screenshot(type="png", omit_background=False)

                    if ffmpeg_proc.stdin:
                        ffmpeg_proc.stdin.write(frame_bytes)
                        await ffmpeg_proc.stdin.drain()

                    if progress_callback and frame_idx % 10 == 0:
                        progress_callback((frame_idx + 1) / total_frames)

            finally:
                await context.close()
                await browser.close()
                if ffmpeg_proc.stdin:
                    ffmpeg_proc.stdin.close()

        stdout, stderr = await ffmpeg_proc.communicate()
        if ffmpeg_proc.returncode != 0:
            err_msg = stderr.decode("utf-8", errors="ignore")
            raise RuntimeError(f"FFmpeg encoding failed with code {ffmpeg_proc.returncode}: {err_msg}")

        if progress_callback:
            progress_callback(1.0)

        logger.info(f"Render complete: {output_path} ({output_path.stat().st_size} bytes)")
        return output_path

    async def render_to_bytes(
        self,
        progress_callback: Optional[Callable[[float], None]] = None,
    ) -> bytes:
        """Renders video directly to in-memory bytes."""
        ext = f".{self.config.format.lower()}"
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            await self.render_to_file(tmp_path, progress_callback=progress_callback)
            return tmp_path.read_bytes()
        finally:
            if tmp_path.exists():
                tmp_path.unlink()
