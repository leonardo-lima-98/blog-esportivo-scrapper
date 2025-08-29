import os
import requests
from bs4 import BeautifulSoup
from src.utils.utils import remover_acentos

html = requests.get('http://localhost:5500/').text
soup = BeautifulSoup(html, "html.parser")

# cada grupo (nome + lista de times)
groups = soup.select(".mosaico__items")

def main():
    os.makedirs("logo", exist_ok=True)

    for group in groups:
        # pega o nome do grupo
        group_name = remover_acentos(group.select_one("label.mosaico__equipe-nome").get_text(strip=True)).replace(" ", "_")
        os.makedirs(f"logo/{group_name}", exist_ok=True)

        # pega os times desse grupo
        teams = group.select(".mosaico__equipes-items img")

        for team in teams:
            shieldLink = team['data-src']
            shieldName = remover_acentos(team['alt']).replace(" ", "_").replace("-", "_")

            shieldNameExt = shieldLink.rsplit(".", 1)[1]

            shield = requests.get(shieldLink).content
            file_name_path = f'logo/{group_name}/{shieldName + "." + shieldNameExt}'
            # print(file_name_path)

            with open(file_name_path, "wb") as f:
                f.write(shield)

if __name__ == "__main__":
    main()