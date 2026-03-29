import sqlite3
import requests
import json
import re
import time

# Настройки
DB_PATH = "music_v_test.db"
OLLAMA_API_URL = 'http://localhost:11434/api/generate'  # Локальный адрес Ollama
MODEL_NAME = 'qwen3-coder:480b-cloud'  # Имя модели, например, llama3 или любая другая

# Подключение к БД
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Добавляем недостающие колонки, если их нет
try:
    cursor.execute("ALTER TABLE tracks ADD COLUMN themes TEXT")
    cursor.execute("ALTER TABLE tracks ADD COLUMN emotions TEXT")
    cursor.execute("ALTER TABLE tracks ADD COLUMN lyrics TEXT")
except sqlite3.OperationalError:
    pass  # Колонки уже существуют

# Получаем все записи без заполненных тегов
cursor.execute("SELECT rowid, artist, title FROM tracks WHERE artist !='' and (themes IS NULL OR themes = '')")
tracks = cursor.fetchall()

# Функция для запроса к модели Ollama
def get_track_info(artist, title):
    prompt = f"""
        You are given a task to analyze the song "{title}" by "{artist}". 
        Use the internet to find real lyrics and provide accurate thematic and emotional tags.
        Respond strictly in the following JSON format and nothing else:
        {{
        "themes": ["theme1", "theme2"],
        "emotions": ["emotion1", "emotion2"],
        "lyrics": "Full lyrics here"
        }}
        If you do not know the lyrics, write "Lyrics unknown".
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

        print(f"[DEBUG] Cleaned content: {content}")

        if not content:
            raise ValueError("Empty response")

        print(payload)
        print()
        print(content)
        

        # Парсим JSON из ответа модели
        data = json.loads(content)
        time.sleep(5)
        return data
    except Exception as e:
        print(f"[ERROR] Failed to get data for {artist} - {title}: {e}")
        time.sleep(5)
        return {"themes": [], "emotions": [], "lyrics": ""}

# Обрабатываем каждую запись
for rowid, artist, title in tracks:
    print(f"Processing: {artist} - {title}")

    info = get_track_info(artist, title)

    themes = json.dumps(info.get("themes", []))
    emotions = json.dumps(info.get("emotions", []))
    lyrics = info.get("lyrics", "")

    # Обновляем строку
    cursor.execute("""
        UPDATE tracks
        SET themes = ?, emotions = ?, lyrics = ?
        WHERE rowid = ?
    """, (themes, emotions, lyrics, rowid))

    conn.commit()

# Закрываем соединение
conn.close()
print("✅ Processing complete.")
