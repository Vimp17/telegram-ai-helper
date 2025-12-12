import os
from datetime import datetime
import csv


def save_to_csv(filename, summary, keywords):
    """Сохранение результатов в CSV файл"""
    csv_file = "knowledge_base.csv"
    file_exists = os.path.isfile(csv_file)
    
    with open(csv_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        # Записываем заголовки, если файл новый
        if not file_exists:
            writer.writerow(["Имя файла", "Суммаризация", "Ключевые слова", "Дата"])
        # Записываем данные
        writer.writerow([
            filename,
            summary,
            keywords,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ])