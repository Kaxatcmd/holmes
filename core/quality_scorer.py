from utils.logger import get_logger

logger = get_logger('quality_scorer')

WIKI_WARNING_FLAGS = [
    'this article needs',
    'this article may',
    'this section needs',
    'citation needed',
    'stub',
    'cleanup',
    'disputed',
    'neutrality',
    'unreliable',
    'unverified',
    'needs additional',
    'poorly written',
    'expand this',
    'more citations needed'
]


class QualityScorer:
    """
    Avalia a qualidade de um artigo da Wikipédia.

    Critérios:
      1. Dimensão do artigo        (0-25 pts)
      2. Nº de secções             (0-25 pts)
      3. Secções de referência     (0-25 pts)  ← fix Fase 3
      4. Ausência de flags Wiki    (0-25 pts)

    Score final: 0 → 100
    """

    def __init__(self):
        logger.info("QualityScorer iniciado.")

    def evaluate(self, article: dict) -> dict:
        text     = article.get('text', '')
        sections = article.get('sections', [])

        # ── Fix: usar secções de referência como proxy ─────────────────
        ref_section_count = self._count_reference_sections(sections)

        scores = {
            'length'    : self._score_length(len(text)),
            'sections'  : self._score_sections(len(sections)),
            'references': self._score_ref_sections(ref_section_count),
            'flags'     : self._score_flags(text)
        }

        total       = sum(scores.values())
        label       = self._score_to_label(total)
        flags_found = self._find_flags(text)

        logger.info(
            f"Quality score: {total}/100 ({label}) | "
            f"flags encontradas: {len(flags_found)} | "
            f"secções de ref: {ref_section_count}"
        )

        return {
            'total'      : total,
            'label'      : label,
            'breakdown'  : scores,
            'flags_found': flags_found,
            'details'    : {
                'char_count'       : len(text),
                'section_count'    : len(sections),
                'ref_section_count': ref_section_count
            }
        }

    # ------------------------------------------------------------------ #
    #  Critérios                                                           #
    # ------------------------------------------------------------------ #

    def _score_length(self, char_count: int) -> int:
        if char_count < 1_000:  return 0
        if char_count < 5_000:  return 8
        if char_count < 20_000: return 15
        if char_count < 50_000: return 20
        return 25

    def _score_sections(self, section_count: int) -> int:
        if section_count == 0:  return 0
        if section_count <= 3:  return 8
        if section_count <= 8:  return 15
        if section_count <= 15: return 20
        return 25

    def _score_ref_sections(self, ref_count: int) -> int:
        """
        Usa o nº de secções de referência/notas como proxy de credibilidade.
        A wikipedia-api remove os marcadores [1][2] do texto,
        mas mantém as secções 'References', 'Notes', 'Bibliography', etc.
        """
        if ref_count == 0: return 0
        if ref_count == 1: return 15
        if ref_count == 2: return 20
        return 25

    def _score_flags(self, text: str) -> int:
        flags = self._find_flags(text)
        count = len(flags)
        if count == 0: return 25
        if count == 1: return 15
        if count == 2: return 8
        return 0

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _count_reference_sections(self, sections: list) -> int:
        """
        Conta secções cujo título indicia referências/bibliografia.
        Estas secções existem mesmo quando o texto limpo não tem [1][2].
        """
        ref_titles = {
            'references', 'notes', 'bibliography',
            'further reading', 'sources', 'citations',
            'footnotes', 'external links'
        }
        return sum(
            1 for s in sections
            if s.get('title', '').lower().strip() in ref_titles
        )

    def _find_flags(self, text: str) -> list:
        text_lower = text.lower()
        return [f for f in WIKI_WARNING_FLAGS if f in text_lower]

    def _score_to_label(self, score: int) -> str:
        if score >= 80: return "🟢 Excelente"
        if score >= 60: return "🟡 Bom"
        if score >= 40: return "🟠 Razoável"
        if score >= 20: return "🔴 Fraco"
        return "⛔ Muito Fraco"