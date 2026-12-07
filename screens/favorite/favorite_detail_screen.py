# screens/favorite/favorite_detail_screen.py
"""
Экран детального просмотра избранной песни.
Наследует всю логику отображения, аккордов, плавающей панели и навигации от BaseSongDetailScreen.
"""
from screens.songs.base_song_detail_screen import BaseSongDetailScreen


class FavoriteDetailScreen(BaseSongDetailScreen):
    SCREEN_NAME = 'favorite_detail'
    DEFAULT_PREVIOUS_SCREEN = 'favorites'
    DEFAULT_IS_FAVORITE = True

