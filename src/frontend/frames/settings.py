from abc import ABC, abstractmethod

from typing import Dict, Any, List, Optional
import tkinter as tk
from tkinter import ttk, StringVar, BooleanVar

from ..widgets import ScrolledFrame, UndoEntry
from ..icons import Icons
from ...enums import ConfigKey, EventType, TERM, ICON, GROUP
from ...eventbus import EventBus, Event


class BaseFrame(ttk.Frame, ABC):
    def __init__(self, parent, key: ConfigKey, attr_name: str,
                 event_type: Optional[EventType] = None, group_id: Optional[GROUP] = None):
        super().__init__(parent)
        self.key = key
        self.var = None
        self.event_type = event_type
        self.group_id = group_id

        # Используем grid для внутренней раскладки
        self.columnconfigure(0, minsize=300)  # примерно ширина для лейбла (примерно 40 символов)
        self.columnconfigure(1, weight=0)  # виджет (чекбокс/комбобокс)
        self.columnconfigure(2, weight=1)  # пустое пространство, растягиваемое вправо

        label = ttk.Label(self, text=attr_name, anchor="w")
        label.grid(row=0, column=0, sticky="w", padx=(5, 10), pady=2)

    def _bind_trace(self):
        if self.var is not None:
            self.var.trace_add("write", self._on_var_changed)

    def _on_var_changed(self, *_):
        value = self._get_value()
        EventBus.publish(Event(
            EventType.VIEW.SETTINGS.ON_CHANGE
        ), {self.key: value}
        )
        if self.event_type:
            EventBus.publish(Event(self.event_type, self.group_id), value)


    @abstractmethod
    def _get_value(self):
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement _get_value()")

    def add_widget(self, widget: ttk.Widget):
        # Добавить виджет в колонку 1 с отступами
        widget.grid(row=0, column=1, sticky="w", padx=(0, 10), pady=4)


class CheckboxFrame(BaseFrame):
    def __init__(self, parent, *, key: ConfigKey, value: bool, attr_name: str,
                 event_type: Optional[EventType] = None, group_id: Optional[GROUP] = None):
        super().__init__(parent, key, attr_name, event_type, group_id)
        self.var = BooleanVar(value=bool(value))
        self._bind_trace()
        cb = ttk.Checkbutton(self, variable=self.var)
        self.add_widget(cb)

    def _get_value(self, *_):
        return self.var.get()


class ComboboxFrame(BaseFrame):
    def __init__(self, parent, *, key: ConfigKey, value: Any, attr_name: str,
                 options: Dict[str, Any], event_type: Optional[EventType] = None,
                 group_id: Optional[GROUP] = None):
        super().__init__(parent, key, attr_name, event_type, group_id)
        self.keys_map = options

        # найти ключ, соответствующий значению
        reverse_map = {v: k for k, v in options.items()}
        # если не найдено — взять первый
        selected_key = reverse_map.get(value, next(iter(options)))

        self.var = StringVar(value=selected_key)
        self._bind_trace()

        combo = ttk.Combobox(self, textvariable=self.var,
                             values=list(options.keys()), state="readonly")
        self.add_widget(combo)

    def _get_value(self, *_):
        val = self.var.get()
        return self.keys_map.get(val)


class ScaleFrame(BaseFrame):
    def __init__(self, parent, *, key: ConfigKey, value: int, attr_name: str,
                 event_type: Optional[EventType] = None, group_id: Optional[GROUP] = None):
        super().__init__(parent, key, attr_name, event_type, group_id)
        self.var = tk.IntVar(value=max(0, min(100, int(value))))
        self._bind_trace()

        self.scale = ttk.Scale(
            self,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.var,
            command=self._on_scale_move  # только обновление label
        )
        self.scale.configure(length=132)
        self.scale.grid(row=0, column=1, sticky="ew", padx=(0, 5), pady=4)

        # Метка вместо entry
        self.label = ttk.Label(self, text=str(self.var.get()), width=4, anchor="center")
        self.label.grid(row=0, column=2, sticky="w", padx=(0, 10), pady=4)

        # Обработка отпускания ползунка
        self.scale.bind("<ButtonRelease-1>", self._on_release)

    def _on_scale_move(self, value: str):
        val = int(float(value))  # Scale возвращает строку с float
        self.label.config(text=str(val))  # обновить только визуализацию

    def _on_release(self, event):
        self._on_var_changed()  # публикуем событие

    def _get_value(self, *_):
        return self.var.get()


