import os
import glob
from typing import Optional
try:
    import yt_dlp
except ImportError:
    yt_dlp = None

class MediaDownloader:
    def __init__(self, temp_dir="temp_downloads"):
        self.temp_dir = temp_dir
        if not os.path.exists(self.temp_dir):
            os.makedirs(self.temp_dir)

    def download_video(self, url: str) -> Optional[str]:
        """
        Downloads a video from a given URL using yt-dlp.
        Returns the absolute path to the downloaded file.
        """
        if not yt_dlp:
            raise ImportError("yt-dlp is not installed. Please run `pip install yt-dlp`.")

        print(f"Downloading media from: {url}")
        
        # Options for yt-dlp
        ydl_opts = {
            'format': 'best[ext=mp4]/best', # Prefer MP4 for OpenCV compatibility
            'outtmpl': os.path.join(self.temp_dir, '%(id)s.%(ext)s'),
            'noplaylist': True,
            'max_filesize': 50 * 1024 * 1024, # 50MB limit
            'quiet': True,
            'no_warnings': True,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                
                # Verify file exists
                if os.path.exists(filename):
                    print(f"Download successful: {filename}")
                    return {
                        "path": os.path.abspath(filename),
                        "title": info.get('title', 'Unknown Title'),
                        "description": info.get('description', ''),
                        "uploader": info.get('uploader', 'Unknown Source')
                    }
                return None
                
        except Exception as e:
            print(f"Download failed: {e}")
            raise e

    def cleanup(self, filepath: str):
        """Removes the file after processing"""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                print(f"Cleaned up: {filepath}")
        except Exception as e:
            print(f"Cleanup error: {e}")
