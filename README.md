# Video to Slides

Automatically extracts slides from lecture or presentation videos and saves them as a PDF.

## How it works

1. Reads every frame of the video using OpenCV
2. Compares each frame to the last captured slide using SSIM (Structural Similarity)
3. When a significant visual change is detected, captures that frame as a new slide
4. Bundles all captured slides into a single PDF

## Requirements

- Python 3.11+
- Conda or pip

## Installation

```bash
# Create and activate environment
conda create -n video-to-slides python=3.11
conda activate video-to-slides

# Install dependencies
pip install -r requirements.txt
```

## Usage

Place your video files in the same folder as `convert.py`, then run:

```bash
python convert.py
```

Supported formats: `.mp4`, `.mov`, `.avi`, `.mkv`

The output PDF will be saved in the same folder with the same name as the video.
If a PDF already exists for a video, it will be skipped automatically.

## Why SSIM over histogram comparison

An earlier version used brightness histogram comparison to detect slide changes. However, testing on real lecture videos revealed a fundamental limitation: most slides share a similar brightness distribution — white background with black text — so their histograms look nearly identical even when the content is completely different.

SSIM (Structural Similarity Index) was chosen instead because it compares the **structure** of two images — specifically, the spatial arrangement of light and dark pixels. When slide content changes (different words, equations, or layout), the pixel positions change, and SSIM detects this even when the overall brightness distribution stays the same.

In short: histogram asks *"how many dark pixels?"*, SSIM asks *"where are the dark pixels?"*

## Tuning

Two parameters in `detect_scenes()` control the output quality:

| Parameter | Default | Description |
|---|---|---|
| `threshold` | `0.1` | Sensitivity — lower catches more changes, higher is stricter |
| `min_gap_sec` | `3.0` | Minimum seconds between captured slides |

If you get too many slides, raise the threshold. If you miss slides, lower it.

## Example output

Input: lecture video (MP4)
Output: PDF with one slide per page

## License

MIT
