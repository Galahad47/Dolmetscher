#!/usr/bin/env python3
"""
Скрипт установки и запуска переводчика Multitran
Автоматически проверяет зависимости, устанавливает их и запускает приложение

Использование:
    python setup_run.py              - Запуск веб-интерфейса
    python setup_run.py --cli word   - Запуск в режиме командной строки
"""

import subprocess
import sys
import os

def check_python_version():
    """Проверяет версию Python."""
    print("=" * 60)
    print("🔍 Проверка версии Python...")
    print("=" * 60)
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print(f"❌ Требуется Python 3.7 или выше. У вас версия {version.major}.{version.minor}")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} - подходит")
    return True


def install_dependencies():
    """Устанавливает необходимые зависимости."""
    print("\n" + "=" * 60)
    print("📦 Установка зависимостей...")
    print("=" * 60)
    
    requirements_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requirements.txt')
    
    if not os.path.exists(requirements_file):
        print("⚠️ Файл requirements.txt не найден, создаём...")
        with open(requirements_file, 'w', encoding='utf-8') as f:
            f.write("""requests>=2.28.0
beautifulsoup4>=4.11.0
flask>=2.2.0
langdetect>=1.0.9
""")
    
    try:
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', 
            '--upgrade', 'pip', '-q'
        ])
        
        print("\n🔄 Обновление pip завершено")
        
        subprocess.check_call([
            sys.executable, '-m', 'pip', 'install', 
            '-r', requirements_file, '-q'
        ])
        
        print("✅ Все зависимости успешно установлены!")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка при установке зависимостей: {e}")
        print("\nПопробуйте установить вручную:")
        print("   pip install requests beautifulsoup4 flask langdetect")
        return False


def verify_installation():
    """Проверяет, что все модули установлены корректно."""
    print("\n" + "=" * 60)
    print("🔧 Проверка установленных модулей...")
    print("=" * 60)
    
    required_modules = ['requests', 'bs4', 'flask', 'langdetect']
    all_installed = True
    
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ {module} - установлен")
        except ImportError:
            print(f"❌ {module} - НЕ установлен")
            all_installed = False
    
    return all_installed


def run_application(cli_args=None):
    """Запускает приложение."""
    print("\n" + "=" * 60)
    print("🚀 Запуск приложения...")
    print("=" * 60)
    
    translator_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'translator.py')
    
    if not os.path.exists(translator_path):
        print(f"❌ Файл translator.py не найден по пути: {translator_path}")
        return False
    
    cmd = [sys.executable, translator_path]
    
    if cli_args:
        cmd.extend(cli_args)
    
    try:
        subprocess.run(cmd, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка при запуске приложения: {e}")
        return False
    except KeyboardInterrupt:
        print("\n👋 Приложение остановлено пользователем")
        return True


def show_menu():
    """Показывает меню выбора режима работы."""
    print("\n" + "=" * 60)
    print("🌐 Переводчик Multitran готов к работе!")
    print("=" * 60)
    print("\nВыберите режим работы:")
    print("  1. Веб-интерфейс (браузер)")
    print("  2. Командная строка (CLI)")
    print("  3. Выход")
    print()
    
    while True:
        choice = input("Ваш выбор (1-3): ").strip()
        
        if choice == '1':
            print("\n💡 Веб-интерфейс будет открыт по адресу: http://localhost:5000")
            print("   Нажмите Ctrl+C для остановки сервера\n")
            return None
        elif choice == '2':
            word = input("Введите слово для перевода: ").strip()
            if word:
                return ['--cli', '--word', word]
            else:
                print("⚠️ Слово не может быть пустым")
        elif choice == '3':
            print("\n👋 До свидания!")
            sys.exit(0)
        else:
            print("⚠️ Неверный выбор, попробуйте снова")


def main():
    """Основная функция установки и запуска."""
    print("\n" + "█" * 60)
    print("█" + " " * 58 + "█")
    print("█" + "   🌐 Установка и запуск переводчика Multitran".center(58) + "█")
    print("█" + " " * 58 + "█")
    print("█" * 60 + "\n")
    
    # Шаг 1: Проверка версии Python
    if not check_python_version():
        sys.exit(1)
    
    # Шаг 2: Установка зависимостей
    if not install_dependencies():
        sys.exit(1)
    
    # Шаг 3: Проверка установки
    if not verify_installation():
        print("\n⚠️ Некоторые модули не установлены. Попробуйте запустить скрипт снова.")
        sys.exit(1)
    
    # Шаг 4: Запуск приложения
    cli_args = sys.argv[1:] if len(sys.argv) > 1 else None
    
    # Если аргументы не переданы, показываем меню
    if not cli_args:
        cli_args = show_menu()
    
    run_application(cli_args)


if __name__ == '__main__':
    main()
