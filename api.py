import os
import shutil
import tempfile
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import FileResponse
import scorm_generator

app = FastAPI()

def cleanup_workspace(tmp_dir):
    shutil.rmtree(tmp_dir, ignore_errors=True)

@app.post("/build-scorm")
async def build_scorm(
    background_tasks: BackgroundTasks,
    course_json: str = Form(...),
    videos: list[UploadFile] = File(...)
):
    tmp_dir = tempfile.mkdtemp()
    
    try:
        video_dir = os.path.join(tmp_dir, "videos")
        os.makedirs(video_dir, exist_ok=True)
        
        course_path = os.path.join(tmp_dir, "course.json")
        
        with open(course_path, "w", encoding="utf-8") as f:
            f.write(course_json)
            
        for video in videos:
            file_path = os.path.join(video_dir, video.filename)
            with open(file_path, "wb") as f:
                shutil.copyfileobj(video.file, f)
                
        output_zip_path = scorm_generator.generate(tmp_dir)
        
        background_tasks.add_task(cleanup_workspace, tmp_dir)
        
        return FileResponse(
            path=output_zip_path, 
            filename="SCORM_Package.zip",
            media_type="application/zip"
        )
        
    except Exception as e:
        cleanup_workspace(tmp_dir)
        raise e