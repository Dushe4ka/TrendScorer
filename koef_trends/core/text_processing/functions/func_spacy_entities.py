import spacy
from .config import LANGDETECT_TO_SPACY
# nlp = spacy.load("ru_core_news_sm")
# text = "Генеральный директор Apple Тим Кук представил новый iPhone в Калифорнии."

# doc = nlp(text)

# # Извлекаем именованные сущности
# keywords = [ent.text for ent in doc.ents]
# print(keywords)
# # Вывод: ['Apple', 'Тим Кук', 'iPhone', 'Калифорнии']


def get_spacy_entities(text, lang, nlp_model=None):
    if nlp_model is None:
        nlp = spacy.load(LANGDETECT_TO_SPACY[lang])
    else:
        nlp = nlp_model
    
    doc = nlp(text)
    return [ent.text for ent in doc.ents]
