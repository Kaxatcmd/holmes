import json
import re

from utils.logger import get_logger
from utils.paths import CONFIG_PATH

logger = get_logger('filter_engine')
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)


# Palavras-chave por tema e subtema — expande conforme necessário
THEME_KEYWORDS: dict = {
    "History": {
        "Societies"   : ["society", "culture", "social", "community", "tribe",
                         "civilization", "people", "customs", "tradition"],
        "Civilizations": ["civilization", "ancient", "empire", "dynasty",
                          "kingdom", "city-state", "pharaoh", "mesopotamia",
                          "rome", "greece", "egypt"],
        "Geopolitics" : ["geopolitics", "territory", "sovereignty", "border",
                         "nation", "state", "power", "imperialism", "colonialism",
                         "empire", "war", "treaty", "diplomacy"]
    },
    "Science": {
        "Medicine"   : ["medicine", "disease", "treatment", "surgery", "vaccine",
                        "biology", "anatomy", "physician", "hospital", "epidemic",
                        "pandemic", "drug", "clinical"],
        "Astronomy"  : ["astronomy", "planet", "star", "galaxy", "telescope",
                        "orbit", "solar", "cosmos", "universe", "nasa",
                        "black hole", "comet", "nebula"],
        "Physics"    : ["physics", "quantum", "relativity", "force", "energy",
                        "particle", "atom", "nuclear", "gravity", "wave",
                        "einstein", "newton"],
        "Chemistry"  : ["chemistry", "element", "molecule", "reaction", "compound",
                        "periodic", "acid", "bond", "organic", "laboratory"]
    },
    "Technology": {
        "Communications"        : ["communication", "telegraph", "telephone",
                                   "radio", "television", "internet", "satellite",
                                   "network", "broadcast", "signal", "fiber"],
        "Industrial Revolutions": ["industrial revolution", "factory", "steam",
                                   "engine", "mechanization", "textile", "coal",
                                   "iron", "railway", "manufacturing", "production"],
        "Generative AI"         : ["artificial intelligence", "machine learning",
                                   "neural network", "deep learning", "gpt",
                                   "language model", "generative", "chatbot",
                                   "transformer", "llm", "openai"]
    }
}

THEME_KEYWORDS_PT: dict = {
    "History": {
        "Societies"    : ["sociedade", "cultura", "comunidade",
                          "tradição", "povo", "costumes", "tribo",
                          "civilização", "social"],
        "Civilizations": ["civilização", "antigo", "império",
                           "dinastia", "reino", "faraó",
                           "mesopotâmia", "roma", "grécia", "egito"],
        "Geopolitics"  : ["geopolítica", "território", "soberania",
                           "fronteira", "nação", "estado", "poder",
                           "imperialismo", "colonialismo", "império",
                           "guerra", "tratado", "diplomacia"]
    },
    "Science": {
        "Medicine"   : ["medicina", "doença", "tratamento", "cirurgia",
                        "vacina", "biologia", "anatomia", "médico",
                        "hospital", "epidemia", "pandemia",
                        "fármaco", "clínico", "dose", "paciente"],
        "Astronomy"  : ["astronomia", "planeta", "estrela", "galáxia",
                        "telescópio", "órbita", "solar", "cosmos",
                        "universo", "buraco negro", "cometa", "nebulosa"],
        "Physics"    : ["física", "quântico", "relatividade", "força",
                        "energia", "partícula", "átomo", "nuclear",
                        "gravidade", "onda", "einstein", "newton"],
        "Chemistry"  : ["química", "elemento", "molécula", "reação",
                        "composto", "periódico", "ácido", "ligação",
                        "orgânico", "laboratório"]
    },
    "Technology": {
        "Communications"        : ["comunicação", "telégrafo",
                                    "telefone", "rádio", "televisão",
                                    "internet", "satélite", "rede",
                                    "transmissão", "sinal", "fibra"],
        "Industrial Revolutions": ["revolução industrial", "fábrica",
                                     "vapor", "motor", "mecanização",
                                     "têxtil", "carvão", "ferro",
                                     "caminho de ferro", "produção"],
        "Generative AI"         : ["inteligência artificial",
                                    "aprendizagem automática",
                                    "rede neuronal", "deep learning",
                                    "modelo de linguagem", "generativo",
                                    "chatbot", "transformer", "openai"]
    }
}


class FilterEngine:
    """
    Avalia a relevância de um artigo face ao tema/subtema selecionado.
    Devolve um score de relevância e as keywords encontradas.
    """

    def __init__(self):
        logger.info("FilterEngine iniciado.")

    def evaluate(self, article: dict, theme: str,
                 subtheme: str, language: str = 'en') -> dict:
        """
        Avalia a relevância do artigo para o tema/subtema.

        Retorna um dicionário com:
          - score       : float 0.0 → 1.0
          - label       : 'Alta' | 'Média' | 'Baixa' | 'Irrelevante'
          - hits        : keywords encontradas no texto
          - total_kw    : total de keywords definidas para o subtema
        """
        if not theme or not subtheme:
            logger.warning("Tema ou subtema não definido — sem filtro aplicado.")
            return self._no_filter_result()

        keywords = self._get_keywords(theme, subtheme, language)
        if not keywords:
            logger.warning(f"Sem keywords para '{theme} > {subtheme}'")
            return self._no_filter_result()

        text_lower = (article.get('text', '') + ' ' + article.get('title', '')).lower()

        hits = []
        for kw in keywords:
            # Usa regex para encontrar palavra inteira ou expressão
            pattern = r'\b' + re.escape(kw) + r'\b'
            count = len(re.findall(pattern, text_lower))
            if count > 0:
                hits.append({'keyword': kw, 'count': count})

        total_kw  = len(keywords)
        hit_count = len(hits)
        score     = round(hit_count / total_kw, 2)
        label     = self._score_to_label(score)

        logger.info(
            f"Filtro '{theme} > {subtheme}' | "
            f"score: {score} ({label}) | "
            f"{hit_count}/{total_kw} keywords encontradas"
        )

        return {
            'score'    : score,
            'label'    : label,
            'hits'     : sorted(hits, key=lambda x: x['count'], reverse=True),
            'hit_count': hit_count,
            'total_kw' : total_kw,
            'theme'    : theme,
            'subtheme' : subtheme
        }

    def _get_keywords(self, theme: str, subtheme: str,
                       language: str = 'en') -> list:
        kw_dict = THEME_KEYWORDS_PT if language == 'pt' else THEME_KEYWORDS
        return kw_dict.get(theme, {}).get(subtheme, [])

    def _score_to_label(self, score: float) -> str:
        if score >= 0.6: return "Alta"
        if score >= 0.3: return "Média"
        if score >  0.0: return "Baixa"
        return "Irrelevante"

    def _no_filter_result(self) -> dict:
        return {
            'score'    : -1,
            'label'    : "Sem filtro",
            'hits'     : [],
            'hit_count': 0,
            'total_kw' : 0,
            'theme'    : None,
            'subtheme' : None
        }