from langdetect import detect, detect_langs, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException


def detect_lang(text):
    try:
        return detect(text)
    except LangDetectException:
        return None

def detect_lang_probability(text):
    try:
        return round(detect_langs(text)[0].prob, 4)
    except LangDetectException:
        return None

def full_detect_lang(text):
    return detect_lang(text), detect_lang_probability(text)

    