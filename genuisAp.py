import requests

GENIUS_TOKEN = 'I0R33PEIqwKUc_EPyOgz282aTo3SYnyglE9PgFxURVQgCGDmbf4AbACjJahQ69n3'

def get_lyrics_from_genius(artist, title):
    search_url = "https://api.genius.com/search"
    headers = {"Authorization": f"Bearer {GENIUS_TOKEN}"}
    params = {"q": f"{artist} {title}"}

    try:
        response = requests.get(search_url, headers=headers, params=params)
        data = response.json()

        for hit in data["response"]["hits"]:
            song = hit["result"]
            if song["primary_artist"]["name"].lower() == artist.lower():
                song_url = song["url"]
                lyrics = fetch_lyrics_clean(song_url)
                return lyrics

        return "Lyrics not found"
    except Exception as e:
        print(f"[ERROR] Genius search failed: {e}")
        return "Lyrics not found"

def fetch_lyrics_from_url(url):
    page = requests.get(url)
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(page.content, 'html.parser')
    lyrics_div = soup.find("div", class_="lyrics")

    if lyrics_div:
        return lyrics_div.get_text().strip()
    else:
        # Альтернативный способ, если структура другая
        lyrics_containers = soup.find_all("div", attrs={"data-lyrics-container": "true"})
        lyrics = "\n".join([div.get_text() for div in lyrics_containers])
        return lyrics.strip() if lyrics else "Lyrics not found"
    
def fetch_lyrics_clean(url):
    page = requests.get(url)
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(page.content, 'html.parser')

    lyrics_containers = soup.find_all("div", attrs={"data-lyrics-container": "true"})
    if not lyrics_containers:
        return "Lyrics not found"

    lyrics_lines = []

    for div in lyrics_containers:
        for elem in div.descendants:
            # Берём только текстовые узлы, игнорируем теги <a>
            if elem.name == "a":
                continue
            if elem.string:
                line = elem.string.strip()
                # Пропускаем пустые строки и строки с ключевыми словами про описание
                if line and not any(k in line.lower() for k in ["about", "bio", "contributors", "lyrics"]):
                    lyrics_lines.append(line)

    # Убираем дубли подряд
    final_lyrics = []
    for line in lyrics_lines:
        if not final_lyrics or line != final_lyrics[-1]:
            final_lyrics.append(line)

    # Соединяем строки с переносами
    return "\n".join(final_lyrics) if final_lyrics else "Lyrics not found"

#print(get_lyrics_from_genius("Terrenoire", "le fou dans la voiture")) 114. Silversun Pickups - The Pit
print(get_lyrics_from_genius("Silversun Pickups", "The Pit"))