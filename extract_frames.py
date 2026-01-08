import subprocess
import os
import time
import logging
import multiprocessing
import shutil
from pathlib import Path
from typing import Optional, List, Tuple
from dataclasses import dataclass
from concurrent.futures import ProcessPoolExecutor, as_completed
from queue import Queue

logging.basicConfig(
    level=logging.ERROR,
    format='%(asctime)s [%(levelname)s] %(processName)s: %(message)s',
    handlers=[
        logging.FileHandler("frame_extraction.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class VideoMetadata:
    path: str
    width: int
    height: int
    fps: float
    duration: float
    total_frames: int

@dataclass
class ExtractionTask:
    video_path: str
    timestamp_ms: float
    output_path: str
    width: int
    height: int
    quality: int = 2

class FrameExtractionError(Exception):
    pass

class FrameExtractor:
    def __init__(self, max_workers: Optional[int] = None, jpeg_quality: int = 2):
        self.max_workers = max_workers or multiprocessing.cpu_count()
        self.jpeg_quality = jpeg_quality

    def get_video_metadata(self, video_path: str) -> VideoMetadata:
        try:
            cmd = [
                'ffprobe', '-v', 'error', '-select_streams', 'v:0', 
                '-show_entries', 'stream=width,height,r_frame_rate,duration,nb_frames', 
                '-of', 'default=noprint_wrappers=1', video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
            info = {}
            for line in result.stdout.strip().split('\n'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    info[key] = value

            fps_parts = info.get('r_frame_rate', '30/1').split('/')
            fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 else 30.0
            
            return VideoMetadata(
                path=video_path,
                width=int(info.get('width', 0)),
                height=int(info.get('height', 0)),
                fps=fps,
                duration=float(info.get('duration', 0)),
                total_frames=int(info.get('nb_frames', 0))
            )
        except subprocess.CalledProcessError as e:
            logger.error(f"FFprobe failed for {video_path}: {e.stderr}")
            raise FrameExtractionError(f"Failed to probe video: {video_path}")
        except Exception as e:
            logger.error(f"Unexpected error probing {video_path}: {e}")
            raise

    @staticmethod
    def _extract_single_frame(task: ExtractionTask) -> bool:
        cmd = [
            'ffmpeg', '-y', '-ss', f"{task.timestamp_ms / 1000:.3f}", 
            '-i', task.video_path,
            '-vframes', '1',
            '-q:v', str(task.quality),
            '-f', 'image2',
            '-'
        ]

        try:
            with open(task.output_path, 'wb') as out_file:
                process = subprocess.Popen(
                    cmd, 
                    stdout=out_file, 
                    stderr=subprocess.PIPE,
                    bufsize=10**6
                )
                _, stderr = process.communicate()
                
                if process.returncode != 0:
                    logger.error(f"FFmpeg error at {task.timestamp_ms}ms: {stderr.decode()}")
                    return False
                
            return True
        except Exception as e:
            logger.error(f"Process failed for {task.output_path}: {e}")
            return False

    def process_video(self, video_path: str, output_folder: str, interval_ms: float = 5.0):
        try:
            metadata = self.get_video_metadata(video_path)
            os.makedirs(output_folder, exist_ok=True)
            
            tasks = []
            current_ms = 0.0
            duration_ms = metadata.duration * 1000
            
            frame_idx = 0
            while current_ms < duration_ms:
                output_path = os.path.join(output_folder, f"frame_{frame_idx:06d}.jpg")
                tasks.append(ExtractionTask(
                    video_path=video_path,
                    timestamp_ms=current_ms,
                    output_path=output_path,
                    width=metadata.width,
                    height=metadata.height,
                    quality=self.jpeg_quality
                ))
                current_ms += interval_ms
                frame_idx += 1

            total_tasks = len(tasks)
            
            with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
                futures = {executor.submit(self._extract_single_frame, task): task for task in tasks}
                
                for i, future in enumerate(as_completed(futures)):
                    pass # Execution logs removed

        except Exception as e:
            logger.error(f"Failed to process video {video_path}: {e}")

def main():
    INTERVAL_MS = 100.0
    ROOT_DIR = Path(".")
    OUTPUT_BASE = ROOT_DIR / "frames_output"
    
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v'}
    
    extractor = FrameExtractor(jpeg_quality=2)
    
    video_files = []
    for ext in VIDEO_EXTENSIONS:
        video_files.extend(ROOT_DIR.glob(f"*{ext}"))
        video_files.extend(ROOT_DIR.glob(f"*{ext.upper()}"))

    if not video_files:
        return

    for video in video_files:
        video_output = OUTPUT_BASE / video.stem
        extractor.process_video(str(video), str(video_output), interval_ms=INTERVAL_MS)

if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
