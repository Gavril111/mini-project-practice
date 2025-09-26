"""
log_processor.py — простой обработчик логов
Считает количество записей разных уровней (INFO, WARNING, ERROR).
"""

from collections import defaultdict

def process_logs(file_path: str) -> dict:
    """
    Читает файл логов и возвращает статистику по уровням.
    :param file_path: путь к файлу логов
    :return: словарь {уровень: количество}
    """
    counts = defaultdict(int)

    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():  # пропускаем пустые строки
                level = line.split()[0]  # первое слово в строке
                counts[level] += 1

    return dict(counts)


if __name__ == "__main__":
    log_file = "logs.txt"
    stats = process_logs(log_file)
    print("Статистика по логам:")
    for level, count in stats.items():
        print(f"{level}: {count}")
