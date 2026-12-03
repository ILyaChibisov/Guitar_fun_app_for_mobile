# screens/manager.py
"""
ScreenManager - централизованная регистрация всех экранов приложения
"""
from kivy.uix.screenmanager import ScreenManager, NoTransition
from config.logger_config import get_logger

# === ОСНОВНЫЕ ЭКРАНЫ ===
from .home_screen import HomeScreen
from screens.songs.songs_screen import SongsScreen
from screens.chords.chords_screen import ChordsScreen
from screens.dictionary.dictionary_screen import DictionaryScreen
from .tuner_screen import TunerScreen
from .metronome_screen import MetronomeScreen
from screens.favorite.favorites_screen import FavoritesScreen
from .profile_screen import ProfileScreen
from screens.admin.admin_screen import AdminScreen
from screens.admin.admin_stats_screen import AdminStatsScreen
from screens.search.search_screen import SearchScreen
from screens.admin.admin_promo_screen import AdminPromoScreen
# === ЭКРАНЫ ДЕТАЛЬНОГО ПРОСМОТРА ===
from screens.songs.song_detail_screen import SongDetailScreen
from screens.dictionary.term_detail_screen import TermDetailScreen
from screens.songs.search_song_detail_screen import SearchDetailScreen
from screens.favorite.favorite_detail_screen import FavoriteDetailScreen
from screens.search.find_song_detail_screen import SearchScreenDetail
from screens.search.search_term_detail_screen import SearchTermDetailScreen
from screens.search.chord_detail_screen import ChordDetailScreen

# === ЭКРАНЫ СПИСКОВ ===
from screens.songs.artist_songs_screen import ArtistSongsScreen

# === ЭКРАНЫ АВТОРИЗАЦИИ ===
from .auth_screen import AuthScreen

# === НОВЫЕ ЭКРАНЫ ===
from .settings_screen import SettingsScreen
from .help_screen import HelpScreen
from .promo_screen import PromoScreen
from .feedback_screen import FeedbackScreen
from .paywall_screen import PaywallScreen

# === ПАРСЕРЫ ===
from .parsers_screens.amdm_parser_screen import AMDMParserScreen
from .parsers_screens.mytabs_parser_screen import MyTabsParserScreen
from .parsers_screens.accord_pro_parser_screen import AccordProParserScreen
from .parsers_screens.akkordus_parser_screen import AkkordusParserScreen
from .parsers_screens.muzland_parser_screen import MuzlandParserScreen
from .parsers_screens.chordie_parser_screen import ChordieParserScreen
from .parsers_screens.fivelad_parser_screen import FiveLadParserScreen
from .parsers_screens.akkordbard_parser_screen import AkkordBardParserScreen
from .parsers_screens.domhve_parser_screen import DomhveParserScreen
from .parsers_screens.rushsound_parser_screen import RushSoundParserScreen
from screens.parsers_screens.parser_song_detail_screen import ParserSongDetailScreen



logger = get_logger('ScreenManager')


def setup_screen_manager():
    """Создаёт и настраивает ScreenManager со всеми экранами"""
    sm = ScreenManager(transition=NoTransition())

    # ============================================================
    # 1. ОСНОВНЫЕ ЭКРАНЫ (нижняя навигация)
    # ============================================================
    sm.add_widget(HomeScreen(name='home'))
    sm.add_widget(SongsScreen(name='songs'))
    sm.add_widget(ChordsScreen(name='chords'))
    sm.add_widget(DictionaryScreen(name='dictionary'))
    sm.add_widget(TunerScreen(name='tuner'))
    sm.add_widget(MetronomeScreen(name='metronome'))
    sm.add_widget(FavoritesScreen(name='favorites'))
    sm.add_widget(ProfileScreen(name='profile'))
    sm.add_widget(AdminScreen(name='admin'))
    sm.add_widget(SearchScreen(name='search'))

    # ============================================================
    # 2. ЭКРАНЫ ДЕТАЛЬНОГО ПРОСМОТРА
    # ============================================================
    sm.add_widget(SongDetailScreen(name='song_detail'))
    sm.add_widget(TermDetailScreen(name='term_detail'))
    sm.add_widget(SearchDetailScreen(name='search_detail'))
    sm.add_widget(FavoriteDetailScreen(name='favorite_detail'))
    sm.add_widget(SearchScreenDetail(name='search_screen_detail'))
    sm.add_widget(SearchTermDetailScreen(name='search_term_detail'))
    sm.add_widget(ChordDetailScreen(name='chord_detail'))

    # ============================================================
    # 3. ЭКРАНЫ СПИСКОВ
    # ============================================================
    sm.add_widget(ArtistSongsScreen(name='artist_songs'))

    # ============================================================
    # 4. ЭКРАН АВТОРИЗАЦИИ
    # ============================================================
    sm.add_widget(AuthScreen(name='auth_screen'))

    # ============================================================
    # 5. НОВЫЕ ЭКРАНЫ (настройки, помощь, промокод, обратная связь)
    # ============================================================
    sm.add_widget(SettingsScreen(name='settings'))
    sm.add_widget(HelpScreen(name='help'))
    sm.add_widget(PromoScreen(name='promo'))
    sm.add_widget(FeedbackScreen(name='feedback'))
    sm.add_widget(AdminPromoScreen(name='admin_promo'))
    sm.add_widget(PaywallScreen(name='paywall'))
    sm.add_widget(AdminStatsScreen(name='admin_stats'))

    # ============================================================
    # 6. ЭКРАНЫ ПАРСЕРОВ
    # ============================================================
    sm.add_widget(AMDMParserScreen(name='amdm_parser'))
    sm.add_widget(MyTabsParserScreen(name='mytabs_parser'))
    sm.add_widget(AccordProParserScreen(name='accord_pro_parser'))
    sm.add_widget(AkkordusParserScreen(name='akkordus_parser'))
    sm.add_widget(MuzlandParserScreen(name='muzland_parser'))
    sm.add_widget(ChordieParserScreen(name='chordie_parser'))
    sm.add_widget(FiveLadParserScreen(name='fivelad_parser'))
    sm.add_widget(AkkordBardParserScreen(name='akkordbard_parser'))
    sm.add_widget(DomhveParserScreen(name='domhve_parser'))
    sm.add_widget(RushSoundParserScreen(name='rushsound_parser'))
    sm.add_widget(ParserSongDetailScreen(name='parser_song_detail'))

    logger.info('=' * 60)
    logger.info('✅ ScreenManager настроен с NoTransition')
    logger.info(f'📱 Всего экранов: {len(sm.screens)}')
    logger.info('=' * 60)

    return sm