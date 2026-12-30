# desktop-distribution Specification

## Purpose

Собственная иконка приложения, окно About, установщики для Windows, Linux и macOS и
автоматическая сборка и публикация релизов.

## Requirements

### Requirement: Иконка приложения

Приложение SHALL иметь общую иконку: PNG для окна, окна About и Linux-установщика, ICO
для Windows, ICNS для macOS. Иконка и значок кнопки обработки SHALL генерироваться
`tools/generate_icon.py` (Pillow только для разработки) и включаться в пакет как
`icon.png` и `unlock.png`; во время работы PNG MUST загружаться средствами Tk.

#### Scenario: Иконка окна

- **WHEN** приложение запускается из исходников или из замороженной сборки
- **THEN** иконка окна загружается из встроенного PNG
- **AND** иконка остаётся доступной, пока живо окно

#### Scenario: Генерация иконки

- **WHEN** выполняется `python tools/generate_icon.py`
- **THEN** обновляются `assets/icon.{png,ico,icns}`, `src/docx_unlocker/icon.png`,
  `src/docx_unlocker/unlock.png` (24×24) и `packaging/linux/docx-unlocker.png`

#### Scenario: Значок кнопки обработки в пакете

- **WHEN** приложение запускается из исходников или из замороженной сборки
- **THEN** значок кнопки загружается из `unlock.png` в каталоге пакета
  (`sys._MEIPASS/docx_unlocker/` в замороженной сборке)

### Requirement: Окно About

Меню Help → About SHALL открывать модальное окно с иконкой, названием приложения,
версией, лицензией MIT, копирайтом, автором, email и описанием, а также кнопкой Close.
Окно SHALL быть центрировано над главным окном и закрываться по Escape и Close.

#### Scenario: Открытие окна About

- **WHEN** пользователь выбирает Help → About
- **THEN** показывается окно About с версией приложения и кнопкой Close
- **AND** по Escape или Close окно закрывается

#### Scenario: Иконка недоступна

- **WHEN** иконку не удалось загрузить
- **THEN** окно About всё равно открывается без изображения

### Requirement: Установщики и релиз

CI SHALL запускать тесты на Ubuntu, Windows и macOS с Python 3.14, собирать
PyInstaller-сборки и публиковать установщики: Linux `.deb` и `.rpm`, Windows
`setup.exe` (Inno Setup), macOS `.dmg`. Пуш тега `v*` SHALL создавать GitHub Release с
этими установщиками. Установщики SHALL быть неподписанными; README SHALL
предупреждать о предупреждениях SmartScreen/Gatekeeper. В релиз MUST попадать только
установщики, без сырых бинарников и внутренностей `.app`.

#### Scenario: Сборка по тегу

- **WHEN** в репозиторий пушится тег `v0.1.0`
- **THEN** запускается сборка на трёх ОС
- **AND** релиз содержит `.deb`, `.rpm`, `setup.exe` и `.dmg`

#### Scenario: Обычный коммит

- **WHEN** изменения пушатся в `main` без тега
- **THEN** выполняются тесты и сборка установщиков
- **AND** релиз не создаётся

### Requirement: Согласованность версии

Версия приложения SHALL быть одинаковой в `src/docx_unlocker/__init__.py`,
`config.AppConfig.version`, `pyproject.toml` и README; тест SHALL это проверять.

#### Scenario: Расхождение версий

- **WHEN** версия в одном из источников отличается от остальных
- **THEN** тест согласованности версий завершается ошибкой

### Requirement: Устаревший Windows-установщик в CI и релизе

CI SHALL запускать отдельное задание на Windows с Python 3.8.10 (32 бита), выполнять в
нём тесты, собирать `DocxUnlocker-<version>-windows7-setup.exe` и публиковать его в
GitHub Release вместе с современным `windows-setup.exe` и установщиками Linux и macOS.

#### Scenario: Сборка по тегу

- **WHEN** в репозиторий пушится тег `v0.2.0`
- **THEN** запускается сборка на трёх ОС и задание устаревшей Windows
- **AND** релиз содержит `.deb`, `.rpm`, современный `windows-setup.exe`,
  `windows7-setup.exe` и `.dmg`

#### Scenario: Задание устаревшей Windows

- **WHEN** выполняется задание устаревшей Windows
- **THEN** тесты проходят на Python 3.8.10 и собирается `windows7-setup.exe`
