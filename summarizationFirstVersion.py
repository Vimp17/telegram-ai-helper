import re
from collections import Counter
import os

# Импорт библиотек для разных форматов (опциональные)
try:
    import docx
    DOCX_SUPPORTED = True
except ImportError:
    DOCX_SUPPORTED = False
    print("⚠️ python-docx не установлен. .docx файлы не будут поддерживаться.")

try:
    import PyPDF2
    PDF_SUPPORTED = True
except ImportError:
    PDF_SUPPORTED = False
    print("⚠️ PyPDF2 не установлен. .pdf файлы не будут поддерживаться.")

def read_text(file_path):
    """Чтение текста из файлов разных форматов"""
    if not os.path.exists(file_path):
        return ""
    
    ext = os.path.splitext(file_path)[1].lower()
    
    try:
        if ext == '.txt':
            return read_txt(file_path)
        elif ext == '.md':
            return read_md(file_path)
        elif ext == '.docx' and DOCX_SUPPORTED:
            return read_docx(file_path)
        elif ext == '.pdf' and PDF_SUPPORTED:
            return read_pdf(file_path)
        elif ext == '.doc':
            return read_doc(file_path)
        else:
            # Пробуем прочитать как обычный текст
            return read_txt(file_path)
    except Exception as e:
        print(f"Ошибка чтения файла {file_path}: {e}")
        return ""

def read_txt(file_path):
    """Чтение обычного текстового файла"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        # Пробуем другие кодировки
        try:
            with open(file_path, "r", encoding="cp1251") as f:
                return f.read()
        except:
            try:
                with open(file_path, "r", encoding="utf-8-sig") as f:
                    return f.read()
            except:
                return ""
    except Exception as e:
        print(f"Ошибка чтения txt файла: {e}")
        return ""

def read_md(file_path):
    """Чтение Markdown файла"""
    text = read_txt(file_path)
    if text:
        # Удаляем markdown разметку для чистого текста
        text = re.sub(r'#{1,6}\s*', '', text)  # Заголовки
        text = re.sub(r'\*{1,2}(.*?)\*{1,2}', r'\1', text)  # Жирный/курсив
        text = re.sub(r'`{1,3}(.*?)`{1,3}', r'\1', text)  # Код
        text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)  # Ссылки
        text = re.sub(r'!\[.*?\]\(.*?\)', '', text)  # Картинки
    return text

def read_docx(file_path):
    """Чтение DOCX файла"""
    if not DOCX_SUPPORTED:
        return "Формат .docx не поддерживается (установите python-docx)"
    
    try:
        doc = docx.Document(file_path)
        text = []
        for paragraph in doc.paragraphs:
            text.append(paragraph.text)
        return '\n'.join(text)
    except Exception as e:
        print(f"Ошибка чтения docx файла: {e}")
        return ""

def read_pdf(file_path):
    """Чтение PDF файла"""
    if not PDF_SUPPORTED:
        return "Формат .pdf не поддерживается (установите PyPDF2)"
    
    try:
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text()
        return text
    except Exception as e:
        print(f"Ошибка чтения pdf файла: {e}")
        return ""

def read_doc(file_path):
    """Попытка чтения старых DOC файлов (базовая поддержка)"""
    try:
        # Пробуем прочитать как бинарный файл и извлечь текст
        with open(file_path, 'rb') as f:
            content = f.read()
            # Пытаемся найти текст в бинарных данных
            # Это очень базовый метод, для .doc лучше использовать библиотеки
            text = ""
            for chunk in content.split(b'\x00'):
                try:
                    chunk_str = chunk.decode('utf-8', errors='ignore')
                    if len(chunk_str) > 3 and any(c.isalpha() for c in chunk_str):
                        text += chunk_str + " "
                except:
                    pass
        return text.strip()
    except Exception as e:
        print(f"Ошибка чтения doc файла: {e}")
        return ""

def summarize_text_russian(text, max_sentences=3):
    """Простая суммаризация для русского текста"""
    if not text or len(text) < 50:
        return "Текст слишком короткий для суммаризации"
    
    # Разбиваем текст на предложения
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if len(sentences) <= max_sentences:
        return text
    
    # Берем важные предложения
    important_sentences = []
    
    if sentences:
        important_sentences.append(sentences[0])
    
    if len(sentences) > 2:
        middle_index = len(sentences) // 2
        important_sentences.append(sentences[middle_index])
    
    if len(sentences) > 1:
        important_sentences.append(sentences[-1])
    
    important_sentences = important_sentences[:max_sentences]
    
    summary = ". ".join(important_sentences)
    if not summary.endswith('.'):
        summary += '.'
    
    return summary

def extract_keywords_russian(text, top_n=5):
    """Извлечение ключевых слов для русского текста"""
    russian_stopwords = {
        'и', 'в', 'на', 'с', 'по', 'для', 'не', 'что', 'это', 'как', 'а',
        'но', 'или', 'у', 'от', 'до', 'же', 'бы', 'ли', 'только', 'он',
        'она', 'оно', 'они', 'мы', 'вы', 'вас', 'их', 'его', 'ее', 'им',
        'то', 'из', 'к', 'я', 'ты', 'все', 'так', 'еще', 'уже', 'ну', 'за',
        'мне', 'меня', 'мной', 'мой', 'моя', 'мое', 'мои', 'твой', 'твоя',
        'твое', 'твои', 'наш', 'наша', 'наше', 'наши', 'ваш', 'ваша',
        'ваше', 'ваши', 'свой', 'своя', 'свое', 'свои'
    }
    
    words = re.findall(r'\b[а-яёА-ЯЁ]{3,}\b', text.lower())
    filtered_words = [word for word in words if word not in russian_stopwords]
    
    if not filtered_words:
        return "Ключевые слова не найдены"
    
    word_freq = Counter(filtered_words)
    top_words = word_freq.most_common(top_n)
    keywords = ", ".join([word for word, freq in top_words])
    
    return keywords

def summarize_and_extract(text):
    """Генерация краткого содержания и ключевых слов"""
    text = text.strip()
    
    if not text or len(text) < 50:
        return "Текст слишком короткий для суммаризации", "Текст короткий"
    
    summary = summarize_text_russian(text)
    keywords = extract_keywords_russian(text)
    
    return summary, keywords