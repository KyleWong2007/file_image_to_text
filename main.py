from fastapi import FastAPI, UploadFile, File, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List
import shutil
import os
import uuid
from database import SessionLocal, FileRecord, init_db, FileStatus
from processor import process_file_task

app = FastAPI()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def on_startup():
    init_db()

@app.post("/upload", summary="上传文件", description="上传 .docx, .pdf 或 .xlsx 文件进行处理")
async def upload_file(background_tasks: BackgroundTasks, file: UploadFile = File(...), db: Session = Depends(get_db)):
    # Save file
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join("uploads", unique_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    # Create DB record
    db_file = FileRecord(filename=file.filename, status=FileStatus.PENDING)
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    
    # Trigger background task
    background_tasks.add_task(process_file_task, db_file.id, file_path)
    
    return {"id": db_file.id, "filename": db_file.filename, "status": db_file.status}

@app.get("/files", summary="获取文件列表", description="获取所有上传文件的列表及其状态")
def list_files(db: Session = Depends(get_db)):
    return db.query(FileRecord).order_by(FileRecord.upload_time.desc()).all()

@app.get("/files/{file_id}", summary="查看文件状态", description="根据 ID 获取单个文件的处理状态")
def get_file_status(file_id: int, db: Session = Depends(get_db)):
    db_file = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    return db_file

@app.get("/download/{file_id}", summary="下载结果", description="下载处理完成的文本文件")
def download_file(file_id: int, db: Session = Depends(get_db)):
    db_file = db.query(FileRecord).filter(FileRecord.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="File not found")
    if db_file.status != FileStatus.COMPLETED or not db_file.result_path:
        raise HTTPException(status_code=400, detail="File not ready")
    
    return FileResponse(db_file.result_path, filename=f"converted_{db_file.filename}.txt")

@app.get("/")
def read_root():
    return FileResponse("static/index.html")
