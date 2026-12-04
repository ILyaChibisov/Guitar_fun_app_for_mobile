# screens/parsers_screens/__init__.py
from .base_parser_screen import BaseParserScreen
from .amdm_parser_screen import AMDMParserScreen
from .mytabs_parser_screen import MyTabsParserScreen
from .accord_pro_parser_screen import AccordProParserScreen
from .akkordus_parser_screen import AkkordusParserScreen
from .muzland_parser_screen import MuzlandParserScreen
from .chordie_parser_screen import ChordieParserScreen
from .fivelad_parser_screen import FiveLadParserScreen
from .domhve_parser_screen import DomhveParserScreen
from .akkordov_parser_screen import AkkordovParserScreen


__all__ = [
    'BaseParserScreen',
    'AMDMParserScreen',
    'MyTabsParserScreen',
    'AccordProParserScreen',
    'AkkordusParserScreen',
    'MuzlandParserScreen',
    'ChordieParserScreen',
    'FiveLadParserScreen',
    'DomhveParserScreen',
    'AkkordovParserScreen'
]