class InfoRow(ttk.Frame):
    def __init__(self, parent, icon, text: str, url: str = None):
        super().__init__(parent)

        self.columnconfigure(1, weight=1)

        label = ttk.Label(self, image=icon)
        label.grid(row=0, column=0, padx=(5, 10), pady=4)

        text_label = ttk.Label(self, text=text, anchor="w")
        text_label.grid(row=0, column=1, sticky="w", pady=4)

        if url:
            text_label.configure(foreground="#176a8f", cursor="hand2")
            text_label.bind("<Button-1>", lambda e: self._open_url(url))

    def _open_url(self, url: str):
        import webbrowser
        webbrowser.open_new_tab(url)


class EntryFrame(BaseFrame):
    def __init__(
        self,
        parent,
        *,
        key: ConfigKey,
        value: str,
        attr_name: str,
        event_type: Optional[EventType] = None,
        group_id: Optional[GROUP] = None
    ):
        super().__init__(parent, key, attr_name, event_type, group_id)

        self.var = StringVar(value=value or "")
        self._bind_trace()

        entry = UndoEntry(self, textvariable=self.var)
        entry.configure(width=35)
        self.add_widget(entry)

    def _get_value(self, *_):
        return self.var.get()


class SettingsWidgets(ttk.Frame):
    settings_data: Dict[str, List[Dict[str, Any]]] = {
        "Терминал": [
            {
                "widget_type": CheckboxFrame,
                "widget_args": {
                    "key": ConfigKey.SHOW_TERMINAL,
                    "attr_name": "Показывать терминал при старте программы:",
                    "event_type": None,
                    "group_id": None
                },
            },
            {
                "widget_type": ComboboxFrame,
                "widget_args": {
                    "key": ConfigKey.TERMINAL_SIZE,
                    "attr_name": "Размер терминала по умолчанию:",
                    "event_type": None,
                    "group_id": None,
                    "options": {
                        "Маленький внизу": TERM.SMALL.value,
                        "Средний на 16 строк": TERM.MEDIUM.value,
                        "На весь экран": TERM.LARGE.value
                    },
                },
            },
        ],
        "Карточки": [
            {
                "widget_type": CheckboxFrame,
                "widget_args": {
                    "key": ConfigKey.CARD_PIN,
                    "attr_name": "Закреплять карточки при открытии:",
                    "event_type": EventType.VIEW.SETTINGS.CARD_PIN,
                    "group_id": None
                },
            },
            {
                "widget_type": ScaleFrame,
                "widget_args": {
                    "key": ConfigKey.CARD_TRANSPARENCY,
                    "attr_name": "Прозрачность окна:",
                    "event_type": EventType.VIEW.SETTINGS.CARD_TRANSPARENCY,
                    "group_id": None
                },
            },
        ],
        "Таблица": [
            {
                "widget_type": CheckboxFrame,
                "widget_args": {
                    "key": ConfigKey.SONG_TOOLTIPS,
                    "attr_name": "Показывать тултипы в таблице 'Песни':",
                    "event_type": EventType.VIEW.SETTINGS.HEADER_TOOLTIPS_STATE,
                    "group_id": GROUP.SONGS_TABLE
                },
            },
            {
                "widget_type": CheckboxFrame,
                "widget_args": {
                    "key": ConfigKey.REPORT_TOOLTIPS,
                    "attr_name": "Показывать тултипы в таблице 'Отчет':",
                    "event_type": EventType.VIEW.SETTINGS.HEADER_TOOLTIPS_STATE,
                    "group_id": GROUP.REPORT_TABLE
                },
            }
        ],
        "Отчёт": [
            {
                "widget_type": EntryFrame,
                "widget_args": {
                    "key": ConfigKey.CITY,
                    "attr_name": "Город:",
                    "event_type": EventType.VIEW.SETTINGS.CITY,
                    "group_id": None
                },
            },
            {
                "widget_type": EntryFrame,
                "widget_args": {
                    "key": ConfigKey.GTRK_NAME,
                    "attr_name": "Название ГТРК:",
                    "event_type": EventType.VIEW.SETTINGS.GTRK_NAME,
                    "group_id": None
                },
            },
            {
                "widget_type": EntryFrame,
                "widget_args": {
                    "key": ConfigKey.DIRECTOR_FIO,
                    "attr_name": "Директор ГТРК:",
                    "event_type": EventType.VIEW.SETTINGS.DIRECTOR_FIO,
                    "group_id": None
                },
            },
            {
                "widget_type": CheckboxFrame,
                "widget_args": {
                    "key": ConfigKey.VOIS_FOOTNOTES,
                    "attr_name": (
                        "Добавлять сноски в отчёт (ВОИС):"
                    ),
                    "event_type": EventType.VIEW.SETTINGS.VOIS_FOOTNOTES,
                    "group_id": None
                },
            },
        ],
    }

    def __init__(
            self,
            parent: ttk.Frame,
            settings: Dict[ConfigKey, Any],
            version: str,
            github_url: str
    ):
        super().__init__(parent)
        self._icons = Icons()
        self._version = version
        self._github_url = github_url
        self.vars: Dict[ConfigKey, BaseFrame] = {}
        self._build(settings)
        self._build_about()
        self.grid_columnconfigure(0, weight=1)

    def _build(self, settings: Dict[ConfigKey, Any]):

        def remove_focus(event, widget=self):
            widget.focus_set()

        for section_title, rows in self.settings_data.items():
            section = ttk.LabelFrame(self, text=section_title)
            section.pack(fill="x", padx=10, pady=5, expand=True)
            section.columnconfigure(0, weight=1)

            for row in rows:
                # Распаковка значений из словаря
                key = row["widget_args"]["key"]
                widget_type = row["widget_type"]
                widget_args = dict(row["widget_args"])
                widget_args["value"] = settings.get(key, "")

                # Создание виджета с передачей параметров
                widget = widget_type(section, **widget_args)

                widget.grid(sticky="ew", padx=5, pady=2)
                self.vars[key] = widget

                if not isinstance(widget, EntryFrame):
                    widget.bind("<FocusIn>", remove_focus)
                    widget.bind("<FocusOut>", remove_focus)

    def _build_about(self):
        section = ttk.LabelFrame(self, text="О программе")
        section.pack(fill="x", padx=10, pady=10, expand=True)
        section.columnconfigure(0, weight=1)

        version_row = InfoRow(section, self._icons[ICON.VERSION_24],
                              f"Версия программы: {self._version}")
        version_row.grid(row=0, column=0, sticky="ew")

        github_row = InfoRow(section, self._icons[ICON.CODE_24], "Страница на GitHub",
                             self._github_url)
        github_row.grid(row=1, column=0, sticky="ew")


class Settings(ttk.Frame):
    def __init__(
            self,
            parent: ttk.Frame,
            settings: Dict[ConfigKey, Any],
            version: str = "0.0.0",
            github_url: str = ""
    ):
        super().__init__(parent)
        self.configure_grid()

        self.scrolled = ScrolledFrame(parent=self)
        self.scrolled.grid(row=0, column=0, sticky="nsew", pady=(10, 0))

        self.widgets = SettingsWidgets(
            parent=self.scrolled.content,
            settings=settings,
            version=version,
            github_url=github_url
        )
        self.scrolled.bind_scroll_events(self)
        self.widgets.grid(row=0, column=0, sticky="nsew")

    def configure_grid(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
