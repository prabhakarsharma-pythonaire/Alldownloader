from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.background import BackgroundTask
from services.downloader import DownloaderService
import os

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="static")

downloader = DownloaderService()

def cleanup_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
            print(f"Deleted temporary file: {path}")
    except Exception as e:
        print(f"Error deleting file {path}: {e}")

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/info")
async def get_video_info(url: str = Form(...)):
    try:
        info = downloader.get_info(url)
        return info
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/download")
async def download_media(url: str = Form(...), type: str = Form(...), format_id: str = Form(None)):
    try:
        if type == "audio":
            file_path = downloader.download_audio(url)
        else:
            file_path = downloader.download_video(url, format_id)
        
        if not os.path.exists(file_path):
             raise HTTPException(status_code=500, detail="File not found after download")

        filename = os.path.basename(file_path)
        return FileResponse(
            file_path, 
            filename=filename, 
            media_type='application/octet-stream',
            background=BackgroundTask(cleanup_file, file_path)
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
