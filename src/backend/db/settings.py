from typing import Dict, Any
from ...enums import ConfigKey, TERM


DEFAULT_SETTINGS: Dict[ConfigKey, Any] = {
    ConfigKey.SHOW_TERMINAL: False,
    ConfigKey.TERMINAL_SIZE: TERM.MEDIUM,
    ConfigKey.CARD_TRANSPARENCY: 85,
    ConfigKey.CARD_PIN: False,
    ConfigKey.SONG_TOOLTIPS: False,
    ConfigKey.REPORT_TOOLTIPS: True,
    ConfigKey.CITY: "Астрахань",
    ConfigKey.GTRK_NAME: "Лотос",
    ConfigKey.DIRECTOR_FIO: "Иванов И.И.",
    ConfigKey.VOIS_FOOTNOTES: False
}
