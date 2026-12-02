# screens/parsers_screens/parser_song_detail_screen.py
"""
Детальный экран песни при переходе из экранов парсеров.
По стрелке «Назад» возвращает строго на экран того парсера, откуда открыта песня.
"""
from config.logger_config import screen_logger
from screens.songs.base_song_detail_screen import BaseSongDetailScreen
from state.previous_screen import previous_screen_state

logger = screen_logger('ParserSongDetail')


class ParserSongDetailScreen(BaseSongDetailScreen):
    """Экран просмотра песни из парсера."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.name = 'parser_song_detail'
        self._return_screen = 'amdm_parser'
        logger.info('ParserSongDetailScreen создан')

    def set_return_screen(self, screen_name: str):
        if screen_name:
            self._return_screen = screen_name
            self.previous_screen = screen_name
            previous_screen_state.set_previous(screen_name)

    def set_previous_screen(self, screen_name: str):
        self.set_return_screen(screen_name)

    def on_pre_enter(self, *args):
        if self._return_screen:
            previous_screen_state.set_previous(self._return_screen)
        return super().on_pre_enter(*args)

    def go_back(self, instance=None):
        """Возврат обратно на экран парсера."""
        target = self._return_screen or 'amdm_parser'
        logger.info(f"🔙 Возврат из песни парсера на экран: {target}")
        if hasattr(self, 'stop_auto_scroll'):
            self.stop_auto_scroll()
        if hasattr(self, 'settings_panel') and self.settings_panel and self.settings_panel.is_open:
            self.settings_panel.hide()
        if hasattr(self, 'manager') and self.manager:
            if not self.manager.has_screen(target):
                target = 'amdm_parser'
            self.manager.current = target
