
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


BASE_URL = "http://127.0.0.1:8765"

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_GIF = ROOT_DIR / "docs" / "demo_web.gif"
VIDEO_DIR = ROOT_DIR / "artifacts" / "videos"

MAX_GIF_SIZE = 5 * 1024 * 1024


def find_ffmpeg() -> str:
    """Find a full FFmpeg installation on Windows."""

    executable = shutil.which("ffmpeg")

    if executable:
        return executable

    local_app_data = os.environ.get("LOCALAPPDATA")

    if local_app_data:
        packages = (
            Path(local_app_data)
            / "Microsoft"
            / "WinGet"
            / "Packages"
        )

        matches = list(
            packages.glob(
                "Gyan.FFmpeg.Essentials_*/"
                "ffmpeg-*-essentials_build/"
                "bin/ffmpeg.exe"
            )
        )

        if matches:
            return str(matches[0])

    raise FileNotFoundError(
        "Full FFmpeg installation not found. "
        "Install FFmpeg or add it to PATH."
    )


def convert_to_gif(
    ffmpeg: str,
    video_path: Path,
) -> None:
    """Convert WebM into an optimized GIF."""

    OUTPUT_GIF.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    configurations = [
        (10, 900, 128),
        (8, 800, 96),
    ]

    for fps, width, colors in configurations:

        filter_complex = (
            f"[0:v]fps={fps},"
            f"scale={width}:-1:flags=lanczos,"
            f"split[s0][s1];"
            f"[s0]palettegen=max_colors={colors}[p];"
            f"[s1][p]paletteuse=dither=bayer:bayer_scale=5"
        )

        command = [
            ffmpeg,
            "-y",
            "-i",
            str(video_path),
            "-filter_complex",
            filter_complex,
            "-loop",
            "0",
            str(OUTPUT_GIF),
        ]

        print(f"Converting GIF: {fps} FPS, {width}px wide")

        subprocess.run(
            command,
            check=True,
        )

        size = OUTPUT_GIF.stat().st_size

        print(f"GIF size: {size / (1024 * 1024):.2f} MB")

        if size <= MAX_GIF_SIZE:
            print("GIF successfully generated!")
            return

    raise RuntimeError(
        "GIF exceeds 5 MB. Reduce frame rate or resolution."
    )


def main() -> None:
    """Record the complete Echoes browser demonstration."""

    ffmpeg = find_ffmpeg()

    print(f"Using FFmpeg: {ffmpeg}")

    VIDEO_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    with tempfile.TemporaryDirectory(
        prefix="echoes-",
        dir=VIDEO_DIR,
    ) as temporary_directory:

        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=False
            )

            context = browser.new_context(
                viewport={
                    "width": 1440,
                    "height": 900,
                },
                record_video_dir=temporary_directory,
                record_video_size={
                    "width": 1440,
                    "height": 900,
                },
            )

            page = context.new_page()
            video = page.video

            try:
                # 1. Open Echoes.
                page.goto(
                    BASE_URL,
                    wait_until="domcontentloaded",
                )

                expect(
                    page.get_by_role(
                        "heading",
                        name="Echoes of Yesterday",
                    )
                ).to_be_visible()

                print("1. Application loaded.")
                page.wait_for_timeout(1800)

                # 2. Select The Broken Clock.
                broken_clock = page.locator(
                    '#echoList .echo-item[data-id="echo_001"]'
                )

                broken_clock.click()

                expect(
                    broken_clock
                ).to_have_attribute(
                    "aria-pressed",
                    "true",
                )

                print("2. The Broken Clock selected.")
                page.wait_for_timeout(1800)

                # 3. Unlock using demo visit.
                visit_button = page.locator("#visitBtn")

                expect(visit_button).to_be_enabled()

                visit_button.click()

                expect(
                    page.locator("#screenContent")
                ).to_contain_text("Unlocked by visit.")

                print("3. Echo unlocked.")
                page.wait_for_timeout(1800)

                # 4. Respond with Comfort.
                comfort_button = page.locator(
                    '#detailContent .choice[data-tone="comfort"]'
                )

                expect(comfort_button).to_be_enabled()

                comfort_button.click()

                print("4. Comfort response submitted.")
                page.wait_for_timeout(1800)

                # 5. Verify final statistics.
                stats = page.locator("#stats .stat")

                expect(
                    stats.nth(0).locator(".value")
                ).to_have_text("1")

                expect(
                    stats.nth(1).locator(".value")
                ).to_have_text("1")

                expect(
                    stats.nth(2).locator(".value")
                ).to_have_text("reconciliation")

                expect(
                    page.locator("#detailContent")
                ).to_contain_text("Completed")

                print("5. Final statistics verified.")

                page.wait_for_timeout(2500)

                print("Browser recording completed.")

            finally:
                # Closing the context finalizes the WebM recording.
                context.close()
                browser.close()

            video_path = Path(video.path())

        print(f"Raw recording: {video_path}")

        convert_to_gif(
            ffmpeg,
            video_path,
        )

    final_size = OUTPUT_GIF.stat().st_size

    print("\nSUCCESS: Browser demonstration created.")
    print(f"Output: {OUTPUT_GIF}")
    print(f"Size: {final_size / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
