import unicodedata
import re

def remover_acentos(txt):
    # Normaliza para NFD (separa letras de acentos)
    nfkd = unicodedata.normalize("NFD", txt)
    # Remove os diacríticos (acentos) usando regex
    return re.sub(r"[\u0300-\u036f]", "", nfkd).lower()