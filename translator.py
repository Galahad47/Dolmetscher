#!/usr/bin/env python3
"""
Простой переводчик на основе Multitran.com
Автоматическое определение языка и парсинг переводов
"""

import re
import requests
from bs4 import BeautifulSoup
from langdetect import detect
from flask import Flask, render_template_string, request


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
}

# Обратный маппинг для определения целевого языка
TARGET_LANGS = {
    1: 'ru',   # с английского на русский
    2: 'en',   # с русского на английский
    3: 'en',   # с немецкого на английский
    4: 'en',   # с французского на английский
    5: 'en',   # с испанского на английский
}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Переводчик Multitran</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        h1 {
            color: #333;
            text-align: center;
        }
        .form-container {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        textarea {
            width: 100%;
            height: 100px;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 16px;
            resize: vertical;
            box-sizing: border-box;
        }
        button {
            background-color: #4CAF50;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            margin-top: 10px;
        }
        button:hover {
            background-color: #45a049;
        }
        .result {
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .detected-lang {
            color: #666;
            font-style: italic;
            margin-bottom: 10px;
        }
        .translation-item {
            border-bottom: 1px solid #eee;
            padding: 10px 0;
        }
        .translation-item:last-child {
            border-bottom: none;
        }
        .word-type {
            font-weight: bold;
            color: #2196F3;
        }
        .subject {
            font-size: 12px;
            color: #888;
            background: #f0f0f0;
            padding: 2px 6px;
            border-radius: 3px;
        }
        .translations {
            margin-top: 5px;
        }
        .translation-link {
            color: #333;
            text-decoration: none;
            margin-right: 5px;
        }
        .translation-link:hover {
            text-decoration: underline;
        }
        .error {
            color: #f44336;
            background: #ffebee;
            padding: 10px;
            border-radius: 4px;
        }
        .loading {
            text-align: center;
            color: #666;
        }
    </style>
</head>
<body>
    <h1>🌐 Переводчик Multitran</h1>
    
    <div class="form-container">
        <form method="POST">
            <textarea name="text" placeholder="Введите слово или фразу для перевода...">{{ text if text else '' }}</textarea>
            <button type="submit">Перевести</button>
        </form>
    </div>
    
    {% if error %}
    <div class="result">
        <div class="error">{{ error }}</div>
    </div>
    {% endif %}
    
    {% if result %}
    <div class="result">
        <div class="detected-lang">
            Определённый язык: <strong>{{ result.detected_lang }}</strong> → {{ result.target_lang }}
        </div>
        
        <h2>Результаты перевода для "{{ result.word }}"</h2>
        
        {% for item in result.translations %}
        <div class="translation-item">
            <div>
                <span class="word-type">{{ item.type }}</span>
                {% if item.subject %}
                <span class="subject">{{ item.subject }}</span>
                {% endif %}
            </div>
            <div class="translations">
                {% for trans in item.trans %}
                <span class="translation-link">{{ trans }}</span>
                {% endfor %}
            </div>
        </div>
        {% endfor %}
        
        {% if result.phrases %}
        <h3>Фразы ({{ result.phrases|length }})</h3>
        {% for phrase in result.phrases[:20] %}
        <div class="translation-item">
            <div class="translations">
                <span class="translation-link">{{ phrase }}</span>
            </div>
        </div>
        {% endfor %}
        {% endif %}
    </div>
    {% endif %}
</body>
</html>
"""


def detect_language(text):
    """Определяет язык текста"""
    try:
        detected = detect(text)
        return detected
    except:
        return 'en'  # по умолчанию английский


def get_multitran_translation(word, from_lang='en', to_lang='ru'):
    """Парсит перевод с сайта Multitran"""
    
    # Определяем коды языков
    from_code = LANG_CODES.get(from_lang, 1)
    to_code = LANG_CODES.get(to_lang, 2)
    
    url = "https://www.multitran.com/m.exe"
    params = {
        's': word,
        'l1': from_code,
        'l2': to_code
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
    }
    
    try:
        response = requests.get(url, params=params, headers=headers, timeout=10, allow_redirects=True)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        translations = []
        phrases = []
        
        # Ищем строки таблицы с переводами
        rows = soup.find_all('tr')
        
        current_type = None
        
        for row in rows:
            cells = row.find_all('td')
            if len(cells) >= 2:
                # Проверяем наличие ячейки с тематикой (subj) и переводом (trans)
                subj_cell = None
                trans_cell = None
                
                for cell in cells:
                    cell_class = cell.get('class', [])
                    if 'subj' in cell_class:
                        subj_cell = cell
                    elif 'trans' in cell_class:
                        trans_cell = cell
                
                if subj_cell and trans_cell:
                    subject_text = subj_cell.get_text(strip=True)
                    
                    # Извлекаем переводы из ссылок
                    trans_links = trans_cell.find_all('a', href=True)
                    trans_texts = []
                    for link in trans_links:
                        text = link.get_text(strip=True)
                        # Фильтруем пустые и технические тексты
                        if text and len(text) > 0:
                            # Убираем текст в скобках (комментарии)
                            import re
                            clean_text = re.sub(r'\([^)]*\)', '', text).strip()
                            if clean_text:
                                trans_texts.append(clean_text)
                    
                    if trans_texts:
                        translations.append({
                            'type': 'translation',
                            'subject': subject_text,
                            'trans': trans_texts
                        })
        
        return {
            'word': word,
            'detected_lang': from_lang,
            'target_lang': to_lang,
            'translations': translations,
            'phrases': phrases
        }
        
    except requests.RequestException as e:
        return {'error': f'Ошибка запроса: {str(e)}'}
    except Exception as e:
        return {'error': f'Ошибка обработки: {str(e)}'}


app = Flask(__name__)


@app.route('/', methods=['GET', 'POST'])
def index():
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
    
    return render_template_string(HTML_TEMPLATE, text=text, result=result, error=error)


if __name__ == '__main__':
    print("Запуск переводчика...")
    print("Откройте http://localhost:5000 в браузере")
    app.run(debug=False, host='0.0.0.0', port=5000)
