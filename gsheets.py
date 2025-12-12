import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import os
import json
import traceback

class GoogleSheetsManager:
    def __init__(self, credentials_file=None, spreadsheet_id=None):
        self.credentials_file = credentials_file or 'credentials.json'
        self.spreadsheet_id = spreadsheet_id
        self.client = None
        self.spreadsheet = None
        self.worksheet = None
        self.connected = False
        
        # Загружаем ID таблицы из config.json если не передан
        if not self.spreadsheet_id:
            self.spreadsheet_id = self._get_spreadsheet_id_from_config()
    
    def _get_spreadsheet_id_from_config(self):
        """Получение ID таблицы из config.json"""
        config_file = 'config.json'
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    return config.get('spreadsheet_id')
            except:
                pass
        return None
    
    def connect(self):
        """Подключение к Google Sheets"""
        try:
            # Проверяем файлы
            if not os.path.exists(self.credentials_file):
                print(f"❌ Файл {self.credentials_file} не найден")
                return False
            
            if not self.spreadsheet_id:
                print("❌ Не указан spreadsheet_id в config.json")
                return False
            
            # Область доступа
            scope = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive.file'
            ]
            
            # Авторизация
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_file, scope
            )
            
            self.client = gspread.authorize(credentials)
            
            # Открываем таблицу
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
            self.worksheet = self.spreadsheet.sheet1
            
            # Подготавливаем заголовки
            self._prepare_headers()
            
            self.connected = True
            print(f"✅ Подключено к Google Sheets: {self.spreadsheet.title}")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка подключения к Google Sheets: {type(e).__name__}: {str(e)}")
            return False
    
    def _prepare_headers(self):
        """Подготовка заголовков таблицы"""
        try:
            all_values = self.worksheet.get_all_values()
            
            # Если таблица пустая или нет нужных заголовков
            if not all_values or len(all_values[0]) < 5:
                # Определяем текущие заголовки
                if all_values:
                    current_headers = all_values[0]
                else:
                    current_headers = []
                
                # Определяем какие заголовки нужны
                required_headers = ["Имя файла", "Загрузил", "Суммаризация", "Ключевые слова", "Дата обработки", "Тип файла"]
                
                # Если заголовки отличаются, обновляем их
                if current_headers != required_headers:
                    # Очищаем весь лист
                    self.worksheet.clear()
                    # Добавляем новые заголовки
                    self.worksheet.append_row(required_headers)
                    print("✅ Добавлены заголовки в таблицу")
            else:
                print(f"✅ Заголовки уже присутствуют: {all_values[0]}")
                
        except Exception as e:
            print(f"⚠️ Ошибка при подготовке заголовков: {e}")
    
    def append_data(self, filename, uploader, summary, keywords, file_type):
        """Добавление данных в таблицу"""
        if not self.connected:
            if not self.connect():
                return False
        
        try:
            # Подготавливаем данные
            data = [
                filename[:100],      # Имя файла
                uploader[:50],       # Кто загрузил
                summary[:500],       # Суммаризация
                keywords[:200],      # Ключевые слова
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),  # Дата
                file_type            # Тип файла
            ]
            
            # Добавляем строку
            self.worksheet.append_row(data)
            
            # Получаем номер добавленной строки
            all_values = self.worksheet.get_all_values()
            row_number = len(all_values)
            
            print(f"✅ Данные добавлены в Google Sheets (строка {row_number})")
            return True
            
        except Exception as e:
            print(f"❌ Ошибка записи в Google Sheets: {type(e).__name__}")
            print(f"Детали: {str(e)}")
            traceback.print_exc()
            return False
    
    def get_all_data(self):
        """Получение всех данных из таблицы"""
        if not self.connected:
            if not self.connect():
                return []
        
        try:
            return self.worksheet.get_all_records()
        except Exception as e:
            print(f"❌ Ошибка чтения данных: {e}")
            return []

# Глобальный экземпляр
gsheets_manager = None

def init_gsheets(credentials_file='credentials.json', spreadsheet_id=None):
    """Инициализация Google Sheets"""
    global gsheets_manager
    
    try:
        print("🔧 Инициализация Google Sheets...")
        
        gsheets_manager = GoogleSheetsManager(credentials_file, spreadsheet_id)
        success = gsheets_manager.connect()
        
        if success:
            print("✅ Google Sheets готов к работе")
            return True
        else:
            print("❌ Google Sheets не настроен")
            return False
            
    except Exception as e:
        print(f"❌ Критическая ошибка инициализации: {e}")
        return False

def save_to_gsheets(filename, uploader, summary, keywords, file_type):
    """Сохранение данных в Google Sheets"""
    global gsheets_manager
    
    if not gsheets_manager:
        if not init_gsheets():
            return False
    
    return gsheets_manager.append_data(filename, uploader, summary, keywords, file_type)