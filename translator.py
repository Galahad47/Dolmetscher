#!/usr/bin/env python3
"""
Переводчик на основе Multitran.com
Автоматическое определение языка и парсинг переводов с сайта

Автор: Dolmetscher Project
Лицензия: MIT
"""

import re
import sys
import requests
from bs4 import BeautifulSoup
from langdetect import detect, DetectorFactory
from flask import Flask, render_template_string, request

# Фиксируем seed для стабильного определения языка
DetectorFactory.seed = 0

# Коды языков для Multitran
LANG_CODES = {
    'ru': 2,
    'en': 1,
    'de': 3,
    'fr': 4,
    'es': 5,
    'it': 23,
    'pl': 14,
    'uk': 33,
    'zh': 17,
    'ja': 28,
    'ar': 10,
    'tr': 21,
    'pt': 11,
}

# Названия языков для отображения
LANG_NAMES = {
    'ru': 'Русский',
    'en': 'Английский',
    'de': 'Немецкий',
    'fr': 'Французский',
    'es': 'Испанский',
    'it': 'Итальянский',
    'pl': 'Польский',
    'uk': 'Украинский',
    'zh': 'Китайский',
    'ja': 'Японский',
    'ar': 'Арабский',
    'tr': 'Турецкий',
    'pt': 'Португальский',
}


def detect_language(text):
    """
    Определяет язык текста с помощью langdetect.
    
    Args:
        text: Текст для определения языка
        
    Returns:
        Код языка (например, 'ru', 'en') или None при ошибке
    """
    if not text or len(text.strip()) < 2:
        return 'en'
    
    try:
        detected = detect(text)
        return detected if detected in LANG_CODES else 'en'
    except Exception:
        return 'en'


def clean_translation_text(text):
    """
    Очищает текст перевода от комментариев в скобках и лишних символов.
    
    Args:
        text: Исходный текст перевода
        
    Returns:
        Очищенный текст
    """
    if not text:
        return ''
    
    # Удаляем текст в круглых скобках (комментарии)
    text = re.sub(r'\([^)]*\)', '', text)
    # Удаляем текст в квадратных скобках
    text = re.sub(r'\[[^\]]*\]', '', text)
    # Удаляем лишние пробелы
    text = ' '.join(text.split())
    
    return text.strip()


def get_multitran_translation(word, from_lang='en', to_lang='ru'):
    """
    Парсит перевод слова/фразы с сайта Multitran.
    
    Args:
        word: Слово или фраза для перевода
        from_lang: Код исходного языка
        to_lang: Код целевого языка
        
    Returns:
        Словарь с результатами перевода или ошибкой
    """
    from_code = LANG_CODES.get(from_lang, 1)
    to_code = LANG_CODES.get(to_lang, 2)
    
    url = "https://www.multitran.com/m.exe"
    params = {
        's': word,
        'l1': from_code,
        'l2': to_code
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
        'Connection': 'keep-alive',
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=15, allow_redirects=True)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        translations = []
        phrases = []
        current_type = None
        current_subject = None
        
        # Ищем все строки таблицы
        rows = soup.find_all('tr')
        
        for row in rows:
            cells = row.find_all('td')
            
            # Пропускаем строки без ячеек или с одной ячейкой
            if len(cells) < 2:
                continue
            
            # Проверяем наличие ячейки с тематикой (subj) и переводом (trans/trans1)
            subj_cell = row.find('td', class_='subj')
            # Multitran использует разные классы для ячеек перевода: trans, trans1, и т.д.
            trans_cell = row.find('td', class_=lambda x: x and 'trans' in str(x))
            
            if subj_cell and trans_cell:
                subject_text = subj_cell.get_text(strip=True)
                
                # Извлекаем переводы из ссылок
                trans_links = trans_cell.find_all('a', href=True)
                trans_texts = []
                
                for link in trans_links:
                    text = link.get_text(strip=True)
                    if text:
                        clean_text = clean_translation_text(text)
                        if clean_text and len(clean_text) > 0:
                            trans_texts.append(clean_text)
                
                if trans_texts:
                    translations.append({
                        'subject': subject_text if subject_text else 'Общее',
                        'trans': trans_texts
                    })
            
            # Также ищем фразы и примеры использования
            elif trans_cell and not subj_cell:
                # Проверяем, не является ли это примером использования
                links = trans_cell.find_all('a', href=True)
                for link in links:
                    text = link.get_text(strip=True)
                    if text and len(text) > 2:
                        clean_text = clean_translation_text(text)
                        if clean_text and clean_text.lower() != word.lower():
                            phrases.append(clean_text)
        
        # Если переводов не найдено, пробуем найти альтернативные варианты
        if not translations:
            # Ищем любые ссылки с переводами
            all_links = soup.find_all('a', href=lambda x: x and '/m.exe' in x)
            for link in all_links[:50]:
                text = link.get_text(strip=True)
                if text and len(text) > 1:
                    clean_text = clean_translation_text(text)
                    if clean_text:
                        phrases.append(clean_text)
        
        return {
            'word': word,
            'detected_lang': from_lang,
            'target_lang': to_lang,
            'translations': translations[:30],  # Ограничиваем количество
            'phrases': list(set(phrases))[:20]  # Убираем дубликаты
        }
        
    except requests.Timeout:
        return {'error': 'Превышено время ожидания ответа от сервера'}
    except requests.ConnectionError:
        return {'error': 'Ошибка подключения к серверу Multitran'}
    except requests.HTTPError as e:
        return {'error': f'HTTP ошибка: {e.response.status_code}'}
    except Exception as e:
        return {'error': f'Ошибка обработки: {str(e)}'}


