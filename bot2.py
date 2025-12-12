import os
import re
import json
from datetime import datetime
import csv
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters

# Импорт функций
from summarization import read_text, summarize_and_extract
from gsheets import save_to_gsheets, init_gsheets

# Импорт для проверки поддержки форматов
try:
    import docx
    DOCX_SUPPORTED = True
except ImportError:
    DOCX_SUPPORTED = False

try:
    import PyPDF2
    PDF_SUPPORTED = True
except ImportError:
    PDF_SUPPORTED = False

def load_config():
    """Загрузка конфигурации из config.json"""
    config_file = "config.json"
    
    if not os.path.exists(config_file):
        print(f"❌ Файл конфигурации {config_file} не найден!")
        return None
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        if "telegram_token" not in config:
            print("❌ В config.json отсутствует поле 'telegram_token'")
            return None
        
        print(f"✅ Конфигурация загружена из {config_file}")
        return config
        
    except json.JSONDecodeError as e:
        print(f"❌ Ошибка чтения config.json: {e}")
        return None
    except Exception as e:
        print(f"❌ Ошибка загрузки конфигурации: {e}")
        return None

def save_to_csv(filename, uploader, summary, keywords, file_type):
    """Сохранение результатов в CSV файл"""
    csv_file = "knowledge_base.csv"
    file_exists = os.path.isfile(csv_file)
    
    with open(csv_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Имя файла", "Загрузил", "Суммаризация", "Ключевые слова", "Дата", "Тип файла"])
        writer.writerow([
            filename,
            uploader,
            summary,
            keywords,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            file_type
        ])
    print(f"✅ Результаты сохранены в {csv_file}")

def sanitize_filename(filename):
    """Очистка имени файла"""
    if not filename:
        filename = f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Удаляем недопустимые символы
    invalid_chars = '<>:"/\\|?*\n\r\t'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Удаляем множественные пробелы и подчеркивания
    filename = re.sub(r'\s+', ' ', filename)
    filename = re.sub(r'_+', '_', filename)
    
    # Ограничиваем длину
    if len(filename) > 150:
        name, ext = os.path.splitext(filename)
        if len(ext) > 10:
            ext = ''
        filename = name[:150-len(ext)] + ext
    
    return filename.strip()

def get_user_info(user):
    """Получение информации о пользователе"""
    if user.username:
        return f"@{user.username}"
    elif user.first_name:
        if user.last_name:
            return f"{user.first_name} {user.last_name}"
        else:
            return user.first_name
    else:
        return "Анонимный пользователь"

def get_file_type(filename):
    """Определение типа файла по расширению"""
    ext = os.path.splitext(filename)[1].lower()
    
    file_types = {
        '.txt': 'Текст',
        '.docx': 'Word',
        '.doc': 'Word (старый)',
        '.pdf': 'PDF',
        '.md': 'Markdown',
        '.rtf': 'RTF'
    }
    
    return file_types.get(ext, 'Документ')

def handle_document(update, context):
    """Обработка документов из Telegram"""
    file_path = None
    try:
        # Получаем информацию о файле
        document = update.message.document
        
        # Получаем имя пользователя
        user = update.message.from_user
        uploader = get_user_info(user)
        
        # Получаем оригинальное имя файла
        original_filename = document.file_name or f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Определяем тип файла
        file_type = get_file_type(original_filename)
        
        # Создаем безопасное имя файла
        safe_filename = sanitize_filename(original_filename)
        
        # Проверяем расширение файла
        supported_extensions = ['.txt', '.doc', '.docx', '.pdf', '.md', '.rtf']
        ext = os.path.splitext(original_filename)[1].lower()
        
        if ext not in supported_extensions:
            update.message.reply_text(
                f"❌ Неподдерживаемый формат файла: {ext}\n\n"
                f"📁 Поддерживаемые форматы:\n"
                f"• .txt - Текстовые файлы\n"
                f"• .doc/.docx - Документы Word\n"
                f"• .pdf - PDF документы\n"
                f"• .md - Markdown файлы\n"
                f"• .rtf - Rich Text Format"
            )
            return
        
        # Создаем папку для загрузок
        os.makedirs("downloads", exist_ok=True)
        file_path = os.path.join("downloads", safe_filename)
        
        # Скачиваем файл
        update.message.reply_text(f"📥 Скачиваю файл: {safe_filename}")
        file = context.bot.get_file(document.file_id)
        file.download(file_path)
        
        # Проверяем файл
        if not os.path.exists(file_path):
            update.message.reply_text("❌ Файл не был скачан!")
            return
        
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            update.message.reply_text("❌ Файл пустой!")
            if os.path.exists(file_path):
                os.remove(file_path)
            return
        
        # Читаем текст из файла
        update.message.reply_text(f"📖 Читаю файл ({file_type})...")
        text = read_text(file_path)
        
        if not text or not text.strip():
            update.message.reply_text("❌ Не удалось извлечь текст из файла или файл пустой")
            return
        
        # Проверяем длину текста
        if len(text) < 50:
            update.message.reply_text("❌ Текст слишком короткий (меньше 50 символов)")
            return
        
        # Обрабатываем текст
        update.message.reply_text(f"🔍 Анализирую текст ({len(text)} символов)...")
        summary, keywords = summarize_and_extract(text)
        
        # Сохраняем в CSV
        save_to_csv(safe_filename, uploader, summary, keywords, file_type)
        
        # Сохраняем в Google Sheets
        gsheets_success = False
        if os.path.exists('credentials.json'):
            try:
                # ПРАВИЛЬНЫЙ ВЫЗОВ С 5 АРГУМЕНТАМИ:
                gsheets_success = save_to_gsheets(safe_filename, uploader, summary, keywords, file_type)
                if gsheets_success:
                    print("✅ Данные сохранены в Google Sheets")
                else:
                    print("❌ Не удалось сохранить в Google Sheets")
            except Exception as e:
                print(f"❌ Ошибка при сохранении в Google Sheets: {e}")
                gsheets_success = False
        
        # Формируем ответ
        response = f"""
✅ Файл успешно обработан!

📋 Информация:
• Файл: {safe_filename}
• Тип: {file_type}
• Размер: {file_size:,} байт
• Текст: {len(text):,} символов
• Загрузил: {uploader}
• Google Sheets: {'✅' if gsheets_success else '❌'}

🔑 Ключевые слова:
{keywords}

📝 Краткое содержание:
{summary}
"""
        
        # Обрезаем если слишком длинный
        if len(response) > 4000:
            response = response[:4000] + "..."
        
        update.message.reply_text(response)
        
    except Exception as e:
        error_msg = f"❌ Ошибка обработки: {str(e)[:1000]}"
        print(f"Ошибка: {e}")
        import traceback
        traceback.print_exc()
        update.message.reply_text(error_msg)
        
    finally:
        # Удаляем временный файл
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                print(f"Временный файл удален: {file_path}")
            except Exception as e:
                print(f"Ошибка при удалении файла: {e}")

def start(update, context):
    """Обработчик команды /start"""
    update.message.reply_text(
        "👋 Привет! Я бот для обработки текстовых файлов.\n\n"
        "📁 Поддерживаемые форматы:\n"
        "• .txt - Текстовые файлы\n"
        "• .doc/.docx - Документы Word\n"
        "• .pdf - PDF документы\n"
        "• .md - Markdown файлы\n\n"
        "📊 Я умею:\n"
        "• 📝 Создавать краткое содержание\n"
        "• 🔑 Извлекать ключевые слова\n"
        "• 💾 Сохранять в CSV файл\n"
        "• 📊 Записывать в Google Sheets\n\n"
        "Просто отправь мне файл для обработки!"
    )

def help_command(update, context):
    """Обработчик команды /help"""
    update.message.reply_text(
        "📚 Доступные команды:\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать это сообщение\n"
        "/stats - Показать статистику обработки\n"
        "/gsheets - Проверить подключение к Google Sheets\n"
        "/formats - Показать поддерживаемые форматы\n\n"
        "📄 Просто отправьте текстовый файл для обработки."
    )

def show_formats(update, context):
    """Показать поддерживаемые форматы"""
    update.message.reply_text(
        "📁 Поддерживаемые форматы файлов:\n\n"
        "✅ Текстовые файлы:\n"
        "• .txt - Обычный текст\n"
        "• .md - Markdown\n"
        "• .rtf - Rich Text Format\n\n"
        "✅ Документы Word:\n"
        "• .docx - Word 2007+\n"
        "• .doc - Word 97-2003 (базовая поддержка)\n\n"
        "✅ PDF документы:\n"
        "• .pdf - PDF файлы\n\n"
        "⚠️ Для работы с .docx и .pdf установите:\n"
        "pip install python-docx PyPDF2\n\n"
        "Просто отправьте файл в одном из этих форматов!"
    )

def show_stats(update, context):
    """Показать статистику обработки"""
    try:
        csv_count = 0
        if os.path.exists("knowledge_base.csv"):
            with open("knowledge_base.csv", "r", encoding="utf-8") as f:
                lines = f.readlines()
                csv_count = len(lines) - 1
        
        # Проверяем наличие конфигурации
        config = load_config()
        has_token = config and "telegram_token" in config
        has_sheets_id = config and "spreadsheet_id" in config
        
        update.message.reply_text(
            f"📊 Статистика обработки:\n"
            f"• Файлов в CSV: {csv_count}\n"
            f"• Telegram Bot: {'✅ Настроен' if has_token else '❌ Не настроен'}\n"
            f"• Google Sheets: {'✅ Настроен' if has_sheets_id else '❌ Не настроен'}\n"
            f"• Поддержка .docx: {'✅' if DOCX_SUPPORTED else '❌ (pip install python-docx)'}\n"
            f"• Поддержка .pdf: {'✅' if PDF_SUPPORTED else '❌ (pip install PyPDF2)'}"
        )
    except Exception as e:
        update.message.reply_text(f"❌ Ошибка получения статистики: {e}")

def check_gsheets(update, context):
    """Проверить подключение к Google Sheets"""
    from gsheets import gsheets_manager
    
    if not os.path.exists('credentials.json'):
        update.message.reply_text(
            "❌ Файл credentials.json не найден.\n\n"
            "Для настройки Google Sheets:\n"
            "1. Создайте сервисный аккаунт в Google Cloud Console\n"
            "2. Скачайте JSON ключ как 'credentials.json'\n"
            "3. Предоставьте доступ к таблице email сервисного аккаунта"
        )
        return
    
    if gsheets_manager and gsheets_manager.spreadsheet:
        try:
            # Пробуем прочитать первую строку
            data = gsheets_manager.get_all_data()
            update.message.reply_text(
                f"✅ Google Sheets подключен\n"
                f"• Таблица: {gsheets_manager.spreadsheet.title}\n"
                f"• Записей в таблице: {len(data)}"
            )
        except Exception as e:
            update.message.reply_text(f"❌ Ошибка подключения к Google Sheets: {e}")
    else:
        update.message.reply_text("❌ Google Sheets не инициализирован")

def main():
    """Запуск бота"""
    
    # Загружаем конфигурацию
    config = load_config()
    if not config:
        print("❌ Не удалось загрузить конфигурацию. Бот не может быть запущен.")
        return
    
    # Получаем токен из конфигурации
    TOKEN = config.get("telegram_token")
    if not TOKEN or TOKEN == "ВАШ_ТОКЕН_БОТА":
        print("❌ Токен бота не найден или неверен в конфигурации")
        return
    
    # Получаем ID таблицы из конфигурации
    spreadsheet_id = config.get("spreadsheet_id")
    
    try:
        # Инициализация Google Sheets
        print("🔧 Инициализация Google Sheets...")
        if os.path.exists('credentials.json') and spreadsheet_id and spreadsheet_id != "ВАШ_GOOGLE_SHEETS_ID":
            init_gsheets(spreadsheet_id=spreadsheet_id)
        else:
            print("⚠️ Google Sheets отключен")
        
        # Проверяем поддержку форматов
        if DOCX_SUPPORTED:
            print("✅ Поддержка .docx: установлена")
        else:
            print("⚠️ Поддержка .docx: не установлена (pip install python-docx)")
        
        if PDF_SUPPORTED:
            print("✅ Поддержка .pdf: установлена")
        else:
            print("⚠️ Поддержка .pdf: не установлена (pip install PyPDF2)")
        
        # Запуск бота
        updater = Updater(TOKEN, use_context=True)
        dp = updater.dispatcher
        
        # Регистрируем обработчики команд
        dp.add_handler(CommandHandler("start", start))
        dp.add_handler(CommandHandler("help", help_command))
        dp.add_handler(CommandHandler("stats", show_stats))
        dp.add_handler(CommandHandler("gsheets", check_gsheets))
        dp.add_handler(CommandHandler("formats", show_formats))
        
        # Обработчик документов
        dp.add_handler(MessageHandler(Filters.document, handle_document))
        
        # Обработчик текстовых сообщений
        def handle_text(update, context):
            update.message.reply_text(
                "📎 Пожалуйста, отправьте текстовый файл для обработки\n"
                "Поддерживаются: .txt, .doc, .docx, .pdf, .md\n\n"
                "Или используйте команды:\n"
                "/start - начать работу\n"
                "/help - помощь\n"
                "/stats - статистика\n"
                "/gsheets - проверка Google Sheets\n"
                "/formats - поддерживаемые форматы"
            )
        
        dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text))
        
        print("🤖 Бот запущен!")
        print("📁 Поддерживаемые форматы: .txt, .doc, .docx, .pdf, .md")
        print("📊 Google Sheets: настроен" if os.path.exists('credentials.json') else "📊 Google Sheets: не настроен")
        print("\nОтправьте боту файл для обработки...")
        
        updater.start_polling()
        updater.idle()
        
    except Exception as e:
        print(f"❌ Ошибка запуска бота: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()