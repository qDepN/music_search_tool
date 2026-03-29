import sqlite3
import json
import subprocess
import tempfile
import numpy as np
from datetime import datetime
from pathlib import Path
from sentence_transformers import SentenceTransformer

DB_PATH = "/Users/eleon/Desktop/music_database/music_vectors.db"
MODEL = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")


def cosine_similarity(vec1, vec2):
    """Вычисляет cosine similarity между двумя векторами"""
    vec1 = np.array(vec1)
    vec2 = np.array(vec2)

    if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
        return 0

    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))


def parse_embedding(emb_data: str):
    """
    Поддерживает два формата хранения:
    1. новый: [0.123, -0.456, ...]
    2. старый: ["original_text", [0.123, -0.456, ...]]
    """
    parsed = json.loads(emb_data)

    if (
        isinstance(parsed, list)
        and parsed
        and all(isinstance(value, (int, float)) for value in parsed)
    ):
        return parsed

    if (
        isinstance(parsed, list)
        and len(parsed) == 2
        and isinstance(parsed[0], str)
        and isinstance(parsed[1], list)
    ):
        return parsed[1]

    raise ValueError("Unsupported embedding format")


def make_playlist_name(*parts: str) -> str:
    date_str = datetime.now().strftime("%Y-%m-%d")
    cleaned_parts = []

    for part in parts:
        safe_part = "".join(
            char if char.isalnum() or char in (" ", "-", "_") else "_"
            for char in part.strip()
        )
        safe_part = " ".join(safe_part.split())
        if safe_part:
            cleaned_parts.append(safe_part)

    joined_parts = " - ".join(cleaned_parts) if cleaned_parts else "playlist"
    return f"{joined_parts} - {date_str}"


def search_similar(
    embedding_column: str,
    query_text: str,
    min_similarity: float = 0.8,
    limit: int = 20,
):
    """
    Возвращает:
    1. список строк "artist - title, path"
    2. список similarity
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # embedding поискового запроса
    query_embedding = MODEL.encode(query_text).tolist()

    # получаем данные из базы
    query = f"""
        SELECT artist, title, path, {embedding_column}
        FROM tracks
        WHERE {embedding_column} IS NOT NULL
    """

    cursor.execute(query)
    rows = cursor.fetchall()

    results = []

    for artist, title, path, emb_data in rows:
        try:
            embedding_vector = parse_embedding(emb_data)

            similarity = cosine_similarity(query_embedding, embedding_vector)

            results.append(
                (similarity, f"{artist} - {title}, {path}")
            )

        except Exception:
            continue

    conn.close()

    # оставляем только достаточно похожие результаты
    filtered_results = [item for item in results if item[0] >= min_similarity]

    # сортировка по similarity
    filtered_results.sort(reverse=True, key=lambda x: x[0])

    top_results = filtered_results[:limit]

    top_strings = [item[1] for item in top_results]
    top_scores = [item[0] for item in top_results]

    return top_strings, top_scores


def search_similar_tracks(
    embedding_column: str,
    query_text: str,
    min_similarity: float = 0.8,
    limit: int = 20,
):
    """
    Возвращает top-N найденных треков в формате:
    (similarity, artist, title, path)
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    query_embedding = MODEL.encode(query_text).tolist()

    query = f"""
        SELECT artist, title, path, {embedding_column}
        FROM tracks
        WHERE {embedding_column} IS NOT NULL
    """

    cursor.execute(query)
    rows = cursor.fetchall()

    results = []

    for artist, title, path, emb_data in rows:
        try:
            embedding_vector = parse_embedding(emb_data)
            similarity = cosine_similarity(query_embedding, embedding_vector)
            results.append((similarity, artist, title, path))
        except Exception:
            continue

    conn.close()

    filtered_results = [item for item in results if item[0] >= min_similarity]
    filtered_results.sort(reverse=True, key=lambda x: x[0])

    return filtered_results[:limit]


def print_top_titles(
    embedding_column: str,
    query_text: str,
    min_similarity: float,
    limit: int,
):
    matches, scores = search_similar(
        embedding_column=embedding_column,
        query_text=query_text,
        min_similarity=min_similarity,
        limit=limit,
    )

    print(
        f'TOP-{limit} результатов для "{query_text}" '
        f'в {embedding_column} (similarity >= {min_similarity}):\n'
    )

    for i, (track, score) in enumerate(zip(matches, scores), start=1):
        print(f"{i}. {track}  | similarity={score:.4f}")


