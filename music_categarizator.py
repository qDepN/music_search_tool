import sqlite3
import requests
import json
import re

# Настройки
#DB_PATH = "music_v_test.db"
DB_PATH = "/Users/eleon/Desktop/music_database/music_vectors.db"
OLLAMA_API_URL = 'http://localhost:11434/api/generate'  # Локальный адрес Ollama
MODEL_NAME = 'gpt-oss:120b-cloud'  # Имя модели, например, llama3 или любая другая

# Подключение к БД
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Получаем все записи без заполненных тегов
#query = "SELECT rowid, artist, title from tracks where length(artist)>0 and (lyrics is null or length(lyrics) < 8) limit 500"
#cursor.execute("SELECT rowid, artist, title FROM tracks WHERE artist !='' and (themes IS NULL OR themes = '')")
#cursor.execute(query)
#tracks = cursor.fetchall()

# Функция для запроса к модели Ollama
def get_track_info(artist, title):
    prompt = f"""
        You are given a task to analyze the song "{title}" by "{artist}". 
        Provide accurate thematic and emotional tags. 
        Thematic has to describe main lines of lyrics, emotional tags has to describe melody 
        emotion and music tone. 
        Respond strictly in the following JSON format and nothing else: 
        {{ "themes": ["theme1", "theme2"], "emotions": ["emotion1", "emotion2"] }} 
        Return only valid JSON, nothing else.
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        result = response.json()
        content = result.get("response", "{}")

        # Убираем обёртку с ```json или ```
        content = re.sub(r'^```(?:json)?|```$', '', content, flags=re.MULTILINE).strip()

        #print(f"[DEBUG] Cleaned content: {content}")

        if not content:
            raise ValueError("Empty response")
        

        # Парсим JSON из ответа модели
        data = json.loads(content)
        return data
    except Exception as e:
        print(f"[ERROR] Failed to get data for {artist} - {title}: {e}")
        return {"themes": [], "emotions": []}

def process_random_tracks(n_tracks):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 1. Получаем случайные N треков
        cursor.execute(f"""
            SELECT rowid, artist, title
            FROM tracks
            WHERE artist != '' AND title != ''
            ORDER BY RANDOM()
            LIMIT ?
        """, (n_tracks,))

        tracks = cursor.fetchall()

        print(f"[INFO] Found {len(tracks)} tracks")

        # 2. Обрабатываем каждый трек
        for rowid, artist, title in tracks:
            print(f"[INFO] Processing: {artist} - {title}")

            data = get_track_info(artist, title)

            themes = json.dumps(data.get("themes", []), ensure_ascii=False)
            emotions = json.dumps(data.get("emotions", []), ensure_ascii=False)

            # 3. Записываем обратно в БД
            cursor.execute("""
                UPDATE tracks
                SET themes = ?, emotions = ?
                WHERE rowid = ?
            """, (themes, emotions, rowid))

        conn.commit()
        print("[INFO] Done successfully ✅")

    except Exception as e:
        print(f"[ERROR] Database processing failed: {e}")

    finally:
        conn.close()

import sqlite3
import json

def process_random_tracks(n_tracks):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 1. Получаем случайные N треков
        cursor.execute(f"""
            SELECT rowid, artist, title
            FROM tracks
            WHERE artist != '' AND title != '' AND (themes is null and emotions is null) OR themes = "[]"
            ORDER BY RANDOM()
            LIMIT ?
        """, (n_tracks,))

        tracks = cursor.fetchall()

        print(f"[INFO] Found {len(tracks)} tracks")

        # 2. Обрабатываем каждый трек
        for rowid, artist, title in tracks:
            print(f"[INFO] Processing: {artist} - {title}")

            data = get_track_info(artist, title)

            themes = json.dumps(data.get("themes", []), ensure_ascii=False)
            emotions = json.dumps(data.get("emotions", []), ensure_ascii=False)

            # 3. Записываем обратно в БД
            cursor.execute("""
                UPDATE tracks
                SET themes = ?, emotions = ?
                WHERE rowid = ?
            """, (themes, emotions, rowid))

        conn.commit()
        print("[INFO] Done successfully ✅")

    except Exception as e:
        print(f"[ERROR] Database processing failed: {e}")

    finally:
        conn.close()

if __name__ == "__main__":
    process_random_tracks(1000)
    #print(get_track_info("Gorillaz", "Momentary Bliss"))
