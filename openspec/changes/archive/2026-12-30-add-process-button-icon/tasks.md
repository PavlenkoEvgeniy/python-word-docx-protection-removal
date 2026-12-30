# Tasks

## 1. Значок кнопки обработки

- [x] 1.1 Добавить в `tools/generate_icon.py` генерацию 24×24 PNG открытого замка `src/docx_unlocker/unlock.png`, объявить его в `[tool.setuptools.package-data]` и перегенерировать ресурсы через `make icon`.
- [x] 1.2 Добавить в `icon.py` `package_asset_path()`, `process_icon_path()` и `load_process_icon()` с возвратом `None` при ошибке загрузки.
- [x] 1.3 Подключить значок к кнопке обработки в `ui.py` (`self._process_icon`, `image`, `compound="left"`) с запасным вариантом «только текст».
- [x] 1.4 Добавить тесты: путь и загрузка `unlock.png` 24×24, ошибка загрузки, кнопка со значком и без значка, русская подпись кнопки.

## 2. Документация, версия и проверка

- [x] 2.1 Обновить `README.md`, `CLAUDE.md` и `GLOSSARY.md` (значок кнопки, генерация `unlock.png`) и повысить версию до 0.3.0 в `__init__.py`, `config.py`, `pyproject.toml` и README.
- [x] 2.2 Выполнить `openspec validate --strict add-process-button-icon` и полный `pytest` с покрытием 100% ветвей.
- [x] 2.3 Закоммитить и запушить ветку, влить в `main`, поставить тег `v0.3.0`, дождаться CI и релиза; заархивировать изменение и обновить журнал задачи.
