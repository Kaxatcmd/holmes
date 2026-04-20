import json
import os
from datetime import datetime, timedelta

import wikipediaapi

from utils.logger import get_logger
from utils.paths import CONFIG_PATH, CACHE_PATH

logger = get_logger('wiki_fetcher')
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)


class WikiFetcher:
    """
    Responsável por todas as interações com a Wikipedia API.
    Inclui cache em memória para evitar pedidos HTTP repetidos.
    """

    def __init__(self):
        self.wiki_en = wikipediaapi.Wikipedia(
            user_agent=CONFIG['user_agent'],
            language=CONFIG['language']
        )
        self.wiki_pt = wikipediaapi.Wikipedia(
            user_agent=CONFIG['user_agent'],
            language=CONFIG['language_pt']
        )
        # Cache em memória: { 'language:titulo_normalizado': {article_dict} }
        self._cache: dict = {}
        self._load_cache()
        logger.info(f"WikiFetcher iniciado | idiomas: {CONFIG['language']}, {CONFIG['language_pt']}")

    def fetch(self, topic: str, language: str = 'en') -> dict | None:
        """
        Busca um artigo da Wikipédia pelo título.
        O parâmetro language define o cliente a usar ('en' ou 'pt').
        Se já foi buscado antes, devolve da cache sem pedido HTTP.
        """
        key = f"{language}:{topic.strip().lower()}"

        # ── Cache hit ──────────────────────────────────────────────────
        if key in self._cache:
            logger.info(f"Cache HIT: '{topic}' [{language}] — sem pedido HTTP")
            return self._cache[key]

        # ── Cache miss → pedido HTTP ───────────────────────────────────
        logger.info(f"Cache MISS: a pesquisar '{topic}' [{language}]...")
        wiki_client = self.wiki_pt if language == 'pt' else self.wiki_en
        page = wiki_client.page(topic)

        if not page.exists():
            logger.warning(f"Página não encontrada: '{topic}'")
            return None

        result = {
            'title'   : page.title,
            'url'     : page.fullurl,
            'summary' : page.summary,
            'text'    : page.text,
            'sections': self._extract_sections(page.sections),
            'length'  : len(page.text)
        }

        # Guardar na cache com timestamp
        result['cached_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self._cache[key] = result
        logger.info(f"Artigo guardado em cache: '{page.title}' | {result['length']:,} caracteres")
        return result

    def _load_cache(self):
        """Carrega a cache persistente de CACHE_PATH, filtrando entradas com mais de 7 dias."""
        if not os.path.exists(CACHE_PATH):
            self._cache = {}
            return
        try:
            with open(CACHE_PATH, 'r', encoding='utf-8') as f:
                raw: dict = json.load(f)
            cutoff = datetime.now() - timedelta(days=7)
            self._cache = {
                k: v for k, v in raw.items()
                if datetime.strptime(v.get('cached_at', '1970-01-01 00:00:00'),
                                     '%Y-%m-%d %H:%M:%S') > cutoff
            }
            logger.info(f"Cache carregada: {len(self._cache)} entradas válidas (de {len(raw)} no ficheiro)")
        except Exception as e:
            logger.warning(f"Falha ao carregar cache: {e} — a inicializar vazia")
            self._cache = {}

    def save_cache(self):
        """Persiste self._cache em CACHE_PATH como JSON."""
        try:
            os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
            with open(CACHE_PATH, 'w', encoding='utf-8') as f:
                json.dump(self._cache, f, ensure_ascii=False, indent=2)
            logger.info(f"Cache guardada: {len(self._cache)} entradas em '{CACHE_PATH}'")
        except Exception as e:
            logger.error(f"Falha ao guardar cache: {e}")

    def clear_cache(self):
        """Limpa a cache em memória."""
        count = len(self._cache)
        self._cache.clear()
        logger.info(f"Cache limpa — {count} artigo(s) removido(s)")

    def cache_info(self) -> dict:
        """Devolve informação sobre o estado atual da cache."""
        return {
            'items'  : len(self._cache),
            'topics' : list(self._cache.keys())
        }

    def page_exists(self, topic: str, language: str = 'en') -> bool:
        wiki_client = self.wiki_pt if language == 'pt' else self.wiki_en
        return wiki_client.page(topic).exists()

    def _extract_sections(self, sections, level: int = 0) -> list:
        extracted = []
        for section in sections:
            extracted.append({
                'level': level,
                'title': section.title,
                'text' : section.text[:300] if section.text else ''
            })
            if section.sections:
                extracted.extend(self._extract_sections(section.sections, level + 1))
        return extracted