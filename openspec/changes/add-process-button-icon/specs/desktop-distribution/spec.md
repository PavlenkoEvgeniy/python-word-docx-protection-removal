# Spec Delta

## MODIFIED Requirements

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
