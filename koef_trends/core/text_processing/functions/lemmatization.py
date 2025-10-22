import spacy
from .config import LANGDETECT_TO_SPACY

def lemmatization_words(text, lang):
    """Лемматизация отдельных слов"""
    nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
    doc = nlp(text)
    return [token.lemma_ for token in doc]

def lemmatization_phrases(phrases, lang, nlp_model=None):
    """Лемматизация списка фраз (принимает список строк)"""
    if nlp_model is None:
        nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
    else:
        nlp = nlp_model
    
    lemmatized_phrases = []
    
    for phrase in phrases:
        doc = nlp(phrase)
        # Собираем леммы всех токенов в фразе
        lemmatized_phrase = ' '.join([token.lemma_ for token in doc])
        lemmatized_phrases.append(lemmatized_phrase)
    
    return lemmatized_phrases

def lemmatization_phrases_with_scores(phrases_with_scores, lang, nlp_model=None):
    """Лемматизация фраз с сохранением scores"""
    if nlp_model is None:
        nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
    else:
        nlp = nlp_model
    
    lemmatized_phrases = []
    
    for phrase, score in phrases_with_scores:
        doc = nlp(phrase)
        lemmatized_phrase = ' '.join([token.lemma_ for token in doc])
        lemmatized_phrases.append((lemmatized_phrase, score))
    
    return lemmatized_phrases