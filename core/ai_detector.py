import statistics
from collections import Counter

import nltk

from utils.logger import get_logger

# ── Importação defensiva do transformers ─────────────────────────────────
try:
    from transformers import pipeline
    TRANSFORMERS_OK = True
except ImportError:
    TRANSFORMERS_OK = False

logger = get_logger('ai_detector')

# ── Garantir recursos NLTK disponíveis ────────────────────────────────────
def _ensure_nltk():
    resources = [
        ('tokenizers/punkt',                    'punkt'),
        ('tokenizers/punkt_tab',                'punkt_tab'),
        ('taggers/averaged_perceptron_tagger',  'averaged_perceptron_tagger'),
    ]
    for path, name in resources:
        try:
            nltk.data.find(path)
        except LookupError:
            logger.info(f"A descarregar recurso NLTK: '{name}'...")
            nltk.download(name, quiet=True)

_ensure_nltk()


class AIDetector:
    """
    Analisa texto e estima a probabilidade de ter sido gerado por IA.

    Métricas utilizadas:
      1. Burstiness        — variação no comprimento das frases
      2. Vocabulário único — diversidade lexical
      3. Repetição         — padrões sintáticos repetidos
      4. Uniformidade POS  — diversidade gramatical

    Score final: 0.0 → 1.0
      0.0 = claramente humano
      1.0 = claramente gerado por IA
    """

    # Limiares de classificação
    THRESHOLD_HUMAN    = 0.35
    THRESHOLD_MIXED    = 0.60

    # Termos técnicos excluídos do cálculo TTR por tema
    TECHNICAL_TERMS = {
        'History'    : ['empire', 'war', 'king', 'dynasty', 'century',
                        'kingdom', 'treaty', 'republic', 'colonial',
                        'emperor', 'revolution', 'territory'],
        'Science'    : ['atom', 'mass', 'energy', 'force', 'wave',
                        'orbit', 'galaxy', 'dose', 'patient', 'clinical',
                        'cell', 'protein', 'quantum', 'particle',
                        'universe', 'stellar', 'nuclear'],
        'Technology' : ['network', 'signal', 'data', 'system', 'digital',
                        'model', 'algorithm', 'software', 'hardware',
                        'output', 'input', 'layer', 'training', 'token']
    }

    def __init__(self):
        # Hugging Face — carregamento lazy
        self._hf_pipeline = None
        self._hf_available = TRANSFORMERS_OK
        logger.info("AIDetector iniciado.")

    def analyze(self, text: str, theme: str = None) -> dict:
        """
        Analisa o texto e devolve um relatório completo de deteção.
        """
        if not text or len(text.strip()) < 100:
            logger.warning("Texto demasiado curto para análise fiável.")
            return self._insufficient_text()

        # Tokenizar em frases e palavras
        sentences = nltk.sent_tokenize(text)
        words     = nltk.word_tokenize(text.lower())
        words     = [w for w in words if w.isalpha()]  # só palavras reais

        if len(sentences) < 5:
            logger.warning("Poucas frases para análise fiável.")
            return self._insufficient_text()

        # ── Calcular métricas ──────────────────────────────────────────
        burstiness_score  = self._calc_burstiness(sentences)
        vocabulary_score  = self._calc_vocabulary_diversity(words, theme=theme)
        repetition_score  = self._calc_repetition(sentences)
        pos_score         = self._calc_pos_uniformity(sentences[:50])

        # ── Score final ponderado ──────────────────────────────────────
        # Pesos baseados na relevância académica de cada métrica
        weights = {
            'burstiness' : 0.40,   # métrica mais discriminante
            'vocabulary' : 0.25,
            'repetition' : 0.20,
            'pos'        : 0.15
        }

        ai_score = (
            burstiness_score  * weights['burstiness'] +
            vocabulary_score  * weights['vocabulary'] +
            repetition_score  * weights['repetition'] +
            pos_score         * weights['pos']
        )
        ai_score = round(min(max(ai_score, 0.0), 1.0), 3)

        # ── Camada HF (RoBERTa) ────────────────────────────────────────
        hf_score = self._calc_hf_score(text)
        if hf_score >= 0:
            final_score = (ai_score * 0.40) + (hf_score * 0.60)
            final_score = round(min(max(final_score, 0.0), 1.0), 3)
            hf_available = True
        else:
            final_score = ai_score
            hf_available = False

        label, color = self._score_to_label(final_score)

        logger.info(
            f"AI Detection | score: {final_score} ({label}) | "
            f"heuristic: {ai_score:.2f} | hf: {hf_score:.2f} | "
            f"burst: {burstiness_score:.2f} | "
            f"vocab: {vocabulary_score:.2f} | "
            f"rep: {repetition_score:.2f} | "
            f"pos: {pos_score:.2f}"
        )

        return {
            'ai_score'     : final_score,
            'label'        : label,
            'color'        : color,
            'hf_score'     : round(hf_score, 3),
            'hf_available' : hf_available,
            'metrics'      : {
                'burstiness' : round(burstiness_score, 3),
                'vocabulary' : round(vocabulary_score, 3),
                'repetition' : round(repetition_score, 3),
                'pos'        : round(pos_score, 3),
            },
            'stats'        : {
                'sentence_count' : len(sentences),
                'word_count'     : len(words),
                'unique_words'   : len(set(words)),
                'avg_sent_len'   : round(
                    statistics.mean([len(s.split()) for s in sentences]), 1
                ),
            },
            'sufficient'   : True
        }

    # ------------------------------------------------------------------ #
    #  Hugging Face — RoBERTa OpenAI Detector                              #
    # ------------------------------------------------------------------ #

    def _load_hf_model(self):
        """Carrega o modelo HF apenas uma vez (lazy loading)."""
        if not self._hf_available or self._hf_pipeline is not None:
            return
        try:
            self._hf_pipeline = pipeline(
                "text-classification",
                model="roberta-base-openai-detector"
            )
            logger.info("Modelo HF 'roberta-base-openai-detector' carregado.")
        except Exception as e:
            self._hf_available = False
            logger.warning(f"Falha ao carregar modelo HF: {e}")

    def _calc_hf_score(self, text: str) -> float:
        """
        Calcula o score de IA usando o modelo RoBERTa.
        Devolve -1.0 se o modelo não estiver disponível.
        """
        self._load_hf_model()
        if not self._hf_available or self._hf_pipeline is None:
            return -1.0
        try:
            # Limitar a ~512 tokens (aprox. 2000 caracteres)
            # truncation=True garante que o modelo não excede o limite mesmo
            # com textos em PT (onde BPE gera mais tokens por caracter especial)
            truncated = text[:2000]
            result = self._hf_pipeline(truncated, truncation=True)[0]
            label = result['label']
            score = result['score']
            # LABEL_1 = IA, LABEL_0 = Humano
            if label == 'LABEL_1':
                return score
            else:
                return 1.0 - score
        except Exception as e:
            logger.warning(f"Erro ao calcular score HF: {e}")
            return -1.0

    # ------------------------------------------------------------------ #
    #  Métrica 1 — Burstiness                                             #
    # ------------------------------------------------------------------ #

    def _calc_burstiness(self, sentences: list) -> float:
        """
        Mede a variação no comprimento das frases.

        Texto humano  → alta variação → burstiness ALTO → score AI BAIXO
        Texto IA      → baixa variação → burstiness BAIXO → score AI ALTO

        Fórmula: B = (std - mean) / (std + mean)
          B próximo de  1.0 = muito "bursty" (humano)
          B próximo de -1.0 = muito uniforme (IA)

        Convertemos para score AI: quanto MENOS bursty, MAIS IA.
        """
        lengths = [len(s.split()) for s in sentences]

        if len(lengths) < 2:
            return 0.5

        mean = statistics.mean(lengths)
        std  = statistics.stdev(lengths)

        if mean + std == 0:
            return 0.5

        # B ∈ [-1, 1] onde 1 = muito humano, -1 = muito IA
        B = (std - mean) / (std + mean)

        # Converter para score AI ∈ [0, 1]
        # B = 1  → score AI = 0.0  (humano)
        # B = -1 → score AI = 1.0  (IA)
        ai_score = round((1 - B) / 2, 3)

        logger.debug(
            f"Burstiness | mean={mean:.1f} std={std:.1f} "
            f"B={B:.3f} → AI score={ai_score}"
        )
        return ai_score

    # ------------------------------------------------------------------ #
    #  Métrica 2 — Diversidade de Vocabulário                             #
    # ------------------------------------------------------------------ #

    def _calc_vocabulary_diversity(self, words: list,
                                    theme: str = None) -> float:
        """
        Type-Token Ratio (TTR) — palavras únicas / total de palavras.

        Texto humano → vocabulário diverso → TTR ALTO → score AI BAIXO
        Texto IA     → repetição de termos → TTR BAIXO → score AI ALTO

        Usamos uma janela deslizante para evitar distorção em textos longos
        (TTR diminui naturalmente com textos maiores).
        """
        if len(words) < 10:
            return 0.5

        # Filtrar termos técnicos do tema para não penalizar artigos científicos
        filtered = words
        if theme and theme in self.TECHNICAL_TERMS:
            stop = set(self.TECHNICAL_TERMS[theme])
            filtered = [w for w in words if w not in stop]
            excluded = len(words) - len(filtered)
            logger.debug(f"TTR | tema='{theme}' | {excluded} termos técnicos excluídos")
            if len(filtered) < 10:
                logger.debug("TTR | filtro revertido: palavras insuficientes após exclusão")
                filtered = words

        window  = 100   # analisar janelas de 100 palavras
        ratios  = []

        for i in range(0, len(filtered) - window, window // 2):
            chunk = filtered[i:i + window]
            ttr   = len(set(chunk)) / len(chunk)
            ratios.append(ttr)

        if not ratios:
            ttr = len(set(filtered)) / len(filtered)
            ratios = [ttr]

        avg_ttr = statistics.mean(ratios)

        # TTR alto (0.8+) → texto diverso → humano → AI score baixo
        # TTR baixo (0.4-) → repetitivo → IA → AI score alto
        # Mapeamos: TTR 0.4→1.0 para AI score 1.0→0.0
        ai_score = max(0.0, min(1.0, (0.85 - avg_ttr) / 0.45))

        logger.debug(f"Vocabulary TTR={avg_ttr:.3f} → AI score={ai_score:.3f}")
        return ai_score

    # ------------------------------------------------------------------ #
    #  Métrica 3 — Repetição de Padrões Sintáticos                        #
    # ------------------------------------------------------------------ #

    def _calc_repetition(self, sentences: list) -> float:
        """
        Deteta frases que começam com os mesmos padrões.

        Texto IA tende a começar muitas frases com:
        "The X is...", "It is...", "This X...", "In addition...", etc.
        """
        if len(sentences) < 3:
            return 0.5

        # Extrair as primeiras 2 palavras de cada frase (lowercase)
        starters = []
        for s in sentences:
            words = s.strip().split()
            if len(words) >= 2:
                starters.append(' '.join(words[:2]).lower())

        if not starters:
            return 0.5

        # Contar frequência de cada starter
        counts  = Counter(starters)
        total   = len(starters)

        # Starters repetidos (aparecem mais de 1 vez)
        repeated = sum(c for c in counts.values() if c > 1)
        rep_ratio = repeated / total

        # Padrões típicos de IA
        ai_starters = [
            'the ', 'it is', 'this is', 'in the', 'in addition',
            'furthermore', 'moreover', 'however', 'therefore',
            'as a', 'one of', 'there are', 'it was', 'this was'
        ]
        ai_starter_hits = sum(
            1 for s in starters
            if any(s.startswith(p) for p in ai_starters)
        )
        ai_starter_ratio = ai_starter_hits / total

        # Score combinado
        ai_score = round(
            (rep_ratio * 0.5) + (ai_starter_ratio * 0.5), 3
        )

        logger.debug(
            f"Repetition | rep_ratio={rep_ratio:.3f} "
            f"ai_starter_ratio={ai_starter_ratio:.3f} "
            f"→ AI score={ai_score:.3f}"
        )
        return min(ai_score, 1.0)

    # ------------------------------------------------------------------ #
    #  Métrica 4 — Uniformidade Gramatical (POS Tagging)                  #
    # ------------------------------------------------------------------ #

    def _calc_pos_uniformity(self, sentences: list) -> float:
        """
        Analisa a distribuição de Part-of-Speech (POS) tags.

        Texto humano → uso variado de verbos, adjetivos, interjeições
        Texto IA     → dominância de substantivos e verbos auxiliares,
                       poucos adjetivos criativos, raras interjeições

        Calculamos o rácio Noun+AuxVerb vs total de tokens.
        """
        if not sentences:
            return 0.5

        try:
            # Taguear as primeiras frases (limitado por performance)
            sample_text = ' '.join(sentences[:30])
            tokens      = nltk.word_tokenize(sample_text)
            tagged      = nltk.pos_tag(tokens)
        except Exception as e:
            logger.warning(f"POS tagging falhou: {e}")
            return 0.5

        if not tagged:
            return 0.5

        total  = len(tagged)
        # Tags "neutras/IA" — substantivos, verbos auxiliares, determinantes
        neutral_tags = {'NN', 'NNS', 'NNP', 'NNPS', 'MD', 'DT', 'IN'}
        # Tags "humanas" — adjetivos criativos, advérbios, interjeições
        human_tags   = {'JJ', 'JJR', 'JJS', 'RB', 'RBR', 'UH', 'VBG'}

        neutral_count = sum(1 for _, tag in tagged if tag in neutral_tags)
        human_count   = sum(1 for _, tag in tagged if tag in human_tags)

        neutral_ratio = neutral_count / total
        human_ratio   = human_count   / total

        # Mais neutral → mais IA | Mais human → mais humano
        ai_score = max(0.0, min(1.0, neutral_ratio - human_ratio + 0.3))

        logger.debug(
            f"POS | neutral={neutral_ratio:.3f} human={human_ratio:.3f} "
            f"→ AI score={ai_score:.3f}"
        )
        return ai_score

    # ------------------------------------------------------------------ #
    #  Helpers                                                             #
    # ------------------------------------------------------------------ #

    def _score_to_label(self, score: float) -> tuple:
        if score <= self.THRESHOLD_HUMAN:
            return ("✅ Provavelmente Humano",  'green')
        if score <= self.THRESHOLD_MIXED:
            return ("⚠️ Inconclusivo / Misto",  'orange')
        return     ("🤖 Provavelmente IA",      'red')

    def _insufficient_text(self) -> dict:
        return {
            'ai_score'     : -1,
            'label'        : "⚪ Texto insuficiente",
            'color'        : 'gray',
            'hf_score'     : -1.0,
            'hf_available' : False,
            'metrics'      : {},
            'stats'        : {},
            'sufficient'   : False
        } 
# "Fix: add truncation=True to hf_pipeline call"    line: 188    by: Hwgo Gwedez
