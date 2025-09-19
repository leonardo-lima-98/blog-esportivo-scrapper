from typing import List, Optional
from src.config import settings
from src.cache import get_cache, set_cache
from src.schemas import PostBase
from src.db.database import get_db_session
from src.utils.utils import save_JSONs_debug
from src.scrapper.scrapper import get_playwright_page, navigate_with_retry, setup_request_interception
from sqlalchemy.orm import Session

DEBUG = settings.DEBUG


def extract_post_data(team_slug, item) -> Optional[dict]:
    """Extrai os dados de um item de post."""
    try:
        # Pega a div com atributo id (post principal)
        feed_post = item.locator("div[id]")
        post_id = feed_post.get_attribute("id")
        
        if not post_id:
            return None
        # Verifica se já existe no cache
        if settings.CACHE_ENABLED and get_cache(team_slug, post_id):
            return print(f'⏭️  Post {post_id} já existe no cache!')

        else:
            # Pega as informações e conteúdos solicitados (post principal)
            feed_body = item.locator("div.feed-post-body")
            
            # Atributos principais
            post_link = feed_body.locator("a").first.get_attribute("href")
            post_title = feed_body.locator("a").first.inner_text()
            
            # Tenta pegar o resumo
            try:
                post_resume = feed_body.locator("div.feed-post-body-resumo > p").inner_text()
            except:
                post_resume = None
                
            # Tenta pegar o link da mídia
            try:
                srcset = feed_body.locator("picture > img").first.get_attribute("srcset")
                post_media_link = srcset.rsplit(' ', maxsplit=1)[0] if srcset else None
            except:
                post_media_link = None

            # Adiciona ao cache e à lista de posts
            if settings.CACHE_ENABLED:
                set_cache(team_slug, post_id)
                
            return {
                "id": post_id,
                "link": post_link,
                "title": post_title,
                "resume": post_resume,
                "media": post_media_link
            }
    except Exception as e:
        print(f"Erro ao extrair dados do post: {e}")
        return None


def save_posts_to_db(posts_data: List[dict], team_slug: str, session: Session) -> None:
    """Salva os posts no banco de dados usando insert em lote."""
    if not posts_data:
        print("Nenhum post para salvar.")
        return
        
    try:
        # Cria objetos PostBase
        posts_to_insert = []
        for post_data in posts_data:
            post = PostBase(
                id=post_data["id"],
                link=post_data["link"],
                title=post_data["title"],
                resume=post_data["resume"],
                media=post_data["media"]
            )
            posts_to_insert.append(post)
        
        # Insert em lote
        session.add_all(posts_to_insert)
        session.commit()
        
        print(f"✅ {len(posts_to_insert)} posts salvos no banco de dados para o time {team_slug}")
        
    except Exception as e:
        session.rollback()
        print(f"❌ Erro ao salvar posts no banco: {e}")
        raise


def run_pw_to_get_posts_by_teams(link: str, team_slug: str) -> None:
    """
    Executa o scraping dos posts e salva no banco de dados.
    
    Args:
        link: URL da página do time
        team_slug: Slug identificador do time
    """
    posts_data = []
    
    with get_playwright_page() as page:
        try:
            navigate_with_retry(page, link)
            # 1. Seleciona o primeiro ._evg dentro de .bastian-page
            evg = page.locator(".bastian-page > ._evg").first
            
            # 2. Dentro dele, pega a div com classe 'bastian-feed-item' e data-type="materia"
            feed_items = evg.locator("div.bastian-feed-item[data-type='materia']")
            
            # Aguarda os elementos carregarem
            try:
                page.wait_for_selector("div.bastian-feed-item[data-type='materia']", state='attached')
                count = feed_items.count()
            except:
                print("⚠️  Elementos de matéria não encontrados")
                count = 0
            
            print(f"🔍 Encontrados {count} itens do tipo 'materia'")
            
            # 3. Itera sobre os feed_items
            for i in range(count):
                item = feed_items.nth(i)
                post_data = extract_post_data(team_slug, item)
                
                if not post_data:
                    continue
 
                posts_data.append(post_data)
                
                if DEBUG:
                    post_id = post_data["id"]
                    print(f"✅ Post {post_id} extraído: {post_data['title'][:50]}...")
                    
        except Exception as e:
            print(f"❌ Erro durante o scraping: {e}")
            raise
  
    if DEBUG and posts_data:
        # Em modo DEBUG, salva JSON
        save_JSONs_debug(file_name=f'materias_{team_slug}.json', data=posts_data)
    elif posts_data:
        # Salva no banco de dados
        with get_db_session() as session:
            save_posts_to_db(posts_data, team_slug, session)
    else:
        print("ℹ️  Nenhum post novo encontrado.")


if __name__ == '__main__':
    run_pw_to_get_posts_by_teams(
        link='https://ge.globo.com/futebol/times/atletico-mg/',
        team_slug='atletico-mg'
    )