# Tasks

## 1. Совместимость исходников и зависимостей с Python 3.8

- [x] 1.1 Снизить `requires-python` в `pyproject.toml` до `>=3.8`, добавить классификатор Python 3.8 и маркеры Pillow `Pillow>=10.0.0,<11; python_version < "3.9"` / `Pillow>=10.0.0; python_version >= "3.9"` в `dev` и `requirements.txt`; убрать импорт `tomllib` из `tests/test_version.py`, читая версию из `pyproject.toml` регулярным выражением; проверить `grep` по маркерам и полным прогоном тестов.
- [x] 1.2 Проверить отсутствие конструкций и API Python 3.9+ в `src`, `tests`, `tools` и `main.py` (grep и `ast.parse` с `feature_version=(3, 8)`), убедиться, что модули с встроенными generic-аннотациями имеют `from __future__ import annotations`.

## 2. Проверка обновлений выбирает устаревший ассет на Windows 7/8

- [x] 2.1 Добавить в `update_checker.py` `windows_platform_version()` и `is_legacy_windows(version=None)`, необязательный параметр `windows_version` в `pick_download_url()` и `parse_latest_release()`; выбирать ассеты с `windows7` для устаревшей Windows, без `windows7` для Windows 10/11 и страницу релиза при отсутствии подходящего ассета.
- [x] 2.2 Добавить тесты в `tests/test_update_checker.py` на Windows 7, 8, 8.1, 10, 11, отсутствие устаревшего/современного ассета, не-setup устаревший ассет, `parse_latest_release` с `windows_version`, определение версии вне Windows, отсутствие `getwindowsversion` и явное сравнение; проверить покрытие 100% ветвей.

## 3. Устаревший Windows-установщик

- [x] 3.1 Создать `packaging/windows/docx-unlocker-legacy.iss` по образцу современного скрипта с `MinVersion=6.1sp1`, `ArchitecturesAllowed=x86compatible x64compatible`, без `ArchitecturesInstallIn64BitMode` и с `OutputBaseFilename=DocxUnlocker-{#MyAppVersion}-windows7-setup`; проверить совпадение AppId, ярлыков и удаления.
- [x] 3.2 Добавить в `.github/workflows/build.yml` задание `windows-legacy` с Python 3.8.10 x86, установкой `.[dev,dnd]`, тестами `--no-cov`, PyInstaller 5.13.1, сборкой `DocxUnlocker-windows7.exe`, компиляцией устаревшего `.iss` и загрузкой артефакта `DocxUnlocker-Windows7`; обновить `release` (`needs: [build, windows-legacy]` и `artifacts/DocxUnlocker-Windows7/*setup.exe`); проверить валидность YAML.

## 4. Документация и версия

- [x] 4.1 Обновить `README.md`: устаревший установщик для Windows 7 SP1/8/8.1, современный для Windows 10/11, требования Windows 7 (KB2533623 и KB2999226), Python 3.8+, инструментарий устаревшей сборки, поведение проверки обновлений и состав релиза из пяти установщиков.
- [x] 4.2 Обновить `CLAUDE.md`: архитектура проверки обновлений, две Windows-сборки, Python 3.8, CI-задание `windows-legacy`.
- [x] 4.3 Повысить версию до `0.2.0` в `src/docx_unlocker/__init__.py`, `config.AppConfig.version`, `pyproject.toml` и `README.md`; проверить совпадение тестом.

## 5. Проверка и выпуск

- [x] 5.1 Выполнить `openspec validate --strict support-windows-7-8`, полный набор `pytest` с покрытием 100%, проверку синтаксиса под Python 3.8 и `ast.parse`; убедиться, что всё проходит.
- [x] 5.2 Закоммитить и запушить ветку, влить в `main`, поставить тег `v0.2.0`, дождаться CI и релиза; при зависании задания macOS перезапускать только его через минуту ожидания; заархивировать изменение в OpenSpec и обновить журнал задачи.
