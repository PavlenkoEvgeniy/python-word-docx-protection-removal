# Tasks

## 1. Единый стиль диалогов

- [x] 1.1 Заменить `tk.Label` на `ttk.Label` для логотипа, названия и описания в `AboutDialog` и для значка уровня в `MessageDialog` (`foreground=` вместо `fg=`), сохранив `logo.image = photo`.
- [x] 1.2 Добавить тесты в `tests/test_dialogs.py`: в окнах About и сообщений нет виджетов `tk.Label`.

## 2. Документация, версия и проверка

- [x] 2.1 Обновить `README.md` и `CLAUDE.md` (диалоги используют `ttk` для единого фона) и повысить версию до 0.3.1 в `__init__.py`, `config.py`, `pyproject.toml` и README.
- [x] 2.2 Выполнить `openspec validate --strict fix-about-dialog-style` и полный `pytest` с покрытием 100% ветвей.
- [x] 2.3 Закоммитить и запушить ветку, влить в `main`, поставить тег `v0.3.1`, дождаться CI и релиза; заархивировать изменение и обновить журнал задачи.
