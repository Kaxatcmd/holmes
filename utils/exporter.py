import os
import json
from datetime import datetime
from utils.logger import get_logger
from utils.paths import EXPORTS_DIR

logger = get_logger('exporter')


class Exporter:
    """
    Exporta relatórios Holmes para ficheiros .txt e .json
    """

    def __init__(self):
        os.makedirs(EXPORTS_DIR, exist_ok=True)
        logger.info(f"Exporter iniciado | destino: {EXPORTS_DIR}")

    def export_txt(
        self,
        article  : dict,
        quality  : dict,
        relevance: dict,
        ai       : dict
    ) -> str:
        """
        Exporta relatório completo em formato texto legível.
        Devolve o caminho do ficheiro criado.
        """
        filename  = self._make_filename(article['title'], 'txt')
        filepath  = os.path.join(EXPORTS_DIR, filename)
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        q = quality
        r = relevance

        hits_str = '\n'.join(
            f"    • '{h['keyword']}' → {h['count']}x"
            for h in r.get('hits', [])[:8]
        ) or "    (nenhuma keyword encontrada)"

        flags_str = '\n'.join(
            f"    ⚠  {f}" for f in q.get('flags_found', [])
        ) or "    Nenhuma flag de aviso encontrada"

        # Barra visual de score IA
        ai_score = ai.get('ai_score', 0)
        filled   = int(ai_score * 30) if ai_score >= 0 else 0
        bar      = '█' * filled + '░' * (30 - filled)

        m = ai.get('metrics', {})
        s = ai.get('stats',   {})

        content = f"""
╔══════════════════════════════════════════════════════════╗
║                  HOLMES — RELATÓRIO COMPLETO             ║
╚══════════════════════════════════════════════════════════╝

  Gerado em : {timestamp}
  Artigo    : {article['title']}
  URL       : {article['url']}
  Dimensão  : {article['length']:,} caracteres

══════════════════════════════════════════════════════════

  SCORE DE QUALIDADE: {q['total']}/100  {q['label']}

  ├─ Dimensão do artigo    : {q['breakdown']['length']:>3}/25 pts
  │    → {q['details']['char_count']:,} caracteres
  │
  ├─ Estrutura (secções)   : {q['breakdown']['sections']:>3}/25 pts
  │    → {q['details']['section_count']} secções encontradas
  │
  ├─ Secções de referência : {q['breakdown']['references']:>3}/25 pts
  │    → {q['details']['ref_section_count']} secções de referência
  │
  └─ Flags de aviso        : {q['breakdown']['flags']:>3}/25 pts
{flags_str}

══════════════════════════════════════════════════════════

  RELEVÂNCIA TEMÁTICA: {r['label']}  (score: {r['score']})

  Tema    : {r.get('theme')    or 'Não definido'}
  Subtema : {r.get('subtheme') or 'Não definido'}

  Keywords encontradas ({r['hit_count']}/{r['total_kw']}):
{hits_str}

══════════════════════════════════════════════════════════

  DETEÇÃO DE IA: {ai['label']}

  Score : {ai_score:.3f} / 1.000
  [{bar}]

  0.00 ─────── 0.35 ─────── 0.60 ─────── 1.00
  Humano         Inconclusivo            IA

  Métricas:
  ├─ Burstiness (variação de frase) : {m.get('burstiness', 'N/A')}
  ├─ Vocabulário (diversidade TTR)  : {m.get('vocabulary', 'N/A')}
  ├─ Repetição (padrões sintáticos) : {m.get('repetition', 'N/A')}
  └─ Uniformidade gramatical (POS)  : {m.get('pos',        'N/A')}

  Estatísticas:
  ├─ Frases analisadas  : {s.get('sentence_count', 'N/A')}
  ├─ Total de palavras  : {s.get('word_count',     'N/A')}
  ├─ Palavras únicas    : {s.get('unique_words',   'N/A')}
  └─ Média palavras/fr. : {s.get('avg_sent_len',   'N/A')}

══════════════════════════════════════════════════════════
  NOTA: Esta análise é estatística e indicativa.
        Não substitui verificação humana especializada.
══════════════════════════════════════════════════════════
""".strip()

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"Relatório TXT exportado: {filepath}")
        return filepath

    def export_json(
        self,
        article  : dict,
        quality  : dict,
        relevance: dict,
        ai       : dict
    ) -> str:
        """
        Exporta relatório completo em formato JSON estruturado.
        Devolve o caminho do ficheiro criado.
        """
        filename = self._make_filename(article['title'], 'json')
        filepath = os.path.join(EXPORTS_DIR, filename)

        payload = {
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'article': {
                'title'  : article['title'],
                'url'    : article['url'],
                'length' : article['length'],
                'summary': article['summary'][:500]
            },
            'quality'  : quality,
            'relevance': relevance,
            'ai'       : ai
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        logger.info(f"Relatório JSON exportado: {filepath}")
        return filepath

    # ------------------------------------------------------------------ #
    #  Helper                                                              #
    # ------------------------------------------------------------------ #

    def _make_filename(self, title: str, ext: str) -> str:
        """Gera um nome de ficheiro seguro a partir do título do artigo."""
        safe  = ''.join(c if c.isalnum() or c in ' _-' else '_' for c in title)
        safe  = safe.strip().replace(' ', '_')[:40]
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"holmes_{safe}_{stamp}.{ext}"