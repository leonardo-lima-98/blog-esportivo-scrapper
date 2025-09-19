from typing import List
from src.config import settings
from src.cache import set_cache
from src.db.models import Team
from src.db.database import get_db_session
from src.utils.utils import save_JSONs_debug
from src.scrapper.scrapper import get_playwright_page, navigate_with_retry, setup_request_interception
from sqlalchemy.orm import Session

DEBUG = settings.DEBUG

def extract_teams_data(page) -> List[dict]:
    """
    Extrai dados de todos os times das ligas do Globo Esporte.
    
    Returns:
        List[dict]: Lista com dados dos times extraídos
    """
    teams_data = []
    
    try:
        # Aguarda o mosaico carregar
        # page.wait_for_selector(".mosaico", timeout=settings.PLAYWRIGHT_TIMEOUT)
        
        # 1. Seleciona o primeiro .mosaico
        mosaico = page.locator(".mosaico").first
        
        # 2. Seleciona todas as ligas (cada "mosaico__items")
        ligas_items = mosaico.locator("div.mosaico__items")
        count = ligas_items.count()
        
        print(f"🔍 Encontrados {count} ligas")
        
        # 3. Itera sobre as ligas retornando os times
        for i in range(count):
            liga_item = ligas_items.nth(i)
            liga_nome = liga_item.get_attribute("id")
            
            if not liga_nome:
                continue
                
            print(f"\n⚽ Processando liga: {liga_nome}")
            
            # Pega todos os times da liga
            times = liga_item.locator("a.mosaico__escudo")
            times_count = times.count()
            print(f"  📋 {times_count} times encontrados")
            
            for j in range(times_count):
                try:
                    team_element = times.nth(j)
                    
                    # Extrai informações do time
                    nome_time = team_element.get_attribute("title")
                    link_time = team_element.get_attribute("href")
                    slug = team_element.get_attribute("data-slug-equipe-sde")
                    
                    # Pega a imagem do escudo
                    img_element = team_element.locator("img")
                    img_src = img_element.get_attribute("data-src")
                    if not img_src:
                        img_src = img_element.get_attribute("src")
                    
                    # Valida dados obrigatórios
                    if not slug or not nome_time:
                        print(f"⚠️  Dados incompletos para um time na liga {liga_nome}")
                        continue
                    
                    team_data = {
                        "liga": liga_nome,
                        "name": nome_time,
                        "link": link_time,
                        "slug": slug,
                        "escudo": img_src
                    }
                    
                    teams_data.append(team_data)
                    
                    # Adiciona ao cache se habilitado
                    if settings.CACHE_ENABLED:
                        set_cache(slug, 0)
                    
                    if DEBUG:
                        print(f"  ✅ {nome_time} ({slug}) extraído")
                        
                except Exception as e:
                    if DEBUG:
                        print(f"  ⚠️  Erro ao extrair time {j}: {e}")
                    continue
        
        print(f"\n🎯 Total de times extraídos: {len(teams_data)}")
        return teams_data
        
    except Exception as e:
        print(f"❌ Erro ao extrair dados dos times: {e}")
        return []


def save_teams_to_db(teams_data: List[dict], session: Session) -> None:
    """Salva os teams no banco de dados usando insert em lote."""
    if not teams_data:
        print("Nenhum team para salvar.")
        return
        
    try:
        # Processa cada time
        for team_data in teams_data:
            team_slug = team_data["slug"]
            
            # Verifica se o time já existe
            existing_team = session.query(Team).filter(Team.slug == team_slug).first()
            
            if existing_team:
                # Time existe - atualiza informações se necessário
                existing_team.name = team_data["name"]
                existing_team.link = team_data["link"]
                
                if DEBUG:
                    print(f"🔄 Time atualizado: {team_data['name']}")
            else:
                # Time novo - cria registro
                new_team = Team(
                    id=team_data["id"],
                    name=team_data["name"],
                    link=team_data["link"],
                    slug=team_data["slug"]
                    # Nota: 'liga' e 'escudo' não estão no modelo Team atual
                    # Se precisar, adicione esses campos ao modelo
                )
                session.add(new_team)
                
                if DEBUG:
                    print(f"✅ Novo time: {team_data['name']}")
        
        # Commit das alterações
        session.commit()
        
    except Exception as e:
        session.rollback()
        print(f"❌ Erro ao salvar times: {e}")
        raise


def run_pw_to_get_team_infos() -> None:
    """
    Executa o scraping dos times do Globo Esporte.
    
    Args:
        link: URL da página do time
    """
    teams_data = []
    link = 'https://ge.globo.com/'
    
    with get_playwright_page() as page:
        try:
            navigate_with_retry(page, link)
            # page.goto(link)
            
            # Extrai dados dos times
            teams_data = extract_teams_data(page)
                    
        except Exception as e:
            print(f"❌ Erro durante o scraping: {e}")
            raise
  
    if DEBUG and teams_data:
        # Em modo DEBUG, salva JSON
        save_JSONs_debug(file_name='times.json', data=teams_data)
    elif teams_data:
        # Salva no banco de dados
        with get_db_session() as session:
            save_teams_to_db(teams_data, session)
    else:
        print("ℹ️  Nenhum time novo encontrado.")

if __name__ == '__main__':
    run_pw_to_get_team_infos()