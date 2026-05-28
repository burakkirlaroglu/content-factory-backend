# apps/short/services/short_video_service.py

import subprocess
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageDraw, ImageFont

from apps.media.services.media_asset_path_service import MediaAssetPathService
from apps.media.services.media_temp_path_service import MediaTempPathService
from apps.settings.registry import AppSettingKeys
from apps.settings.services import AppSettingService


class ShortVideoService:
    WIDTH = 1080
    HEIGHT = 1920
    FPS = 30

    BACKGROUND_TOP = (120, 10, 20)
    BACKGROUND_BOTTOM = (12, 8, 8)

    CARD = (45, 10, 14)
    CARD_BORDER = (255, 196, 0)

    TEXT = (255, 248, 220)
    MUTED = (255, 210, 120)
    ACCENT = (255, 204, 0)
    ACCENT_2 = (255, 70, 40)

    PROGRESS_BG = (60, 20, 25)

    @classmethod
    def render(cls, short) -> dict:
        output_dir = cls._get_output_dir(short)
        frames_dir = output_dir / "frames"

        output_dir.mkdir(parents=True, exist_ok=True)
        frames_dir.mkdir(parents=True, exist_ok=True)

        audio_path = MediaTempPathService.short_audio_path(short.id)
        video_path = MediaTempPathService.short_video_path(short.id)
        concat_path = output_dir / "concat.txt"

        for path in [audio_path, video_path, concat_path]:
            if path.exists() and path.is_file():
                path.unlink()

        duration_seconds = cls._resolve_duration_seconds(short)

        music_path = cls._resolve_background_music_path()
        music_volume = cls._resolve_background_music_volume()

        cls._generate_background_music_audio(
            music_path=music_path,
            audio_path=audio_path,
            duration_seconds=duration_seconds,
            volume=music_volume,
        )

        frame_paths: list[tuple[Path, int]] = []

        for segment in short.segments or []:
            frame_path = frames_dir / f"segment_{int(segment['index']):03d}.png"

            cls._render_segment_image(
                segment=segment,
                frame_path=frame_path,
                short=short,
                duration_seconds=duration_seconds,
            )

            frame_paths.append(
                (
                    frame_path.resolve(),
                    int(segment["duration"]),
                )
            )

        if not frame_paths:
            raise ValueError("Short has no segments to render.")

        cls._write_concat_file(
            concat_path=concat_path,
            frame_paths=frame_paths,
        )

        cls._render_video(
            concat_path=concat_path,
            audio_path=audio_path,
            video_path=video_path,
        )

        return {
            "audio_path": str(audio_path.resolve()),
            "video_path": str(video_path.resolve()),
        }

    @classmethod
    def _resolve_duration_seconds(cls, short) -> int:
        value = getattr(short, "duration_seconds", None)

        if value is None:
            value = getattr(settings, "SHORTS_DEFAULT_DURATION_SECONDS", 20)

        try:
            value = int(value)
        except (TypeError, ValueError):
            value = 20

        return max(10, min(value, 60))

    @classmethod
    def _resolve_background_music_path(cls) -> Path:
        raw_path = AppSettingService.get_value(
            AppSettingKeys.SHORTS_BACKGROUND_MUSIC_PATH
        )

        if raw_path:
            music_path = Path(str(raw_path))
        else:
            music_path = MediaAssetPathService.get_background_music_path()

        if not music_path.is_absolute():
            music_path = Path(settings.BASE_DIR) / music_path

        music_path = music_path.resolve()

        if not music_path.exists():
            raise FileNotFoundError(f"Background music file not found: {music_path}")

        if not music_path.is_file():
            raise FileNotFoundError(f"Background music path is not a file: {music_path}")

        return music_path

    @classmethod
    def _resolve_background_music_volume(cls) -> float:
        raw_volume = AppSettingService.get_value(
            AppSettingKeys.SHORTS_BACKGROUND_MUSIC_VOLUME
        )

        try:
            volume = float(raw_volume)
        except (TypeError, ValueError):
            volume = 0.18

        return max(0.0, min(volume, 1.0))

    @classmethod
    def _get_output_dir(cls, short) -> Path:
        return MediaTempPathService.get_short_workdir(short.id) / "render"

    @classmethod
    def _generate_background_music_audio(
        cls,
        music_path: Path,
        audio_path: Path,
        duration_seconds: int,
        volume: float,
    ):
        audio_path = audio_path.resolve()
        audio_path.parent.mkdir(parents=True, exist_ok=True)

        fade_in_duration = min(1.0, duration_seconds * 0.08)
        fade_out_duration = min(1.5, duration_seconds * 0.12)
        fade_out_start = max(duration_seconds - fade_out_duration, 0)

        audio_filter = (
            f"volume={volume},"
            f"afade=t=in:st=0:d={fade_in_duration},"
            f"afade=t=out:st={fade_out_start}:d={fade_out_duration}"
        )

        command = [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(music_path.resolve()),
            "-t",
            str(duration_seconds),
            "-af",
            audio_filter,
            "-ac",
            "2",
            "-ar",
            "44100",
            str(audio_path),
        ]

        cls._run(command)

    @classmethod
    def _render_segment_image(
        cls,
        segment: dict,
        frame_path: Path,
        short,
        duration_seconds: int,
    ):
        image = cls._create_gradient_background()
        draw = ImageDraw.Draw(image)

        small_font = cls._font(size=36, bold=False)
        footer_font = cls._font(size=32, bold=False)

        margin_x = 70

        top_bar_y1 = 90
        top_bar_y2 = 120

        header_y = 160

        card_top = 300
        card_bottom = 1460
        card_left = margin_x
        card_right = cls.WIDTH - margin_x

        card_padding_x = 55
        card_padding_top = 70
        card_padding_bottom = 70

        title_x = card_left + card_padding_x
        title_y = card_top + card_padding_top

        body_x = title_x
        body_top = title_y + 145
        body_bottom = card_bottom - card_padding_bottom

        progress_y1 = 1540
        progress_y2 = 1565

        footer_y1 = 1625
        footer_y2 = 1685

        cls._paste_horizontal_gradient_rounded_rect(
            image=image,
            box=[margin_x, top_bar_y1, cls.WIDTH - margin_x, top_bar_y2],
            radius=20,
            left_color=cls.ACCENT,
            right_color=cls.ACCENT_2,
        )

        draw.text(
            (80, header_y),
            "DAILY SPEAKABLE PODCASTS",
            font=small_font,
            fill=cls.MUTED,
        )

        cls._draw_glow_circle(
            image=image,
            center=(920, 245),
            radius=170,
            color=(255, 204, 0),
            alpha=35,
        )
        cls._draw_glow_circle(
            image=image,
            center=(120, 1780),
            radius=220,
            color=(255, 70, 40),
            alpha=32,
        )

        draw = ImageDraw.Draw(image)

        draw.rounded_rectangle(
            [card_left, card_top, card_right, card_bottom],
            radius=54,
            fill=cls.CARD_BORDER,
        )

        draw.rounded_rectangle(
            [card_left + 5, card_top + 5, card_right - 5, card_bottom - 5],
            radius=49,
            fill=cls.CARD,
        )

        draw.rounded_rectangle(
            [card_left + 28, card_top + 28, card_right - 28, card_bottom - 28],
            radius=38,
            outline=(110, 35, 25),
            width=2,
        )

        segment_title = str(segment.get("title", "")).strip()
        segment_body = str(segment.get("body", "")).strip()

        title_area_width = card_right - card_left - (card_padding_x * 2)
        title_font, title_lines = cls._fit_text_to_box(
            text=segment_title,
            max_width=title_area_width,
            max_height=130,
            start_size=68,
            min_size=44,
            bold=True,
            max_lines=2,
        )

        title_current_y = title_y

        for line in title_lines:
            draw.text(
                (title_x, title_current_y),
                line,
                font=title_font,
                fill=cls.ACCENT,
            )
            title_current_y += cls._line_height(title_font, multiplier=1.18)

        body_area_width = card_right - card_left - (card_padding_x * 2)
        body_area_height = body_bottom - body_top

        body_font, body_lines = cls._fit_text_to_box(
            text=segment_body,
            max_width=body_area_width,
            max_height=body_area_height,
            start_size=62,
            min_size=34,
            bold=True,
            max_lines=12,
        )

        body_line_height = cls._line_height(body_font, multiplier=1.22)

        total_body_height = body_line_height * len(body_lines)
        body_y = body_top

        if total_body_height < body_area_height:
            body_y = body_top + max(
                0,
                int((body_area_height - total_body_height) / 2) - 20,
            )

        for line in body_lines:
            draw.text(
                (body_x, body_y),
                line,
                font=body_font,
                fill=cls.TEXT,
            )
            body_y += body_line_height

        start = int(segment.get("start", 0))
        end = int(segment.get("end", 0))

        progress = min(max(end / duration_seconds, 0), 1)

        bar_x1 = 80
        bar_x2 = cls.WIDTH - 80

        draw.rounded_rectangle(
            [bar_x1, progress_y1, bar_x2, progress_y2],
            radius=16,
            fill=cls.PROGRESS_BG,
        )

        progress_x2 = bar_x1 + int((bar_x2 - bar_x1) * progress)

        if progress_x2 > bar_x1:
            cls._paste_horizontal_gradient_rounded_rect(
                image=image,
                box=[bar_x1, progress_y1, progress_x2, progress_y2],
                radius=16,
                left_color=cls.ACCENT,
                right_color=cls.ACCENT_2,
            )

        draw = ImageDraw.Draw(image)

        draw.text(
            (80, footer_y1),
            "Read. Repeat. Use it today.",
            font=footer_font,
            fill=cls.MUTED,
        )

        draw.text(
            (80, footer_y2),
            f"{start}s - {end}s",
            font=footer_font,
            fill=cls.MUTED,
        )

        frame_path.parent.mkdir(parents=True, exist_ok=True)
        image.save(frame_path.resolve())

    @classmethod
    def _create_gradient_background(cls) -> Image.Image:
        image = Image.new("RGB", (cls.WIDTH, cls.HEIGHT), cls.BACKGROUND_BOTTOM)
        draw = ImageDraw.Draw(image)

        for y in range(cls.HEIGHT):
            ratio = y / cls.HEIGHT

            r = int(
                cls.BACKGROUND_TOP[0] * (1 - ratio)
                + cls.BACKGROUND_BOTTOM[0] * ratio
            )
            g = int(
                cls.BACKGROUND_TOP[1] * (1 - ratio)
                + cls.BACKGROUND_BOTTOM[1] * ratio
            )
            b = int(
                cls.BACKGROUND_TOP[2] * (1 - ratio)
                + cls.BACKGROUND_BOTTOM[2] * ratio
            )

            draw.line([(0, y), (cls.WIDTH, y)], fill=(r, g, b))

        return image

    @classmethod
    def _paste_horizontal_gradient_rounded_rect(
        cls,
        image: Image.Image,
        box: list[int],
        radius: int,
        left_color: tuple[int, int, int],
        right_color: tuple[int, int, int],
    ):
        x1, y1, x2, y2 = box
        width = max(1, x2 - x1)
        height = max(1, y2 - y1)

        gradient = Image.new("RGB", (width, height), left_color)
        gradient_draw = ImageDraw.Draw(gradient)

        for x in range(width):
            ratio = x / max(width - 1, 1)

            r = int(left_color[0] * (1 - ratio) + right_color[0] * ratio)
            g = int(left_color[1] * (1 - ratio) + right_color[1] * ratio)
            b = int(left_color[2] * (1 - ratio) + right_color[2] * ratio)

            gradient_draw.line([(x, 0), (x, height)], fill=(r, g, b))

        mask = Image.new("L", (width, height), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle(
            [0, 0, width, height],
            radius=radius,
            fill=255,
        )

        image.paste(gradient, (x1, y1), mask)

    @classmethod
    def _draw_glow_circle(
        cls,
        image: Image.Image,
        center: tuple[int, int],
        radius: int,
        color: tuple[int, int, int],
        alpha: int,
    ):
        overlay = Image.new("RGBA", (cls.WIDTH, cls.HEIGHT), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        cx, cy = center

        for current_radius in range(radius, 0, -12):
            ratio = current_radius / radius
            current_alpha = int(alpha * (1 - ratio) ** 1.5)

            overlay_draw.ellipse(
                [
                    cx - current_radius,
                    cy - current_radius,
                    cx + current_radius,
                    cy + current_radius,
                ],
                fill=(color[0], color[1], color[2], current_alpha),
            )

        combined = Image.alpha_composite(image.convert("RGBA"), overlay)
        image.paste(combined.convert("RGB"))

    @classmethod
    def _write_concat_file(cls, concat_path: Path, frame_paths: list[tuple[Path, int]]):
        lines = []

        for frame_path, duration in frame_paths:
            absolute_frame_path = frame_path.resolve()
            lines.append(f"file '{absolute_frame_path.as_posix()}'")
            lines.append(f"duration {int(duration)}")

        last_frame_path = frame_paths[-1][0].resolve()
        lines.append(f"file '{last_frame_path.as_posix()}'")

        concat_path = concat_path.resolve()
        concat_path.parent.mkdir(parents=True, exist_ok=True)
        concat_path.write_text("\n".join(lines), encoding="utf-8")

    @classmethod
    def _render_video(cls, concat_path: Path, audio_path: Path, video_path: Path):
        concat_path = concat_path.resolve()
        audio_path = audio_path.resolve()
        video_path = video_path.resolve()

        if not concat_path.exists():
            raise FileNotFoundError(f"concat.txt not found: {concat_path}")

        if not audio_path.exists():
            raise FileNotFoundError(f"background music audio not found: {audio_path}")

        video_path.parent.mkdir(parents=True, exist_ok=True)

        command = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-i",
            str(audio_path),
            "-r",
            str(cls.FPS),
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(video_path),
        ]

        cls._run(command)

    @staticmethod
    def _run(command: list[str]):
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        if result.returncode != 0:
            raise RuntimeError(
                "Command failed:\n"
                f"{' '.join(command)}\n\n"
                f"STDOUT:\n{result.stdout}\n\n"
                f"STDERR:\n{result.stderr}"
            )

    @staticmethod
    def _font(size: int, bold: bool = False):
        candidates = [
            (
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                if bold
                else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
            ),
            (
                "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"
                if bold
                else "/usr/share/fonts/dejavu/DejaVuSans.ttf"
            ),
        ]

        for path in candidates:
            if Path(path).exists():
                return ImageFont.truetype(path, size=size)

        return ImageFont.load_default()

    @classmethod
    def _fit_text_to_box(
        cls,
        text: str,
        max_width: int,
        max_height: int,
        start_size: int,
        min_size: int,
        bold: bool,
        max_lines: int,
    ):
        clean_text = cls._normalize_text(text)

        for size in range(start_size, min_size - 1, -2):
            font = cls._font(size=size, bold=bold)
            lines = cls._wrap_text_by_pixel_width(
                text=clean_text,
                font=font,
                max_width=max_width,
            )

            if len(lines) > max_lines:
                continue

            line_height = cls._line_height(font, multiplier=1.22)
            total_height = line_height * len(lines)

            if total_height <= max_height:
                return font, lines

        font = cls._font(size=min_size, bold=bold)
        lines = cls._wrap_text_by_pixel_width(
            text=clean_text,
            font=font,
            max_width=max_width,
        )

        lines = cls._truncate_lines_to_fit(
            lines=lines,
            font=font,
            max_width=max_width,
            max_height=max_height,
            max_lines=max_lines,
        )

        return font, lines

    @classmethod
    def _wrap_text_by_pixel_width(cls, text: str, font, max_width: int) -> list[str]:
        output_lines = []

        for raw_line in text.splitlines():
            raw_line = raw_line.strip()

            if not raw_line:
                output_lines.append("")
                continue

            words = raw_line.split()
            current_line = ""

            for word in words:
                candidate = word if not current_line else f"{current_line} {word}"

                if cls._text_width(candidate, font) <= max_width:
                    current_line = candidate
                    continue

                if current_line:
                    output_lines.append(current_line)
                    current_line = word
                else:
                    output_lines.extend(
                        cls._break_long_word(
                            word=word,
                            font=font,
                            max_width=max_width,
                        )
                    )
                    current_line = ""

            if current_line:
                output_lines.append(current_line)

        return output_lines

    @classmethod
    def _truncate_lines_to_fit(
        cls,
        lines: list[str],
        font,
        max_width: int,
        max_height: int,
        max_lines: int,
    ) -> list[str]:
        line_height = cls._line_height(font, multiplier=1.22)

        allowed_by_height = max(1, int(max_height // line_height))
        allowed_count = max(1, min(max_lines, allowed_by_height))

        if len(lines) <= allowed_count:
            return lines

        truncated = lines[:allowed_count]

        last = truncated[-1].rstrip()

        while last and cls._text_width(f"{last}...", font) > max_width:
            last = last[:-1].rstrip()

        truncated[-1] = f"{last}..." if last else "..."

        return truncated

    @classmethod
    def _break_long_word(cls, word: str, font, max_width: int) -> list[str]:
        chunks = []
        current = ""

        for char in word:
            candidate = f"{current}{char}"

            if cls._text_width(candidate, font) <= max_width:
                current = candidate
                continue

            if current:
                chunks.append(current)

            current = char

        if current:
            chunks.append(current)

        return chunks

    @staticmethod
    def _normalize_text(text: str) -> str:
        return " ".join(str(text or "").replace("\r", " ").split())

    @staticmethod
    def _text_width(text: str, font) -> int:
        bbox = font.getbbox(text)
        return bbox[2] - bbox[0]

    @staticmethod
    def _line_height(font, multiplier: float = 1.2) -> int:
        bbox = font.getbbox("Ag")
        height = bbox[3] - bbox[1]
        return int(height * multiplier)