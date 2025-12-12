# 🤖 Telegram AI Summarizer Bot

Бот для автоматической суммаризации текстовых файлов с использованием AI и сохранением результатов в Google Sheets.

## 🚀 Возможности

- 📁 **Поддержка форматов**: TXT, DOCX, PDF, MD, DOC
- 🤖 **AI-суммаризация**: Использует модели Hugging Face для качественного сжатия текста
- 📊 **Google Sheets**: Автоматическое сохранение результатов в таблицу
- 🔑 **Ключевые слова**: Автоматическое извлечение ключевых слов
- 👤 **Отслеживание**: Запись информации о загрузившем пользователе
- 💾 **Локальное хранение**: Сохранение в CSV файл

## 📋 Требования

- Telegram Bot Token
- Google Sheets API (опционально)

## ⚙️ Установка

### 1. Клонирование репозитория
```bash
git clone https://github.com/ваш-username/telegram-ai-summarizer-bot.git
cd telegram-ai-summarizer-bot
```
2. Установка зависимостей
```bash
pip install -r requirements.txt
```
3. Настройка конфигурации
Создайте файл config.json:
```
json
{
    "telegram_token": "ВАШ_ТЕЛЕГРАМ_ТОКЕН",
    "spreadsheet_id": "ВАШ_GOOGLE_SHEETS_ID"
}
```
4. Настройка Google Sheets (опционально)
Создайте сервисный аккаунт в Google Cloud Console

Скачайте JSON ключ как credentials.json

Предоставьте доступ к таблице email сервисного аккаунта


Команды бота:
/start - Начало работы

/help - Помощь

/stats - Статистика обработки

/gsheets - Проверка Google Sheets

/formats - Поддерживаемые форматы

