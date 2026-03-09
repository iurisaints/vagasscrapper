"""
Scraper de vagas com Playwright.
Extrai vagas do LinkedIn e da Gupy a partir de palavras-chave e persiste no MySQL.
"""

import os
import time
from typing import List, Optional
from urllib.parse import urljoin, quote

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

from src.models.vaga import Vaga
from src.repository.vaga_repository import VagaRepository

load_dotenv()

# URLs base (Gupy pode ser sobrescrito por variável de ambiente)
LINKEDIN_JOBS_BASE = "https://www.linkedin.com/jobs/search"
GUPY_PORTAL_URL = os.getenv("GUPY_PORTAL_URL", "https://portal.gupy.io/")

# Contexto limpo: não usar user_data_dir nem storage_state para evitar qualquer uso de cookies do sistema
BROWSER_LAUNCH_OPTS = {"headless": True}
CONTEXT_OPTS = {"user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _scroll_linkedin(page) -> None:
    """Realiza scroll na página de vagas do LinkedIn para carregar mais resultados."""
    last_height = page.evaluate("document.body.scrollHeight")
    for _ in range(5):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.2)
        new_height = page.evaluate("document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height


def _scroll_gupy(page) -> None:
    """Realiza scroll na página de vagas da Gupy para carregar mais resultados."""
    last_height = page.evaluate("document.body.scrollHeight")
    for _ in range(5):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(1.0)
        new_height = page.evaluate("document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height


def _extrair_linkedin(page, palavras_chave: List[str]) -> List[dict]:
    """
    Extrai título, empresa e link dos cards de vagas do LinkedIn.
    Usa apenas seletores da busca pública (sem login): .base-search-card__title, etc.
    """
    vagas = []
    try:
        # Busca pública: cards são div.base-card com .base-search-card__title e .base-search-card__subtitle
        cards = page.query_selector_all("div.base-card")
        seen_links = set()
        for card in cards:
            try:
                link_el = card.query_selector("a.base-card__full-link")
                if not link_el:
                    continue
                href = link_el.get_attribute("href")
                if not href or "linkedin.com/jobs" not in href:
                    continue
                if href in seen_links:
                    continue
                seen_links.add(href)
                titulo_el = card.query_selector("h3.base-search-card__title")
                empresa_el = card.query_selector("h4.base-search-card__subtitle")
                loc_el = card.query_selector(".job-search-card__location, span.base-search-card__metadata")
                localizacao = (loc_el.inner_text().strip() if loc_el else None) or None
                titulo = (titulo_el.inner_text().strip() if titulo_el else "") or "Sem título"
                empresa = (empresa_el.inner_text().strip() if empresa_el else "") or "Empresa não informada"
                if titulo and empresa:
                    vagas.append({
                        "titulo": titulo[:255],
                        "empresa": empresa[:255],
                        "link": href[:500],
                        "descricao": None,
                        "localizacao": localizacao[:255] if localizacao else None,
                    })
            except Exception:
                continue
    except PlaywrightTimeout:
        pass
    except Exception:
        pass
    return vagas


def _extrair_gupy(page, palavras_chave: List[str]) -> List[dict]:
    """
    Extrai título, empresa, link e descrição curta dos cards de vagas da Gupy.
    Espera os cards carregarem antes de extrair. Seletores genéricos; ajuste conforme o portal.
    """
    vagas = []
    try:
        # Espera pelo menos um card de vaga carregar (timeout 15s)
        page.wait_for_selector(
            "[data-testid='job-card'], a[href*='/job/'], .job-card, .vacancy-card, article",
            timeout=15000,
            state="attached",
        )
        cards = page.query_selector_all(
            "[data-testid='job-card'], a[href*='/job/'], .job-card, .vacancy-card, article"
        )
        if not cards:
            cards = page.query_selector_all("a[href*='/job/']")
        seen_links = set()
        base_url = page.url.split("/job/")[0] if "/job/" in page.url else page.url
        for card in cards:
            try:
                link_el = card if card.tag_name == "a" else card.query_selector("a[href*='/job/']")
                if not link_el:
                    continue
                href = link_el.get_attribute("href")
                if not href or "/job/" not in href:
                    continue
                if href.startswith("/"):
                    href = urljoin(base_url, href)
                if href in seen_links:
                    continue
                seen_links.add(href)
                titulo_el = (
                    card.query_selector("h2, h3, [data-testid='job-title'], .title, .job-title")
                    or link_el
                )
                empresa_el = card.query_selector(
                    "[data-testid='company-name'], .company, .company-name, .empresa"
                )
                desc_el = card.query_selector(
                    "p, .description, .descricao, [data-testid='job-description']"
                )
                titulo = (titulo_el.inner_text().strip() if titulo_el else "") or "Sem título"
                empresa = (empresa_el.inner_text().strip() if empresa_el else "") or "Empresa não informada"
                descricao = (desc_el.inner_text().strip()[:2000] if desc_el else None) or None
                if titulo and empresa:
                    vagas.append({
                        "titulo": titulo[:255],
                        "empresa": empresa[:255],
                        "link": href[:500],
                        "descricao": descricao,
                        "localizacao": None,
                    })
            except Exception:
                continue
    except PlaywrightTimeout:
        pass
    except Exception:
        pass
    return vagas


def _salvar_vagas(vagas: List[dict], plataforma: str, repo: VagaRepository) -> int:
    """Persiste lista de dicts no MySQL via INSERT IGNORE. Retorna quantidade inserida."""
    inseridas = 0
    for d in vagas:
        vaga = Vaga(
            id=None,
            titulo=d["titulo"],
            empresa=d["empresa"],
            localizacao=d.get("localizacao"),
            link=d["link"],
            descricao=d.get("descricao"),
            plataforma=plataforma,
            status="pendente",
            data_criacao=None,
        )
        if repo.inserir_vaga(vaga):
            inseridas += 1
    return inseridas


def _build_linkedin_url(keywords: str, localidade: Optional[str]) -> str:
    """Monta a URL de busca do LinkedIn. Usa quote() para espaços (ex: Rio de Janeiro -> %20) e não quebrar a URL."""
    params = [f"keywords={quote(keywords)}"]
    if localidade and localidade.strip():
        params.append(f"location={quote(localidade.strip())}")
    return f"{LINKEDIN_JOBS_BASE}/?{'&'.join(params)}"


def _build_gupy_url(localidade: Optional[str]) -> str:
    """URL do portal Gupy. Usa quote() na localidade para espaços (ex: Rio de Janeiro -> %20)."""
    base = GUPY_PORTAL_URL.rstrip("/")
    if localidade and localidade.strip():
        return f"{base}/?location={quote(localidade.strip())}"
    return base


def run_varredura(
    palavras_chave: List[str],
    localidade: Optional[str] = None,
) -> dict:
    """
    Executa a varredura no LinkedIn e na Gupy com as palavras-chave e localidade informadas.
    Salva apenas vagas com link novo (INSERT IGNORE).
    Retorna um dict com contagens: linkedin_encontradas, linkedin_inseridas, gupy_encontradas, gupy_inseridas.
    """
    keywords = " ".join(palavras_chave).strip() if palavras_chave else ""
    if not keywords:
        return {
            "linkedin_encontradas": 0,
            "linkedin_inseridas": 0,
            "gupy_encontradas": 0,
            "gupy_inseridas": 0,
        }
    repo = VagaRepository()
    result = {
        "linkedin_encontradas": 0,
        "linkedin_inseridas": 0,
        "gupy_encontradas": 0,
        "gupy_inseridas": 0,
    }
    with sync_playwright() as p:
        # Sem user_data_dir: perfil do sistema não é carregado; nenhum cookie do seu LinkedIn é usado
        browser = p.chromium.launch(**BROWSER_LAUNCH_OPTS)
        try:
            # LinkedIn: contexto limpo (sem cookies/localStorage do sistema)
            try:
                context_li = browser.new_context(**CONTEXT_OPTS)
                context_li.clear_cookies()
                page_li = context_li.new_page()
                page_li.set_default_timeout(15000)
                url_li = _build_linkedin_url(keywords, localidade)
                page_li.goto(url_li, wait_until="domcontentloaded")
                time.sleep(2)
                _scroll_linkedin(page_li)
                vagas_li = _extrair_linkedin(page_li, palavras_chave)
                result["linkedin_encontradas"] = len(vagas_li)
                result["linkedin_inseridas"] = _salvar_vagas(vagas_li, "LinkedIn", repo)
                context_li.close()
            except Exception as e:
                print(f"Erro ao raspar LinkedIn: {e}")
            # Gupy: contexto limpo (sem cookies do sistema)
            try:
                context_gu = browser.new_context(**CONTEXT_OPTS)
                context_gu.clear_cookies()
                page_gu = context_gu.new_page()
                page_gu.set_default_timeout(15000)
                page_gu.goto(_build_gupy_url(localidade), wait_until="domcontentloaded")
                time.sleep(2)
                _scroll_gupy(page_gu)
                vagas_gu = _extrair_gupy(page_gu, palavras_chave)
                result["gupy_encontradas"] = len(vagas_gu)
                result["gupy_inseridas"] = _salvar_vagas(vagas_gu, "Gupy", repo)
                context_gu.close()
            except Exception as e:
                print(f"Erro ao raspar Gupy: {e}")
        finally:
            browser.close()
    return result


if __name__ == "__main__":
    import sys
    args = sys.argv[1:] if len(sys.argv) > 1 else ["python", "desenvolvedor"]
    # Suporte a --localidade "São Paulo" opcional
    localidade = None
    if "--localidade" in args:
        i = args.index("--localidade")
        if i + 1 < len(args):
            localidade = args[i + 1]
            args = args[:i] + args[i + 2 :]
    keywords = args if args else ["python", "desenvolvedor"]
    r = run_varredura(keywords, localidade=localidade)
    print("Resultado:", r)