app = Flask(__name__)

# HTML-шаблон для веб-интерфейса
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Переводчик Multitran</title>
    <style>
        * {
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            max-width: 1000px;
            margin: 0 auto;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        h1 {
            color: white;
            text-align: center;
            margin-bottom: 30px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .form-container {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            margin-bottom: 20px;
        }
        textarea {
            width: 100%;
            height: 120px;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 16px;
            resize: vertical;
            transition: border-color 0.3s;
            font-family: inherit;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 14px 32px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
            margin-top: 15px;
            transition: transform 0.2s, box-shadow 0.2s;
            width: 100%;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
        }
        button:active {
            transform: translateY(0);
        }
        .result {
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }
        .detected-lang {
            background: #f0f4ff;
            padding: 12px 16px;
            border-radius: 8px;
            margin-bottom: 20px;
            border-left: 4px solid #667eea;
        }
        .detected-lang strong {
            color: #667eea;
        }
        h2 {
            color: #333;
            margin-top: 0;
            padding-bottom: 15px;
            border-bottom: 2px solid #f0f0f0;
        }
        h3 {
            color: #555;
            margin-top: 25px;
        }
        .translation-item {
            border-bottom: 1px solid #f0f0f0;
            padding: 15px 0;
            transition: background 0.2s;
        }
        .translation-item:hover {
            background: #fafafa;
            margin: 0 -15px;
            padding-left: 15px;
            padding-right: 15px;
        }
        .translation-item:last-child {
            border-bottom: none;
        }
        .subject {
            display: inline-block;
            font-size: 13px;
            color: #667eea;
            background: #f0f4ff;
            padding: 4px 10px;
            border-radius: 12px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        .translations {
            margin-top: 8px;
            line-height: 1.8;
        }
        .translation-link {
            color: #333;
            margin-right: 8px;
            display: inline-block;
        }
        .translation-link::before {
            content: "•";
            color: #667eea;
            margin-right: 6px;
        }
        .error {
            color: #c62828;
            background: #ffebee;
            padding: 15px 20px;
            border-radius: 8px;
            border-left: 4px solid #c62828;
        }
        .phrase-item {
            background: #f9f9f9;
            padding: 10px 15px;
            border-radius: 6px;
            margin-bottom: 8px;
            font-style: italic;
            color: #555;
        }
        .no-results {
            text-align: center;
            color: #888;
            padding: 40px;
        }
        @media (max-width: 600px) {
            body {
                padding: 10px;
            }
            .form-container, .result {
                padding: 15px;
            }
        }
    </style>
</head>
<body>
    <h1>🌐 Переводчик Multitran</h1>
    
    <div class="form-container">
        <form method="POST">
            <textarea name="text" placeholder="Введите слово или фразу для перевода... Например: hello, компьютер, translation">{{ text if text else '' }}</textarea>
            <button type="submit">🔍 Перевести</button>
        </form>
    </div>
    
    {% if error %}
    <div class="result">
        <div class="error">⚠️ {{ error }}</div>
    </div>
    {% endif %}
    
    {% if result %}
    <div class="result">
        <div class="detected-lang">
            📋 Определённый язык: <strong>{{ LANG_NAMES.get(result.detected_lang, result.detected_lang) }}</strong> 
            → <strong>{{ LANG_NAMES.get(result.target_lang, result.target_lang) }}</strong>
        </div>
        
        <h2>Результаты перевода для "{{ result.word }}"</h2>
        
        {% if result.translations and result.translations|length > 0 %}
            {% for item in result.translations %}
            <div class="translation-item">
                <span class="subject">{{ item.subject }}</span>
                <div class="translations">
                    {% for trans in item.trans %}
                    <span class="translation-link">{{ trans }}</span>
                    {% endfor %}
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="no-results">
                <p>😕 Точные переводы не найдены</p>
            </div>
        {% endif %}
        
        {% if result.phrases and result.phrases|length > 0 %}
        <h3>💬 Примеры использования и фразы:</h3>
        {% for phrase in result.phrases[:15] %}
        <div class="phrase-item">{{ phrase }}</div>
        {% endfor %}
        {% endif %}
        
        {% if not result.translations and not result.phrases %}
        <div class="no-results">
            <p>😕 Перевод не найден. Попробуйте другое слово.</p>
        </div>
        {% endif %}
    </div>
    {% endif %}
    
    <div style="text-align: center; margin-top: 30px; color: rgba(255,255,255,0.8); font-size: 14px;">
        <p>Данные предоставлены сайтом <a href="https://www.multitran.com/" target="_blank" style="color: white;">Multitran.com</a></p>
    </div>
</body>
</html>
"""


@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная страница с формой перевода."""
    text = ''
    result = None
    error = None
    
    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        
        if not text:
            error = 'Введите текст для перевода'
        else:
            # Определяем язык
            detected_lang = detect_language(text)
            
            # Определяем целевой язык (если русский - переводим на английский, иначе на русский)
            if detected_lang == 'ru':
                target_lang = 'en'
            else:
                target_lang = 'ru'
            
            # Берём первое слово для перевода
            first_word = text.split()[0] if text.split() else text
            
            # Получаем перевод
            translation_result = get_multitran_translation(first_word, detected_lang, target_lang)
            
            if 'error' in translation_result:
                error = translation_result['error']
            else:
                result = translation_result
    
    return render_template_string(HTML_TEMPLATE, text=text, result=result, error=error, LANG_NAMES=LANG_NAMES)


def translate_cli(word, from_lang=None, to_lang=None):
    """
    Функция для перевода в командной строке.
    
    Args:
        word: Слово для перевода
        from_lang: Исходный язык (опционально)
        to_lang: Целевой язык (опционально)
    """
    if from_lang is None:
        from_lang = detect_language(word)
    
    if to_lang is None:
        to_lang = 'ru' if from_lang != 'ru' else 'en'
    
    result = get_multitran_translation(word, from_lang, to_lang)
    
    if 'error' in result:
        print(f"Ошибка: {result['error']}")
        return None
    
    print(f"\n{'='*60}")
    print(f"Перевод слова: {word}")
    print(f"Язык: {LANG_NAMES.get(from_lang, from_lang)} → {LANG_NAMES.get(to_lang, to_lang)}")
    print(f"{'='*60}\n")
    
    if result['translations']:
        print("Основные переводы:")
        print("-" * 40)
        for item in result['translations'][:10]:
            print(f"[{item['subject']}]")
            for trans in item['trans'][:5]:
                print(f"  • {trans}")
            print()
    
    if result['phrases']:
        print("\nПримеры использования:")
        print("-" * 40)
        for phrase in result['phrases'][:10]:
            print(f"  • {phrase}")
    
    return result


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Переводчик на основе Multitran.com')
    parser.add_argument('--cli', action='store_true', help='Режим командной строки')
    parser.add_argument('--word', type=str, help='Слово для перевода (в CLI режиме)')
    parser.add_argument('--from', dest='from_lang', type=str, help='Исходный язык (en, ru, de, etc.)')
    parser.add_argument('--to', dest='to_lang', type=str, help='Целевой язык (en, ru, de, etc.)')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Хост для веб-сервера')
    parser.add_argument('--port', type=int, default=5000, help='Порт для веб-сервера')
    
    args = parser.parse_args()
    
    if args.cli:
        if not args.word:
            print("Ошибка: укажите слово для перевода через --word")
            sys.exit(1)
        translate_cli(args.word, args.from_lang, args.to_lang)
    else:
        print("=" * 50)
        print("🌐 Запуск переводчика Multitran")
        print("=" * 50)
        print(f"Откройте в браузере: http://localhost:{args.port}")
        print("Для остановки нажмите Ctrl+C")
        print("=" * 50)
        app.run(debug=False, host=args.host, port=args.port)
