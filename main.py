import json

from sqlalchemy import false
from src.cache import *
from src.scrapper.get_teams import run_pw_to_get_team_infos
from src.scrapper.get_post import run_pw_to_get_posts_by_teams

mock_data_set = [  
    {
    "liga": "Europa",
    "nome": "Newcastle",
    "href": "https://ge.globo.com/equipe/futebol/futebol-internacional/futebol-ingles/newcastle.html",
    "slug": "Newcastle",
    "escudo": "https://s.sde.globo.com/media/organizations/2023/09/04/Newcastle_United.svg"
  },
  {
    "liga": "Europa",
    "nome": "Nottingham Forest",
    "href": "https://ge.globo.com/futebol/futebol-internacional/futebol-ingles/times/nottingham-forest/",
    "slug": "nottingham-forest",
    "escudo": "https://s.sde.globo.com/media/organizations/2024/02/27/nottingham_forest.svg"
  }
]
def check_keys_cache():
    ...


def process_posts(dados):
    for item in dados:
        slug = item.get("slug")
        href = item.get("link")
        run_pw_to_get_posts_by_teams(link=href, team_slug=slug)


max = 3
count = 0

def main():
    while count != max:
        nome_ficheiro = "data/times.json"
        try:
            with open(nome_ficheiro, "r", encoding="utf-8") as f:
                dados = json.load(f)
                process_posts(dados)
            break

        except Exception as e:
            print(e)
            # run_pw_to_get_team_infos()
            print(f"Ficheiro '{nome_ficheiro}' repopulado.")

main()