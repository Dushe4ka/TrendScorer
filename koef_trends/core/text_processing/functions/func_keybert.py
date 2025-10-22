from keybert import KeyBERT

# Используем многоязычную модель
kw_model = KeyBERT('paraphrase-multilingual-mpnet-base-v2')

def get_keywords(text):
    keywords = kw_model.extract_keywords(
        text,
        # keyphrase_ngram_range=(1, 2),
        # stop_words='english',  # Используем английские стоп-слова
        highlight=False,
        top_n=5
    )

    return keywords

def get_keyphrases(text):
    keyphrases = kw_model.extract_keywords(
        text,
        keyphrase_ngram_range=(1, 2),
        # stop_words='english',  # Используем английские стоп-слова
        highlight=False,
        top_n=5
    )
    return keyphrases