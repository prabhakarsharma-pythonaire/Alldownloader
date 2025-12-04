import yt_dlp
import os

class DownloaderService:
    def __init__(self, download_path="downloads"):
        self.download_path = download_path
        if not os.path.exists(download_path):
            os.makedirs(download_path)

    def get_info(self, url: str):
        ydl_opts = {'quiet': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Better thumbnail handling (Instagram often uses 'thumbnails' list)
            thumbnail = info.get('thumbnail')
            if not thumbnail and info.get('thumbnails'):
                # Get the last one (usually highest quality)
                thumbnail = info['thumbnails'][-1].get('url')

            video_formats = []
            audio_formats = []
            
            if 'formats' in info:
                for f in info['formats']:
                    # Common data
                    ext = f.get('ext')
                    filesize = f.get('filesize')
                    note = f.get('format_note', '')
                    
                    # Video Formats
                    if f.get('vcodec') != 'none':
                        resolution = f.get('resolution') or f"{f.get('width')}x{f.get('height')}"
                        label = f"{resolution} ({ext})"
                        if note: label += f" - {note}"
                        if filesize: label += f" - {filesize / 1024 / 1024:.1f} MB"
                        
                        video_formats.append({
                            "format_id": f['format_id'],
                            "label": label,
                            "ext": ext
                        })
                    
                    # Audio Formats
                    elif f.get('acodec') != 'none' and f.get('vcodec') == 'none':
                        abr = f.get('abr')
                        label = f"Audio ({ext})"
                        if abr: label += f" - {abr}kbps"
                        if filesize: label += f" - {filesize / 1024 / 1024:.1f} MB"
                        
                        audio_formats.append({
                            "format_id": f['format_id'],
                            "label": label,
                            "ext": ext
                        })
            
            # Reverse to show best quality first usually
            video_formats.reverse()
            audio_formats.reverse()

            return {
                "title": info.get('title'),
                "thumbnail": thumbnail,
                "duration": info.get('duration'),
                "uploader": info.get('uploader'),
                "video_formats": video_formats,
                "audio_formats": audio_formats
            }

    def download_video(self, url: str, format_id: str = None):
        ydl_opts = {
            'outtmpl': f'{self.download_path}/%(title)s.%(ext)s',
        }
        
        if format_id:
            ydl_opts['format'] = f"{format_id}+bestaudio/best" # Try to merge best audio if video-only
        else:
            ydl_opts['format'] = 'best'

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            return filename


    def download_audio(self, url: str):
        ydl_opts = {
            'outtmpl': f'{self.download_path}/%(title)s.%(ext)s',
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # The filename might change after post-processing (ext becomes mp3)
            filename = ydl.prepare_filename(info)
            base, _ = os.path.splitext(filename)
            return f"{base}.mp3"
