# Proposal

## Why

Главное окно принудительно включает тему `clam`, а окна About и сообщений используют
классические `tk.Label` для иконки, заголовка, описания и значка уровня. Под темой
`clam` фон `ttk.Frame` отличается от системного фона `tk.Label`, поэтому на Windows 11
за иконкой и вокруг текста появляются светло-серые прямоугольники. В соседнем проекте
`python-image-manipulator` такого нет: его диалоги выглядят цельно, потому что фон
виджетов совпадает с фоном окна.

## What Changes

- В `AboutDialog` иконка, название, версия и описание рисуются через `ttk.Label` вместо
  `tk.Label`, поэтому их фон совпадает с `ttk.Frame` под темой `clam`.
- В `MessageDialog` значок уровня ошибки/предупреждения/информации рисуется через
  `ttk.Label` с `foreground=` вместо `tk.Label` с `fg=`.
- Ссылка на `PhotoImage` по-прежнему хранится на подписи (`logo.image`), чтобы
  изображение не пропало после сборки мусора.
- Тесты проверяют отсутствие классических `tk.Label` в обоих диалогах.
- README/CLAUDE.md уточняют единый стиль диалогов; версия повышается до 0.3.1.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `desktop-interface`: окна About и сообщений используют виджеты `ttk`, поэтому их
  фон совпадает с фоном диалога под активной темой.

## Impact

- Код: `src/docx_unlocker/dialogs.py`.
- Тесты: `tests/test_dialogs.py`.
- Документация и версия: `README.md`, `CLAUDE.md`, `src/docx_unlocker/__init__.py`,
  `src/docx_unlocker/config.py`, `pyproject.toml`.
