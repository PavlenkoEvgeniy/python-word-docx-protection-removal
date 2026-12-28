# Spec Delta

## ADDED Requirements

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
