import unicodedata
import re
import json
from typing import List

def remover_acentos(txt):
    # Normaliza para NFD (separa letras de acentos)
    nfkd = unicodedata.normalize("NFD", txt)
    # Remove os diacríticos (acentos) usando regex
    return re.sub(r"[\u0300-\u036f]", "", nfkd).lower()


def save_JSONs_debug(file_name: str, data: List[dict]) -> None:
    """Salva os JSON para debug."""
    if data:
        json_data = json.dumps(data, ensure_ascii=False, indent=2)
        with open(f'data/{file_name}', "w", encoding="utf-8") as f:
            f.write(json_data)
        print(f"📄 {len(data)} JSONs salvos em {file_name}")