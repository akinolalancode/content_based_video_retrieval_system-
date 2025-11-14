import psycopg2
import pickle
from pgvector.psycopg2 import register_vector
import numpy as np
import torch # We need torch to check the tensor type
import os

# --- IMPORTANT: CHANGE THIS TO YOUR POSTGRESQL PASSWORD ---
DB_PASSWORD = "admin" 
DB_NAME = "video_search_db"
DB_USER = "postgres"
#DB_HOST = "localhost"
DB_HOST = os.getenv("DB_HOST", "localhost") # <--- Change to this
DB_PORT = "5432"

DATA_FILE_PATH = "video_data.pkl"

def ingest_data():
    """Connects to the DB, loads data from the pickle file, and inserts it."""
    conn = None
    try:
        # --- Load the data from our file ---
        print(f"Loading data from '{DATA_FILE_PATH}'...")
        with open(DATA_FILE_PATH, "rb") as f:
            all_scene_data = pickle.load(f)
        print(f"Loaded {len(all_scene_data)} scenes.")

        # --- Connect to the database ---
        print(f"Connecting to database '{DB_NAME}'...")
        conn = psycopg2.connect(
            dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT
        )
        cur = conn.cursor()
        
        # IMPORTANT: Teach our database connection how to handle vector data
        register_vector(conn)
        
        # --- Insert data one by one ---
        print("Starting data ingestion... This might take a moment.")
        for i, scene in enumerate(all_scene_data):
            # The visual embedding is a PyTorch tensor, we need to convert it to a simple list/numpy array
            embedding_tensor = scene.get('visual_embedding') # Use .get() for safety
            embedding_np = None
            if isinstance(embedding_tensor, torch.Tensor):
                embedding_np = embedding_tensor.cpu().numpy().flatten()

            # --- THE FIX IS HERE ---
            # We are REPLACING the old detected_objects list with the new lowercase one.
            # This now has 9 items, which matches the 9 placeholders in the SQL query.
            data_to_insert = (
                scene['video_name'],
                scene['scene_number'],
                scene['start_time'],
                scene['end_time'],
                scene['keyframe_path'],
                embedding_np,
                scene['visible_text'],
                scene['spoken_text'],
                [obj.lower() for obj in scene['detected_objects']] # <-- The corrected list
            )

            # The SQL command to insert one row (has 9 placeholders)
            INSERT_SQL = """
            INSERT INTO video_scenes (
                video_name, scene_number, start_time, end_time, keyframe_path,
                visual_embedding, visible_text, spoken_text, detected_objects
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """
            
            cur.execute(INSERT_SQL, data_to_insert)
            print(f"  Inserted scene {i+1}/{len(all_scene_data)}")

        # Commit (save) all the insertions
        conn.commit()
        print("Data ingestion complete and committed to the database!")
        
        cur.close()

    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        if conn is not None:
            conn.close()

if __name__ == "__main__":
    ingest_data()