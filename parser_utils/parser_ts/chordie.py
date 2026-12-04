# test_chordie.py
import os
import random
import re
import string
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from loguru import logger

# Настройка логгера
os.makedirs("debug_output", exist_ok=True)
logger.add("debug_output/chordie_parse_log.txt", rotation="5 MB", encoding="utf-8")
logger.info("Запуск тестового скрипта парсера Chordie.com (ChordPro -> Visual)")

BASE_URL = "https://chordie.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Referer': BASE_URL,
}


def clean_invalid_chars(text):
    if not text:
        return text
    text = text.replace('\ufffd', '')
    text = text.replace('\u200b', '')
    printable = set(string.printable + 'абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ')
    return ''.join(char for char in text if char in printable)


def save_html_for_debug(html_text, name):
    path = Path("debug_output") / f"{name}.html"
    with open(path, "w", encoding="utf-8") as f:
        f.write(html_text)
    logger.info(f"Сохранён отладочный HTML: {path}")


def convert_chordpro_to_visual(chordpro_text):
    """
    Преобразует текст из формата ChordPro (инлайн-аккорды [Am]) в визуальный вид:
    строка аккордов сверху, строка текста снизу.
    """
    result_lines = []

    # Паттерн для поиска аккордов в скобках
    chord_pattern = re.compile(r'\[([^\]]+)\]')

    for line in chordpro_text.split('\n'):
        line = line.strip()

        # Пропускаем служебные теги {t:...}, {st:...} и пустые строки
        if not line or line.startswith('{'):
            continue

        # Если в строке нет аккордов, просто добавляем её как есть
        if not chord_pattern.search(line):
            result_lines.append(line)
            continue

        # Разбираем строку на аккорды и текст
        chords_line = ""
        lyrics_line = ""

        # Ищем все аккорды и их позиции
        last_pos = 0
        for match in chord_pattern.finditer(line):
            start, end = match.span()
            chord = match.group(1)

            # Текст перед аккордом
            text_before = line[last_pos:start]
            lyrics_line += text_before

            # Позиция для аккорда
            chord_pos = len(lyrics_line)

            # Если аккорд пересекается с предыдущим, добавляем пробел
            if len(chords_line) > chord_pos:
                chords_line += " "
                chord_pos = len(chords_line)

            # Дополняем строку аккордов пробелами до позиции
            chords_line += " " * (chord_pos - len(chords_line))
            chords_line += chord

            last_pos = end

        # Добавляем оставшийся текст после последнего аккорда
        lyrics_line += line[last_pos:]

        # Если текст пустой (только аккорды), выводим только аккорды
        if not lyrics_line.strip():
            result_lines.append(chords_line.rstrip())
        else:
            result_lines.append(chords_line.rstrip())
            result_lines.append(lyrics_line.rstrip())

    return '\n'.join(result_lines)


def get_song_content_from_html(html_text):
    """
    Извлекает текст песни из блока <pre class="chordpro"> и конвертирует в визуальный вид.
    """
    soup = BeautifulSoup(html_text, 'html.parser')
    pre_element = soup.find('pre', class_='chordpro')

    if not pre_element:
        logger.warning("Блок <pre class='chordpro'> не найден")
        return None

    # Получаем исходный текст
    raw_text = pre_element.get_text()
    if raw_text.startswith('\n'):
        raw_text = raw_text[1:]

    # Конвертируем
    visual_text = convert_chordpro_to_visual(raw_text)
    return visual_text.strip()


def main():
    letters = list('abcdefghijklmnopqrstuvwxyz')
    random.shuffle(letters)

    for letter in letters:
        letter_url = f"{BASE_URL}/browseartist.php?letter={letter.upper()}"
        logger.info(f"--- Проверяем букву: {letter.upper()} ({letter_url}) ---")

        try:
            resp = requests.get(letter_url, headers=HEADERS, timeout=20)
            resp.encoding = 'utf-8'
            if resp.status_code != 200:
                continue
        except Exception as e:
            logger.error(f"Ошибка загрузки буквы {letter.upper()}: {e}")
            continue

        cleaned_html = clean_invalid_chars(resp.text)
        soup = BeautifulSoup(cleaned_html, 'html.parser')

        results_ul = soup.find('ul', class_='catalogue-browse-results')
        if not results_ul:
            continue

        artist_links = results_ul.find_all('a', class_='catalogue-browse-artist-title')
        if not artist_links:
            continue

        link = random.choice(artist_links)
        artist_name = link.text.strip()
        artist_url = urljoin(BASE_URL, link.get('href'))
        logger.info(f"Выбран исполнитель: {artist_name} ({artist_url})")

        try:
            resp_artist = requests.get(artist_url, headers=HEADERS, timeout=20)
            resp_artist.encoding = 'utf-8'
            if resp_artist.status_code != 200:
                continue
        except Exception as e:
            continue

        cleaned_artist_html = clean_invalid_chars(resp_artist.text)
        soup_artist = BeautifulSoup(cleaned_artist_html, 'html.parser')

        song_links = soup_artist.find_all('a', class_='artist-song-title')
        if not song_links:
            continue

        logger.info(f"Найдено песен: {len(song_links)}")
        song_link = random.choice(song_links)
        song_name = song_link.text.strip()
        song_url = urljoin(BASE_URL, song_link.get('href'))

        song_name = re.sub(r'\.', '', song_name)
        song_name = re.sub(r'\s*-\s*', '-', song_name)

        logger.info(f"Выбрана песня: {song_name} ({song_url})")

        try:
            resp_song = requests.get(song_url, headers=HEADERS, timeout=20)
            resp_song.encoding = 'utf-8'
            if resp_song.status_code != 200:
                continue
        except Exception as e:
            continue

        cleaned_song_html = clean_invalid_chars(resp_song.text)
        save_html_for_debug(cleaned_song_html, f"song_{re.sub(r'[^a-zA-Z0-9]', '_', song_name)}")

        content = get_song_content_from_html(cleaned_song_html)
        if not content or len(content.strip()) < 15:
            logger.error(f"❌ Не удалось извлечь текст из песни {song_name}")
            continue

        logger.success(f"✅ Успешно распарсена песня: {artist_name} - {song_name}")

        safe_artist = re.sub(r'[<>:"/\\|?*]', '_', artist_name)
        safe_song = re.sub(r'[<>:"/\\|?*]', '_', song_name)
        out_path = Path("debug_output") / f"{safe_artist} - {safe_song}.txt"

        with open(out_path, "w", encoding="utf-8") as f:
            f.write(f"# {artist_name} - {song_name}\n")
            f.write(f"# URL: {song_url}\n\n")
            f.write(content)

        logger.success(f"💾 Текст песни сохранён в файл: {out_path}")
        logger.info("--- Превью текста песни ---")
        print(content[:800])
        logger.info("--- Конец превью ---")

        break


if __name__ == "__main__":
    main()