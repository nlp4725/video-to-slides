import cv2
import img2pdf
import tempfile
from pathlib import Path
from skimage.metrics import structural_similarity as ssim

VIDEO_EXTENSIONS = [".mp4", ".mov", ".avi", ".mkv"]


def find_videos(folder: str = ".") -> list[Path]:
    """
    Scan a folder for supported video files.

    Args:
        folder: Path to the folder to search. Defaults to current directory.

    Returns:
        Sorted list of Path objects for each video file found.
    """
    folder = Path(folder)
    videos = [f for f in folder.iterdir() if f.suffix.lower() in VIDEO_EXTENSIONS]
    return sorted(videos)


def open_video(video_path: Path) -> cv2.VideoCapture:
    """
    Open a video file for reading and print basic metadata.

    Args:
        video_path: Path to the video file.

    Returns:
        An open cv2.VideoCapture object.

    Raises:
        ValueError: If the video file cannot be opened.
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    print(f"Opened: {video_path.name}")
    print(f"  FPS: {fps:.1f} | Frames: {total_frames} | Duration: {total_frames / fps:.0f}s")
    return cap


def is_black_frame(frame, brightness_threshold: int = 15) -> bool:
    """
    Check if a frame is too dark to be a valid slide.

    Args:
        frame: BGR image as a numpy array.
        brightness_threshold: Average pixel brightness below which a frame is considered black.

    Returns:
        True if the frame is black, False otherwise.
    """
    return frame.mean() < brightness_threshold


def compare_frames(f1, f2) -> float:
    """
    Compute the visual difference between two frames using SSIM.

    Frames are converted to grayscale and resized to 320x180 before
    comparison for speed. SSIM captures structural differences (position
    of text, shapes) rather than just brightness.

    Args:
        f1: First BGR frame as a numpy array.
        f2: Second BGR frame as a numpy array.

    Returns:
        Difference score where 0.0 = identical and higher = more different.
    """
    g1 = cv2.cvtColor(f1, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)
    g1 = cv2.resize(g1, (320, 180))
    g2 = cv2.resize(g2, (320, 180))
    return 1.0 - ssim(g1, g2)


def detect_scenes(cap: cv2.VideoCapture, threshold: float = 0.1, min_gap_sec: float = 3.0) -> list:
    """
    Extract key frames from a video where slide changes are detected.

    Each frame is compared to the last captured slide using SSIM.
    A new slide is captured when the difference exceeds the threshold
    and enough time has passed since the last capture.

    Args:
        cap: Open cv2.VideoCapture object.
        threshold: Minimum SSIM difference to trigger a new slide capture.
                   Lower = more sensitive, higher = stricter. Default: 0.1.
        min_gap_sec: Minimum seconds between captures to avoid duplicates. Default: 3.0.

    Returns:
        List of captured frames (numpy arrays) representing unique slides.
    """
    fps = cap.get(cv2.CAP_PROP_FPS)
    min_gap_frames = int(fps * min_gap_sec)

    last_slide = None
    scenes = []
    last_captured = -min_gap_frames
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if is_black_frame(frame):
            frame_idx += 1
            continue

        if last_slide is None:
            scenes.append(frame.copy())
            last_slide = frame.copy()
            last_captured = frame_idx
            print(f"  Slide 1 detected at {frame_idx / fps:.1f}s")
        else:
            frames_since_last = frame_idx - last_captured
            diff = compare_frames(last_slide, frame)

            if diff > threshold and frames_since_last >= min_gap_frames:
                scenes.append(frame.copy())
                last_slide = frame.copy()
                last_captured = frame_idx
                print(f"  Slide {len(scenes)} detected at {frame_idx / fps:.1f}s  (diff={diff:.3f})")

        frame_idx += 1

    print(f"  Total slides: {len(scenes)}")
    return scenes


def save_pdf(scenes: list, output_path: Path) -> None:
    """
    Save a list of frames as a single PDF file.

    Frames are temporarily saved as JPEG images before being bundled
    into a PDF. Temporary files are cleaned up automatically.

    Args:
        scenes: List of BGR frames (numpy arrays) to include as pages.
        output_path: Path where the output PDF will be saved.
    """
    with tempfile.TemporaryDirectory() as tmp:
        image_paths = []
        for i, frame in enumerate(scenes):
            img_path = f"{tmp}/slide_{i:03d}.jpg"
            cv2.imwrite(img_path, frame)
            image_paths.append(img_path)
        with open(output_path, "wb") as f:
            f.write(img2pdf.convert(image_paths))
    print(f"  PDF saved: {output_path}")


if __name__ == "__main__":
    videos = find_videos(".")
    for v in videos:
        pdf_path = v.with_suffix(".pdf")
        if pdf_path.exists():
            print(f"Skipping {v.name} — PDF already exists")
            continue
        cap = open_video(v)
        scenes = detect_scenes(cap)
        cap.release()
        save_pdf(scenes, pdf_path)
