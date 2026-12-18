"""
ScreenManager - централизованная регистрация всех экранов приложения
"""
import importlib
from kivy.uix.screenmanager import ScreenManager, NoTransition
from config.logger_config import get_logger

logger = get_logger('ScreenManager')

SCREEN_SPECS = [
    # 1. ОСНОВНЫЕ ЭКРАНЫ (нижняя навигация)
    ('home', 'screens.home_screen', 'HomeScreen'),
    ('songs', 'screens.songs.songs_screen', 'SongsScreen'),
    ('chords', 'screens.chords.chords_screen', 'ChordsScreen'),
    ('dictionary', 'screens.dictionary.dictionary_screen', 'DictionaryScreen'),
    ('tuner', 'screens.tuner_screen', 'TunerScreen'),
    ('metronome', 'screens.metronome_screen', 'MetronomeScreen'),
    ('favorites', 'screens.favorite.favorites_screen', 'FavoritesScreen'),
    ('profile', 'screens.profile_screen', 'ProfileScreen'),
    ('admin', 'screens.admin.admin_screen', 'AdminScreen'),
    ('search', 'screens.search.search_screen', 'SearchScreen'),

    # 2. ЭКРАНЫ ДЕТАЛЬНОГО ПРОСМОТРА
    ('song_detail', 'screens.songs.song_detail_screen', 'SongDetailScreen'),
    ('term_detail', 'screens.dictionary.term_detail_screen', 'TermDetailScreen'),
    ('search_detail', 'screens.songs.search_song_detail_screen', 'SearchDetailScreen'),
    ('favorite_detail', 'screens.favorite.favorite_detail_screen', 'FavoriteDetailScreen'),
    ('search_screen_detail', 'screens.search.find_song_detail_screen', 'SearchScreenDetail'),
    ('search_term_detail', 'screens.search.search_term_detail_screen', 'SearchTermDetailScreen'),
    ('chord_detail', 'screens.search.chord_detail_screen', 'ChordDetailScreen'),

    # 3. ЭКРАНЫ СПИСКОВ
    ('artist_songs', 'screens.songs.artist_songs_screen', 'ArtistSongsScreen'),

    # 4. ЭКРАН АВТОРИЗАЦИИ
    ('auth_screen', 'screens.auth_screen', 'AuthScreen'),

    # 5. НОВЫЕ ЭКРАНЫ (настройки, помощь, промокод, обратная связь)
    ('settings', 'screens.settings_screen', 'SettingsScreen'),
    ('help', 'screens.help_screen', 'HelpScreen'),
    ('promo', 'screens.promo_screen', 'PromoScreen'),
    ('feedback', 'screens.feedback_screen', 'FeedbackScreen'),
    ('admin_promo', 'screens.admin.admin_promo_screen', 'AdminPromoScreen'),
    ('paywall', 'screens.paywall_screen', 'PaywallScreen'),
    ('admin_stats', 'screens.admin.admin_stats_screen', 'AdminStatsScreen'),
    ('admin_feedback', 'screens.admin.admin_feedback_screen', 'AdminFeedbackScreen'),
    ('admin_paywall', 'screens.admin.admin_paywall_screen', 'AdminPaywallScreen'),
    ('admin_roles', 'screens.admin.admin_roles_screen', 'AdminRolesScreen'),

    # 6. ЭКРАНЫ ПАРСЕРОВ
    ('amdm_parser', 'screens.parsers_screens.amdm_parser_screen', 'AMDMParserScreen'),
    ('mytabs_parser', 'screens.parsers_screens.mytabs_parser_screen', 'MyTabsParserScreen'),
    ('accord_pro_parser', 'screens.parsers_screens.accord_pro_parser_screen', 'AccordProParserScreen'),
    ('akkordus_parser', 'screens.parsers_screens.akkordus_parser_screen', 'AkkordusParserScreen'),
    ('muzland_parser', 'screens.parsers_screens.muzland_parser_screen', 'MuzlandParserScreen'),
    ('chordie_parser', 'screens.parsers_screens.chordie_parser_screen', 'ChordieParserScreen'),
    ('fivelad_parser', 'screens.parsers_screens.fivelad_parser_screen', 'FiveLadParserScreen'),
    ('domhve_parser', 'screens.parsers_screens.domhve_parser_screen', 'DomhveParserScreen'),
    ('akkordov_parser', 'screens.parsers_screens.akkordov_parser_screen', 'AkkordovParserScreen'),
    ('parser_song_detail', 'screens.parsers_screens.parser_song_detail_screen', 'ParserSongDetailScreen'),
]

