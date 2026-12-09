# screens/components/loading_spinner.py
"""
Универсальный компонент загрузки с фирменным спиннером GuitarFans (гитара + круговая шкала).
Автоматически подстраивается под текущую тему (green / dark / light).
"""
from spinner_utils.studio_spinner import StudioGuitarSpinner, get_studio_spinner_palette


def get_theme_colors():
    """Возвращает (цвет_акцента, цвет_текста, цвет_фона_оверлея) для текущей темы."""
    pal = get_studio_spinner_palette()
    return (
        pal["text"],
        pal["text"],
        pal["overlay"],
    )


class LoadingSpinner(StudioGuitarSpinner):
    """Анимированный студийный спиннер с гитарой и круговой шкалой — строго по центру."""

    def __init__(self, text="Загрузка...", dial_size_dp=76, show_label=True, **kwargs):
        super().__init__(
            text=text,
            dial_size_dp=dial_size_dp,
            show_label=show_label,
            **kwargs,
        )
