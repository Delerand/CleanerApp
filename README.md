# CleanerApp

A small Python desktop application for managing a list of folders and cleaning temporary files. It is designed for Windows and Linux.

The app displays folders in a table, lets users add folders, choose which ones to clean, and save or load folder lists from a settings file.

## Features

- Detects some system temporary folders and the Chrome cache.
- Adds folders through a folder picker.
- Selects folders for cleaning in a table.
- Displays folder paths and approximate sizes.
- Saves and loads folder lists.
- Built with Python and CustomTkinter.

## Important

After confirmation, the app **permanently deletes the contents of the selected folders**. Review the table and make sure the correct settings file is loaded before cleaning. The selected folder itself is not deleted.

## Run

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the app from the project directory:

```bash
python __main__.py
```

On Linux, Tkinter may also need to be installed through your system package manager if it is not included with Python.

---

# CleanerApp

Небольшое desktop-приложение на Python для управления списком папок и очистки временных файлов. Рассчитано на Windows и Linux.

Программа показывает папки в таблице, позволяет добавлять собственные, выбирать те, которые нужно очистить, и сохранять или загружать список из файла настроек.

## Возможности

- Определение некоторых системных временных папок и кэша Chrome.
- Добавление папок через диалог выбора.
- Выбор папок для очистки в таблице.
- Отображение пути и примерного размера папки.
- Сохранение и загрузка списка папок.
- Интерфейс на Python с использованием CustomTkinter.

## Важно

После подтверждения программа **безвозвратно удаляет содержимое отмеченных папок**. Перед очисткой проверьте список в таблице и убедитесь, что загружен нужный файл настроек. Сама выбранная папка не удаляется.

## Запуск

Установить зависимости:

```bash
pip install -r requirements.txt
```

Запустить приложение из папки проекта:

```bash
python __main__.py
```

На Linux для работы интерфейса также может понадобиться системный пакет Tkinter, если он не установлен вместе с Python.