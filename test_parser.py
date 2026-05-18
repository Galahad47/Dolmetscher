#!/usr/bin/env python3
"""
Тест парсера Multitran
"""

import requests
from bs4 import BeautifulSoup

def test_parse(word, from_lang='en', to_lang='ru'):
    LANG_CODES = {
        'ru': 2,
        'en': 1,
        'de': 3,
        'fr': 4,
        'es': 5,
    }
    
    from_code = LANG_CODES.get(from_lang, 1)
    to_code = LANG_CODES.get(to_lang, 2)
    
    url = "https://www.multitran.com/m.exe"
    params = {'s': word, 'l1': from_code, 'l2': to_code}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept-Language': 'ru-RU,ru;q=0.9',
    }
    
    response = requests.get(url, params=params, headers=headers, timeout=10)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    rows = soup.find_all('tr')
    
    results = []
    for row in rows:
        subj = row.find('td', class_='subj')
        trans = row.find('td', class_='trans')
        if subj and trans:
            subject_text = subj.get_text(strip=True)
            links = trans.find_all('a', href=True)
            texts = [a.get_text(strip=True) for a in links if a.get_text(strip=True)]
            if texts:
                results.append({
                    'subject': subject_text,
                    'translations': texts
                })
    
    return results

if __name__ == '__main__':
    print("Тест перевода слова 'hello' (en -> ru):")
    results = test_parse('hello', 'en', 'ru')
    for i, item in enumerate(results[:10], 1):
        print(f"\n{i}. {item['subject']}")
        print(f"   Переводы: {', '.join(item['translations'][:5])}")
    
    print("\n\nТест перевода слова 'привет' (ru -> en):")
    results = test_parse('привет', 'ru', 'en')
    for i, item in enumerate(results[:10], 1):
        print(f"\n{i}. {item['subject']}")
        print(f"   Переводы: {', '.join(item['translations'][:5])}")
