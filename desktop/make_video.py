"""Recreate the raw 8.5 second synthetic input with OpenCV."""
from evaluate import ROOT, W, H, video_frame
import cv2 as cv

if __name__ == "__main__":
    path = ROOT / "examples" / "motion.mp4"
    if path.exists():
        raise SystemExit("Input already exists: " + str(path))
    writer = cv.VideoWriter(str(path), cv.VideoWriter_fourcc(*"mp4v"), 24, (W,H))
    if not writer.isOpened():
        raise SystemExit("MP4 encoder unavailable")
    try:
        for i in range(204):
            writer.write(video_frame(i)[0])
    finally:
        writer.release()
    print(path)
