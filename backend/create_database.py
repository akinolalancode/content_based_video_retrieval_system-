import psycopg2
import os

# Use os.getenv to be flexible for local and Docker environments
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PASSWORD = "admin" 
DB_NAME = "video_search_db"
DB_USER = "postgres"
DB_PORT = "5432"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS video_scenes (
    id SERIAL PRIMARY KEY,
    video_name VARCHAR(255) NOT NULL,
    scene_number INT NOT NULL,
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    keyframe_path VARCHAR(500),
    visual_embedding VECTOR(512),
    visible_text TEXT,
    spoken_text TEXT,
    detected_objects TEXT[]
);
"""

def create_database_table():
    """Connects to the database and creates our main table if it doesn't exist."""
    conn = None
    try:
        print(f"Connecting to database '{DB_NAME}' at host '{DB_HOST}'...")
        conn = psycopg2.connect(
            dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT
        )
        print("Connection successful!")
        
        cur = conn.cursor()
        
        # =================== THE FIX IS HERE ===================
        # Before we do anything else, we enable the pg_vector extension for this database.
        print("Enabling the 'vector' extension...")
        cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        print("Extension enabled.")
        # =================== END OF THE FIX ===================
        
        print("Creating table 'video_scenes' if it doesn't exist...")
        cur.execute(CREATE_TABLE_SQL)
        print("Table check/creation complete.")
        
        conn.commit()
        cur.close()
        
    except psycopg2.OperationalError as e:
        print(f"\n--- ERROR ---")
        print(f"Could not connect to the database. Is the service '{DB_HOST}' running and healthy?")
        print(f"Error details: {e}")
            
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        
    finally:
        if conn is not None:
            conn.close()
            print("Connection closed.")

if __name__ == "__main__":
    create_database_table()