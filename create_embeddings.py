import sqlite3
from sentence_transformers import SentenceTransformer
import json

DB_PATH = "/Users/eleon/Desktop/music_database/music_vectors.db"


def embed_column(text_column: str, embedding_column: str):
    """
    Векторизует значения текстовой колонки и сохраняет результат
    в колонку embedding_column в формате JSON-массива:
    [embedding_vector]
    """

    # подключение к базе
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # загрузка модели
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')

    # получаем строки для обработки
    query = f"""
        SELECT id, {text_column}
        FROM tracks
        WHERE {text_column} IS NOT NULL
        AND TRIM({text_column}) != ''
    """

    cursor.execute(query)
    rows = cursor.fetchall()

    print(f"Найдено строк для обработки: {len(rows)}")

    for row_id, text in rows:
        try:
            # создаём embedding
            embedding = model.encode(text).tolist()

            # сохраняем только embedding как JSON-массив чисел
            value_to_store = json.dumps(embedding)

            update_query = f"""
                UPDATE tracks
                SET {embedding_column} = ?
                WHERE id = ?
            """

            cursor.execute(update_query, (value_to_store, row_id))

        except Exception as e:
            print(f"Ошибка при обработке id={row_id}: {e}")

    conn.commit()
    conn.close()

    print("Готово ✅")

# пример использования
if __name__ == "__main__":
    embed_column("emotions", "emb_emotions")