def play_top_titles(
    embedding_column: str,
    query_text: str,
    min_similarity: float,
    limit: int,
):
    """
    Ищет top-N треков, выводит их в консоль и открывает плейлист в Music.app.
    """
    top_tracks = search_similar_tracks(
        embedding_column=embedding_column,
        query_text=query_text,
        min_similarity=min_similarity,
        limit=limit,
    )

    print(
        f'TOP-{limit} результатов для плейлиста по "{query_text}" '
        f'в {embedding_column} (similarity >= {min_similarity}):\n'
    )

    playlist_paths = []

    for i, (score, artist, title, path) in enumerate(top_tracks, start=1):
        print(f"{i}. {artist} - {title}  | similarity={score:.4f}")

        full_path = Path("/Volumes/Mus") / path
        if full_path.exists():
            playlist_paths.append(full_path)
        else:
            print(f"   Файл не найден: {full_path}")

    if not playlist_paths:
        print("\nНет доступных файлов для проигрывания.")
        return

    playlist_name = make_playlist_name(query_text)

    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".m3u",
        prefix=f"{playlist_name} ",
        delete=False,
        encoding="utf-8",
    ) as playlist_file:
        for file_path in playlist_paths:
            playlist_file.write(f"{file_path}\n")

        playlist_path = Path(playlist_file.name)

    subprocess.run(
        ["open", "-a", "Music", str(playlist_path)],
        check=True,
    )
    print(f"\nПлейлист открыт в Music: {playlist_path}")


def print_top_titles_two_embeddings(
    embedding_column_1: str,
    query_text_1: str,
    embedding_column_2: str,
    query_text_2: str,
    min_similarity: float,
    limit: int,
):
    """
    Ищет top-N строк по двум embedding-колонкам одновременно,
    выводит результаты и запускает плейлист в Music.app.
    Итоговый similarity считается как среднее двух similarity.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    query_embedding_1 = MODEL.encode(query_text_1).tolist()
    query_embedding_2 = MODEL.encode(query_text_2).tolist()

    query = f"""
        SELECT artist, title, path, {embedding_column_1}, {embedding_column_2}
        FROM tracks
        WHERE {embedding_column_1} IS NOT NULL
          AND {embedding_column_2} IS NOT NULL
    """

    cursor.execute(query)
    rows = cursor.fetchall()

    results = []

    for artist, title, path, emb_data_1, emb_data_2 in rows:
        try:
            embedding_vector_1 = parse_embedding(emb_data_1)
            embedding_vector_2 = parse_embedding(emb_data_2)

            similarity_1 = cosine_similarity(query_embedding_1, embedding_vector_1)
            similarity_2 = cosine_similarity(query_embedding_2, embedding_vector_2)
            final_similarity = (similarity_1 + similarity_2) / 2

            if final_similarity >= min_similarity:
                results.append(
                    (
                        final_similarity,
                        similarity_1,
                        similarity_2,
                        artist,
                        title,
                        path,
                    )
                )
        except Exception:
            continue

    conn.close()

    results.sort(reverse=True, key=lambda x: x[0])
    top_results = results[:limit]

    print(
        f'TOP-{limit} результатов по "{query_text_1}" в {embedding_column_1} '
        f'и "{query_text_2}" в {embedding_column_2} '
        f'(avg similarity >= {min_similarity}):\n'
    )

    playlist_paths = []

    for i, (final_score, score_1, score_2, artist, title, path) in enumerate(
        top_results,
        start=1,
    ):
        print(
            f"{i}. {artist} - {title}, {path}  | "
            f"avg={final_score:.4f}, s1={score_1:.4f}, s2={score_2:.4f}"
        )

        full_path = Path("/Volumes/Mus") / path
        if full_path.exists():
            playlist_paths.append(full_path)
        else:
            print(f"   Файл не найден: {full_path}")

    if not playlist_paths:
        print("\nНет доступных файлов для проигрывания.")
        return

    playlist_name = make_playlist_name(query_text_1, query_text_2)

    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".m3u",
        prefix=f"{playlist_name} ",
        delete=False,
        encoding="utf-8",
    ) as playlist_file:
        for file_path in playlist_paths:
            playlist_file.write(f"{file_path}\n")

        playlist_path = Path(playlist_file.name)

    subprocess.run(
        ["open", "-a", "Music", str(playlist_path)],
        check=True,
    )
    print(f"\nПлейлист открыт в Music: {playlist_path}")


def main():
#    print_top_titles_two_embeddings(
#        embedding_column_1="emb_artist",
#        query_text_1="Gorillaz",
#        embedding_column_2="emb_emotions",
#        query_text_2="agressive",
#        min_similarity=0.2,
#        limit=20
#    )
    # print_top_titles(
    #     embedding_column="emb_artist",
    #     query_text="Gorillaz",
    #     min_similarity=0.2,
    #     limit=20,
    # )

    play_top_titles(
         embedding_column="emb_emotions",
         query_text="cheerfull and intense",
         min_similarity=0.2,
         limit=20
     )


if __name__ == "__main__":
    main()
