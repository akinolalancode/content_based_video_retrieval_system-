# ==========================================================
#                  MAIN.PY (Final Bugfix Version)
#           (Fixes the duplicate search result issue)
# ==========================================================

# --- 1. Imports ---
from fastapi import FastAPI, HTTPException, File, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse 
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from pgvector.psycopg2 import register_vector
from transformers import CLIPProcessor, CLIPModel
import torch
from PIL import Image
import io
import os
import subprocess 
import uuid 

# --- 2. API App Initialization ---
app = FastAPI(title="Multi-Modal Video Search API", description="An API to search through video scenes.", version="5.0.0-final")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# --- 3. AI Model Loading ---
print("Loading AI models...")
device = "cuda" if torch.cuda.is_available() else "cpu"
CLIP_MODEL_NAME = "openai/clip-vit-base-patch32"
clip_processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)
clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME).to(device)
print("AI models loaded successfully.")

# --- 4. Database Connection ---
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PASSWORD = "admin"
DB_NAME = "video_search_db"
DB_USER = "postgres"
DB_PORT = "5432"
def get_db_connection():
    conn = psycopg2.connect(dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT)
    register_vector(conn)
    return conn

# --- 5. Data Models ---
class SearchResult(BaseModel): 
    video_name: str
    scene_number: int
    start_time: float
    end_time: float
    score: float
    keyframe_path: str

class CombinedSearchRequest(BaseModel): 
    query_text: Optional[str] = None
    object_name: Optional[str] = None
    spoken_text: Optional[str] = None
    visible_text: Optional[str] = None
    top_k: int = 5

# --- 6. Static File Serving ---
app.mount("/keyframes", StaticFiles(directory="/app/data/keyframes"), name="keyframes")
app.mount("/videos", StaticFiles(directory="/app/data/videos"), name="videos")

# --- 7. API Endpoints ---
@app.get("/")
def read_root(): return {"message": "Welcome to the Video Search API!"}

@app.get("/videos/clip/{video_filename}")
async def get_video_clip(video_filename: str, start: float, end: float):
    video_path = os.path.join("/app/data/videos", video_filename)
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video file not found")
    temp_clip_name = f"temp_{uuid.uuid4()}.mp4"
    temp_dir = os.path.join("/app/data/temp_clips")
    os.makedirs(temp_dir, exist_ok=True)
    temp_clip_path = os.path.join(temp_dir, temp_clip_name)
    try:
        ffmpeg_command = ["ffmpeg", "-i", video_path, "-ss", str(start), "-to", str(end), "-c", "copy", "-y", temp_clip_path]
        subprocess.run(ffmpeg_command, check=True, capture_output=True, text=True)
        return FileResponse(temp_clip_path, media_type="video/mp4", filename=temp_clip_name)
    except subprocess.CalledProcessError as e:
        raise HTTPException(status_code=500, detail=f"FFmpeg failed: {e.stderr}")

# ================= THE BUGFIX IS IN THIS FUNCTION =================
@app.post("/search/combined", response_model=List[SearchResult])
def search_combined(request: CombinedSearchRequest):
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        conditions = []
        params = []
        
        # Build filter conditions
        if request.spoken_text:
            conditions.append("spoken_text ILIKE %s")
            params.append(f"%{request.spoken_text}%")
        if request.visible_text:
            conditions.append("visible_text ILIKE %s")
            params.append(f"%{request.visible_text}%")
        if request.object_name:
            conditions.append("ARRAY[%s] <@ detected_objects")
            params.append(request.object_name.lower())
        
        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        # Build the final query based on whether it's a semantic search or not
        if request.query_text:
            inputs = clip_processor(text=[request.query_text], return_tensors="pt", padding=True).to(device)
            with torch.no_grad():
                text_embedding = clip_model.get_text_features(**inputs)[0].cpu().numpy()
            
            # This query calculates the score and filters in a single, clean SELECT
            final_query = f"""
                SELECT video_name, scene_number, start_time, end_time, keyframe_path, 
                       (1 - (visual_embedding <=> %s)) AS similarity_score
                FROM video_scenes
                {where_clause}
                ORDER BY similarity_score DESC
                LIMIT %s;
            """
            # The embedding must be the FIRST parameter
            final_params = [text_embedding] + params + [request.top_k]
        else:
            # If no semantic search, the query is much simpler
            final_query = f"""
                SELECT video_name, scene_number, start_time, end_time, keyframe_path, 1.0 AS score
                FROM video_scenes
                {where_clause}
                ORDER BY video_name, scene_number
                LIMIT %s;
            """
            final_params = params + [request.top_k]

        cur.execute(final_query, tuple(final_params))
        results = cur.fetchall()
        cur.close(), conn.close()
        
        # The result formatting is now consistent for both cases
        return [SearchResult(video_name=row[0], scene_number=row[1], start_time=row[2], end_time=row[3], keyframe_path=row[4], score=row[5]) for row in results]

    except Exception as e:
        print(f"An error occurred during combined search: {e}")
        raise HTTPException(status_code=500, detail=str(e))
# ================= END OF BUGFIX =================

@app.post("/search/image", response_model=List[SearchResult])
async def search_by_image(file: UploadFile = File(...), top_k: int = Query(5)):
    # This function is correct and remains unchanged
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        with torch.no_grad(): image_embedding = clip_model.get_image_features(**clip_processor(images=image, return_tensors="pt").to(device))[0].cpu().numpy()
        conn = get_db_connection()
        cur = conn.cursor()
        sql_query = "SELECT video_name, scene_number, start_time, end_time, keyframe_path, (1 - (visual_embedding <=> %s)) AS similarity_score FROM video_scenes ORDER BY similarity_score DESC LIMIT %s;"
        cur.execute(sql_query, (image_embedding, top_k))
        results = cur.fetchall()
        cur.close(), conn.close()
        return [SearchResult(video_name=row[0], scene_number=row[1], start_time=row[2], end_time=row[3], keyframe_path=row[4], score=row[5]) for row in results]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))