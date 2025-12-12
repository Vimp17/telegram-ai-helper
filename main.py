import os
import re
from datetime import datetime
import csv
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters

def save_to_csv(filename, summary, keywords):
    """Сохранение результатов в CSV файл"""
    csv_file = "knowledge_base.csv"
    file_exists = os.path.isfile(csv_file)
    
    with open(csv_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Имя файла", "Суммаризация", "Ключевые слова", "Дата"])
        writer.writerow([
            filename,
            summary,
            keywords,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ])
    print(f"✅ Результаты сохранены в {csv_file}")

def read_text(file_path):
    """Упрощенное чтение текста"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except:
        try:
            with open(file_path, "r", encoding="cp1251") as f:
                return f.read()
        except:
            return ""

def simple_summarize(text):
    """Простая суммаризация"""
    if len(text) <= 300:
        return text
    return text[:300] + "..."

def extract_keywords(text):
    """Простое извлечение ключевых слов"""
    words = text.lower().split()
    common_words = {"и", "в", "на", "с", "по", "для", "не", "что", "это", "как"}
    unique_words = [word for word in words if len(word) > 3 and word not in common_words]
    return ", ".join(list(set(unique_words))[:5])

def sanitize_filename(filename):
    """Очистка имени файла"""
    if not filename:
        filename = f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Удаляем недопустимые символы
    filename = re.sub(r'[<>:"/\\|?*\n\r\t]', '_', filename)
    
    # Ограничиваем длину
    if len(filename) > 100:
        filename = filename[:100]
    
    # Добавляем расширение
    if not filename.lower().endswith('.txt'):
        filename += '.txt'
    
    return filename

def handle_document(update, context):
    """Обработка документов"""
    file_path = None
    try:
        # Получаем документ
        document = update.message.document
        
        # Создаем безопасное имя файла
        original_name = document.file_name or f"document_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        safe_name = sanitize_filename(original_name)
        
        # Скачиваем файл
        os.makedirs("downloads", exist_ok=True)
        file_path = f"downloads/{safe_name}"
        
        file = context.bot.get_file(document.file_id)
        file.download(file_path)
        
        # Проверяем файл
        if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
            update.message.reply_text("❌ Файл пустой или не скачался")
            return
        
        # Читаем текст
        text = read_text(file_path)
        if not text.strip():
            update.message.reply_text("❌ Не удалось прочитать текст из файла")
            return
        
        # Оповещаем пользователя
        update.message.reply_text(f"📄 Обрабатываю файл: {safe_name}")
        
        # Простая обработка
        summary = simple_summarize(text)
        keywords = extract_keywords(text)
        
        # Сохраняем
        save_to_csv(safe_name, summary, keywords)
        
        # Отправляем результат
        response = f"""
✅ Файл обработан: {safe_name}

📊 Длина текста: {len(text)} символов

🔑 Ключевые слова:
{keywords}

📝 Краткое содержание:
{summary}
        """
        
        if len(response) > 4000:
            response = response[:4000] + "..."
        
        update.message.reply_text(response)
        
    except Exception as e:
        update.message.reply_text(f"❌ Ошибка: {str(e)}")
        print(f"Ошибка: {e}")
    finally:
        # Удаляем временный файл
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except:
                pass

def start(update, context):
    """Обработчик команды /start"""
    update.message.reply_text(
        "👋 Привет! Я бот для обработки текстовых файлов.\n\n"
        "Просто отправь мне текстовый файл (.txt), и я:\n"
        "1. 📝 Создам краткое содержание\n"
        "2. 🔑 Извлеку ключевые слова\n"
        "3. 💾 Сохраню результаты\n\n"
        "Отправь текстовый файл для начала работы!"
    )

def main():
    """Запуск бота"""
    # Вставьте ваш токен
    TOKEN = "8590051379:AAE1HfOYHZ5GPkUiwEOKvkBs6mQ5z0JBOo8"
    
    try:
        updater = Updater(TOKEN, use_context=True)
        dp = updater.dispatcher
        
        # Регистрируем обработчики
        dp.add_handler(CommandHandler("start", start))
        dp.add_handler(MessageHandler(Filters.document, handle_document))
        
        # Обработчик текстовых сообщений
        def handle_text(update, context):
            update.message.reply_text("📎 Пожалуйста, отправьте текстовый файл (.txt)")
        
        dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_text))
        
        print("🤖 Бот запущен!")
        updater.start_polling()
        updater.idle()
        
    except Exception as e:
        print(f"❌ Ошибка запуска бота: {e}")

if __name__ == "__main__":
    main()