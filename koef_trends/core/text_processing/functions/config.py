LANGDETECT_TO_SPACY = {
    # Основные европейские языки
    "en": "en_core_web_sm",           # English
    "ru": "ru_core_news_sm",          # Russian
    "es": "es_core_news_sm",          # Spanish
    "fr": "fr_core_news_sm",          # French
    "de": "de_core_news_sm",          # German
    "it": "it_core_news_sm",          # Italian
    "pt": "pt_core_news_sm",          # Portuguese
    
    # Азиатские языки
    "ja": "ja_core_news_sm",          # Japanese
    "ko": "ko_core_news_sm",          # Korean
    "zh-cn": "zh_core_web_sm",        # Chinese (упрощенный)
    
    # Другие языки
    "ar": "xx_sent_ud_sm",            # Arabic (используем многоязычную модель)
    "hi": "xx_sent_ud_sm",            # Hindi (используем многоязычную модель)
    "tr": "xx_sent_ud_sm",            # Turkish (используем многоязычную модель)
    "nl": "nl_core_news_sm",          # Dutch
    "pl": "pl_core_news_sm",          # Polish
    "uk": "uk_core_news_sm",          # Ukrainian
    "el": "el_core_news_sm",          # Greek
    "sv": "sv_core_news_sm",          # Swedish
    
    # Языки, для которых нет специфических моделей в spaCy - используем многоязычную
    "bg": "xx_sent_ud_sm",            # Bulgarian
    "fi": "xx_sent_ud_sm",            # Finnish
    "cs": "xx_sent_ud_sm",            # Czech
    "tl": "xx_sent_ud_sm",            # Tagalog
    "hr": "xx_sent_ud_sm",            # Croatian
}