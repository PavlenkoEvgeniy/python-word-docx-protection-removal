# Proposal

## Why

Приложение сейчас собирает Windows-установщик на Python 3.14, который работает только на
Windows 10 и 11. Пользователи на Windows 7 SP1 и Windows 8/8.1 не могут установить или
запустить программу, а установщик отклоняет их из-за `MinVersion=10.0`. Для поддержки
этих систем нужна отдельная устаревшая сборка при сохранении современной для Windows
10/11.

## What Changes

- Второй Windows-установщик для Windows 7 SP1, 8 и 8.1 из Python 3.8.10 (32 бита),
  работающий и на 32-, и на 64-битных устаревших Windows. Он публикуется как
  `DocxUnlocker-<version>-windows7-setup.exe` и использует PyInstaller 5.13.1 —
  последнюю ветку, чей загрузчик поддерживает Windows 7.
- Существующий `DocxUnlocker-<version>-windows-setup.exe` остаётся для Windows 10 и 11
  (Python 3.14, 64 бита) и требует Windows 10.
- Требование Python снижается до 3.8, исходники, тесты и метаданные зависимостей
  остаются совместимыми с Python 3.8, чтобы устаревшая сборка делалась из того же
  дерева.
- Проверка обновлений определяет поколение Windows и предлагает соответствующий
  установщик: `windows7-setup.exe` на Windows 7/8/8.1, `windows-setup.exe` на Windows
  10/11 и страницу релиза, если нужного ассета нет.
- Новое CI-задание запускает тесты и собирает устаревший установщик на Python 3.8.10
  x86; задание релиза публикует оба Windows-установщика вместе с Linux- и
  macOS-пакетами.
- README и CLAUDE.md дополняются поддерживаемыми версиями Windows, требованиями
  Windows 7 (SP1, KB2533623, Universal C Runtime KB2999226) и шагами сборки.
- Версия повышается до 0.2.0.

## Capabilities

### New Capabilities

- `windows-compatibility`: поддерживаемые поколения Windows, два варианта установщика и
  их содержимое, совместимость исходников с Python 3.8 и выбор установщика в проверке
  обновлений под запущенную версию Windows.

### Modified Capabilities

- `update-check`: выбор Windows-ассета теперь зависит от поколения Windows
  (`windows7-setup.exe` на 7/8/8.1, `windows-setup.exe` на 10/11, страница релиза при
  отсутствии подходящего ассета).
- `desktop-distribution`: CI собирает и публикует второй Windows-установщик для
  Windows 7/8/8.1, современный установщик требует Windows 10, релиз содержит пять
  установщиков.

## Impact

- Код: `update_checker.py` получает определение версии Windows и выбор устаревшего
  ассета; `tests/test_version.py` перестаёт зависеть от `tomllib` (Python 3.11+).
- Упаковка: новый `packaging/windows/docx-unlocker-legacy.iss`; существующий
  `docx-unlocker.iss` остаётся для Windows 10/11.
- CI: `.github/workflows/build.yml` добавляет задание `windows-legacy` (Python 3.8.10
  x86, PyInstaller 5.13.1) и публикует его установщик в релизе.
- Зависимости: `pyproject.toml` требует Python >=3.8 и ограничивает Pillow `<11` на
  Python 3.8; `requirements.txt` согласован.
- Документация: README (таблица скачивания, требования Windows 7, таблица сборки) и
  CLAUDE.md.
- Версия: 0.1.0 → 0.2.0.
