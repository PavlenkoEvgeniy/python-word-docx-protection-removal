# Proposal

## Why

Главная кнопка **Remove Protection** («Снять защиту») запускает удаление защиты, но
выглядит как обычная текстовая кнопка. В соседнем проекте
`python-pdf-password-remover` кнопка обработки получила значок открытого замка перед
текстом, который сразу делает действие узнаваемым. Нужно повторить то же оформление в
DOCX Unlocker.

## What Changes

- `tools/generate_icon.py` дополнительно рисует 24×24 PNG открытого замка с прозрачным
  фоном в цвете шапки документа (`#059669`) и сохраняет его как
  `src/docx_unlocker/unlock.png`.
- `src/docx_unlocker/icon.py` получает общий поиск ресурсов пакета
  `package_asset_path()`, путь `process_icon_path()` и загрузчик
  `load_process_icon()` на нативном `tk.PhotoImage`; при ошибке загрузки возвращается
  `None` без падения.
- `src/docx_unlocker/ui.py` показывает значок слева от текста кнопки обработки
  (`image` + `compound="left"`), хранит ссылку на изображение на главном окне
  (`self._process_icon`) и при неудачной загрузке создаёт кнопку только с текстом.
- `unlock.png` объявляется в `[tool.setuptools.package-data]` и попадает в замороженные
  сборки через `--collect-data=docx_unlocker`.
- Тесты проверяют наличие и путь ресурса, загрузку значка 24×24, наличие значка на
  кнопке и запасной вариант без значка.
- Документация (README, CLAUDE.md, GLOSSARY.md) упоминает значок кнопки; версия
  повышается до 0.3.0.

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `desktop-interface`: кнопка «Снять защиту» показывает значок открытого замка перед
  текстом; при недоступности значка кнопка остаётся с текстом.
- `desktop-distribution`: скрипт генерации иконок создаёт и встраивает в пакет
  `src/docx_unlocker/unlock.png`.

## Impact

- Код: `src/docx_unlocker/icon.py`, `src/docx_unlocker/ui.py`,
  `tools/generate_icon.py`, новый ресурс `src/docx_unlocker/unlock.png`.
- Упаковка: `pyproject.toml` (`package-data`).
- Тесты: `tests/test_icon.py`, `tests/test_helpers.py`, `tests/test_ui.py`.
- Документация и версия: `README.md`, `CLAUDE.md`, `GLOSSARY.md`,
  `src/docx_unlocker/__init__.py`, `src/docx_unlocker/config.py`, `pyproject.toml`.