def background_import_modules(on_done=None):
    """Импортирует модули экранов и сканирует локальные аккорды A Major в фоновом потоке."""
    import threading
    import pkgutil
    import re
    from kivy.clock import Clock

    def _worker():
        for _, module_path, _ in SCREEN_SPECS:
            try:
                importlib.import_module(module_path)
            except Exception as e:
                logger.warning(f"⚠️ Фоновый импорт {module_path}: {e}")

        # Предварительно импортируем и собираем локальные аккорды A Major в фоне
        try:
            from state.chords_state import chords_state
            if not chords_state.is_scan_done():
                import chords
                found = []

                def _walk(mod, mod_path):
                    if hasattr(mod, '__path__'):
                        for info in pkgutil.iter_modules(mod.__path__, f"{mod_path}."):
                            try:
                                sub = importlib.import_module(info.name)
                                if hasattr(sub, '__path__'):
                                    _walk(sub, info.name)
                                else:
                                    meta = getattr(sub, 'METADATA', {})
                                    cname = meta.get('name', info.name.split('.')[-1]).replace('!', '|').replace('$', '/')
                                    parts = info.name.split('.')
                                    ctype = meta.get('type', '') or (parts[-2] if len(parts) >= 2 else '')
                                    m_ton = re.match(r'^([A-H][#b]?)', cname)
                                    ton = m_ton.group(1) if m_ton else (cname[0] if cname else '')
                                    if ton == 'A' and ctype == 'Major':
                                        vm = re.search(r'_(\d+)$', parts[-1])
                                        vnum = int(vm.group(1)) if vm else meta.get('variant', 1)
                                        short = cname.split('|')[0].replace('$', '/')
                                        found.append({
                                            'id': f"{short}_{ctype}_v{vnum}",
                                            'name': cname,
                                            'short_name': short,
                                            'variant': vnum,
                                            'type': ctype,
                                            'description': meta.get('description', ''),
                                            'module': sub,
                                            'path': info.name,
                                        })
                            except Exception:
                                pass

                _walk(chords, 'chords')
                chords_state.set_all_chords(found)
        except Exception as e:
            logger.warning(f"⚠️ Фоновый скан аккордов: {e}")

        if on_done:
            Clock.schedule_once(lambda dt: on_done(), 0)

    threading.Thread(target=_worker, daemon=True).start()



def iter_setup_screen_manager():
    """Пошагово создаёт ScreenManager: отдельный кадр на импорт и отдельный кадр на сборку экрана."""
    sm = ScreenManager(transition=NoTransition())
    yield sm, 'init'

    for screen_name, module_path, class_name in SCREEN_SPECS:
        mod = importlib.import_module(module_path)
        yield sm, f'import:{screen_name}'

        screen_cls = getattr(mod, class_name)
        sm.add_widget(screen_cls(name=screen_name))
        yield sm, screen_name

    logger.info('=' * 60)
    logger.info('✅ ScreenManager настроен с NoTransition')
    logger.info(f'📱 Всего экранов: {len(sm.screens)}')
    logger.info('=' * 60)



def setup_screen_manager():
    """Создаёт и настраивает ScreenManager со всеми экранами за один проход (резервный метод)."""
    sm = None
    for sm, _ in iter_setup_screen_manager():
        pass
    return sm
