import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from threading import Thread

from core.wiki_fetcher   import WikiFetcher
from core.filter_engine  import FilterEngine
from core.quality_scorer import QualityScorer
from core.ai_detector    import AIDetector
from core.database       import Database
from utils.logger        import get_logger
from utils.exporter      import Exporter
from utils.dashboard     import Dashboard
from utils.paths         import CONFIG_PATH

logger = get_logger('ui.app')

with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)

# Tradução de temas e subtemas para português (as chaves EN são mantidas para a API)
TRANSLATIONS = {
    "themes": {
        "History":    "História",
        "Science":    "Ciências",
        "Technology": "Tecnologia",
    },
    "subthemes": {
        "Societies":              "Sociedades",
        "Civilizations":          "Civilizações",
        "Geopolitics":            "Geopolítica",
        "Medicine":               "Medicina",
        "Astronomy":              "Astronomia",
        "Physics":                "Física",
        "Chemistry":              "Química",
        "Communications":         "Comunicações",
        "Industrial Revolutions": "Revoluções Industriais",
        "Generative AI":          "IA Generativa",
    }
}
_EN_THEMES    = {v: k for k, v in TRANSLATIONS["themes"].items()}
_EN_SUBTHEMES = {v: k for k, v in TRANSLATIONS["subthemes"].items()}


class HolmesApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.fetcher   = WikiFetcher()
        self.filter    = FilterEngine()
        self.scorer    = QualityScorer()
        self.detector  = AIDetector()
        self.db        = Database()
        self.exporter  = Exporter()
        self.dashboard = Dashboard(self)

        self.current_article   = None
        self.current_quality   = None
        self.current_relevance = None
        self.current_ai        = None

        self._configure_window()
        self._build_ui()
        # Handler de fecho — persiste a cache antes de fechar
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        logger.info("Interface Holmes v0.3.0 iniciada.")

    # ------------------------------------------------------------------ #
    #  Configuração                                                        #
    # ------------------------------------------------------------------ #

    def _configure_window(self):
        self.title(f"🔍 {CONFIG['app_name']} v{CONFIG['version']}")
        self.geometry("980x720")
        self.minsize(800, 580)
        self.configure(bg="#1e1e2e")

    # ------------------------------------------------------------------ #
    #  Build UI                                                            #
    # ------------------------------------------------------------------ #

    def _build_ui(self):
        self._build_header()
        self._build_search_panel()
        self._build_action_bar()
        self._build_score_bar()
        self._build_notebook()
        self._build_status_bar()

    def _build_header(self):
        header = tk.Frame(self, bg="#181825", pady=10)
        header.pack(fill=tk.X)

        # Silhuetas — pack LEFT/RIGHT antes do centro para que o expand funcione
        self._make_holmes_silhouette(header).pack(side=tk.LEFT, padx=10)
        self._make_holmes_silhouette(header).pack(side=tk.RIGHT, padx=10)

        # Texto central — mantido igual
        center = tk.Frame(header, bg="#181825")
        center.pack(side=tk.LEFT, expand=True)
        tk.Label(
            center, text="🔍 Holmes",
            font=("Helvetica", 24, "bold"),
            bg="#181825", fg="#cdd6f4"
        ).pack()
        tk.Label(
            center,
            text="Wikipedia Information & Disinformation Manager  •  v0.3.0",
            font=("Helvetica", 9),
            bg="#181825", fg="#6c7086"
        ).pack()

    def _make_holmes_silhouette(self, parent) -> tk.Canvas:
        """Desenha uma silhueta minimalista de Sherlock Holmes num Canvas."""
        c = tk.Canvas(parent, width=70, height=90,
                      bg="#181825", highlightthickness=0)
        clr = "#cdd6f4"
        # Cartola — corpo
        c.create_rectangle(20, 2, 50, 20, fill=clr, outline="")
        # Cartola — aba
        c.create_rectangle(10, 20, 60, 26, fill=clr, outline="")
        # Cabeça
        c.create_oval(22, 26, 48, 48, fill=clr, outline="")
        # Cachimbo
        c.create_line(46, 38, 63, 41, fill=clr, width=2)
        c.create_oval(61, 39, 67, 45, fill=clr, outline="")
        # Capa vitoriana
        c.create_polygon(18, 48, 52, 48, 68, 90, 2, 90,
                         fill=clr, outline="")
        return c

    def _build_search_panel(self):
        panel = tk.Frame(self, bg="#1e1e2e", pady=10, padx=20)
        panel.pack(fill=tk.X)

        row1 = tk.Frame(panel, bg="#1e1e2e")
        row1.pack(fill=tk.X, pady=(0, 8))

        tk.Label(row1, text="Tema:", bg="#1e1e2e",
                 fg="#cdd6f4", font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(0,5))
        self.theme_var = tk.StringVar()
        self.theme_combo = ttk.Combobox(
            row1, textvariable=self.theme_var,
            values=[TRANSLATIONS["themes"].get(t, t) for t in CONFIG['themes'].keys()],
            state='readonly', width=20
        )
        self.theme_combo.pack(side=tk.LEFT, padx=(0,20))
        self.theme_combo.bind("<<ComboboxSelected>>", self._on_theme_change)

        tk.Label(row1, text="Subtema:", bg="#1e1e2e",
                 fg="#cdd6f4", font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(0,5))
        self.subtheme_var = tk.StringVar()
        self.subtheme_combo = ttk.Combobox(
            row1, textvariable=self.subtheme_var,
            state='readonly', width=25
        )
        self.subtheme_combo.pack(side=tk.LEFT)

        row2 = tk.Frame(panel, bg="#1e1e2e")
        row2.pack(fill=tk.X)

        tk.Label(row2, text="Pesquisar:", bg="#1e1e2e",
                 fg="#cdd6f4", font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(0,5))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            row2, textvariable=self.search_var,
            font=("Helvetica", 11), bg="#313244",
            fg="#cdd6f4", insertbackground="#cdd6f4",
            relief=tk.FLAT, width=42
        )
        self.search_entry.pack(side=tk.LEFT, padx=(0,10), ipady=5)
        self.search_entry.bind("<Return>", lambda e: self._on_search())

        # Seletor de idioma — valor interno mapeado pela posição da lista
        self._lang_options = [('en', "🇬🇧 English"), ('pt', "🇵🇹 Português")]
        self.lang_var = tk.StringVar(value="🇬🇧 English")
        ttk.Combobox(
            row2, textvariable=self.lang_var,
            values=[label for _, label in self._lang_options],
            state='readonly', width=14
        ).pack(side=tk.LEFT, padx=(0,8))

        self.search_btn = tk.Button(
            row2, text="Pesquisar", command=self._on_search,
            bg="#89b4fa", fg="#1e1e2e",
            font=("Helvetica", 10, "bold"),
            relief=tk.FLAT, padx=15, pady=5, cursor="hand2"
        )
        self.search_btn.pack(side=tk.LEFT, padx=(0,8))

        tk.Button(
            row2, text="Histórico", command=self._load_history,
            bg="#313244", fg="#cdd6f4",
            font=("Helvetica", 10),
            relief=tk.FLAT, padx=12, pady=5, cursor="hand2"
        ).pack(side=tk.LEFT)

    def _build_action_bar(self):
        """Barra de ações — disponível após uma pesquisa."""
        bar = tk.Frame(self, bg="#1e1e2e", padx=20, pady=4)
        bar.pack(fill=tk.X)

        tk.Button(
            bar, text="📊 Dashboard",
            command=self._open_dashboard,
            bg="#cba6f7", fg="#1e1e2e",
            font=("Helvetica", 9, "bold"),
            relief=tk.FLAT, padx=12, pady=4, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0,8))

        tk.Button(
            bar, text="💾 Exportar TXT",
            command=self._export_txt,
            bg="#a6e3a1", fg="#1e1e2e",
            font=("Helvetica", 9, "bold"),
            relief=tk.FLAT, padx=12, pady=4, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0,8))

        tk.Button(
            bar, text="📋 Exportar JSON",
            command=self._export_json,
            bg="#fab387", fg="#1e1e2e",
            font=("Helvetica", 9, "bold"),
            relief=tk.FLAT, padx=12, pady=4, cursor="hand2"
        ).pack(side=tk.LEFT, padx=(0,8))

        tk.Button(
            bar, text="🗑 Limpar Histórico",
            command=self._clear_history,
            bg="#f38ba8", fg="#1e1e2e",
            font=("Helvetica", 9, "bold"),
            relief=tk.FLAT, padx=12, pady=4, cursor="hand2"
        ).pack(side=tk.RIGHT)

    def _build_score_bar(self):
        """Barra de scores visível com Qualidade, Relevância e Deteção IA."""
        style = ttk.Style()
        style.configure("Blue.Horizontal.TProgressbar",
                        troughcolor="#313244", background="#89b4fa", borderwidth=0)
        style.configure("Green.Horizontal.TProgressbar",
                        troughcolor="#313244", background="#a6e3a1", borderwidth=0)
        style.configure("Red.Horizontal.TProgressbar",
                        troughcolor="#313244", background="#f38ba8", borderwidth=0)

        bar_frame = tk.Frame(self, bg="#181825", padx=20, pady=6)
        bar_frame.pack(fill=tk.X)

        def make_block(icon_label, pb_style):
            block = tk.Frame(bar_frame, bg="#181825", padx=10)
            block.pack(side=tk.LEFT, expand=True, fill=tk.X)
            tk.Label(block, text=icon_label, bg="#181825",
                     fg="#6c7086", font=("Helvetica", 9)).pack(anchor=tk.W)
            val = tk.Label(block, text="—", bg="#181825",
                           fg="#cdd6f4", font=("Helvetica", 10, "bold"))
            val.pack(anchor=tk.W)
            pb = ttk.Progressbar(block, style=pb_style,
                                 orient=tk.HORIZONTAL, maximum=100)
            pb.pack(fill=tk.X, pady=(2, 0))
            return val, pb

        self._sq_lbl, self._sq_pb = make_block("📊 Qualidade",  "Blue.Horizontal.TProgressbar")
        tk.Frame(bar_frame, bg="#313244", width=1).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        self._sr_lbl, self._sr_pb = make_block("🎯 Relevância", "Green.Horizontal.TProgressbar")
        tk.Frame(bar_frame, bg="#313244", width=1).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        self._si_lbl, self._si_pb = make_block("🤖 IA",          "Red.Horizontal.TProgressbar")

    def _update_score_bar(self, quality, relevance, ai):
        """Atualiza os valores e barras de progresso após cada pesquisa."""
        if quality:
            self._sq_lbl.config(text=f"{quality['total']}/100")
            self._sq_pb['value'] = quality['total']
        else:
            self._sq_lbl.config(text="—")
            self._sq_pb['value'] = 0

        if relevance and relevance['score'] >= 0:
            self._sr_lbl.config(text=relevance['label'])
            self._sr_pb['value'] = relevance['score'] * 100
        else:
            self._sr_lbl.config(text="—")
            self._sr_pb['value'] = 0

        ai_score = ai.get('ai_score', -1) if ai else -1
        if ai_score >= 0:
            self._si_lbl.config(text=f"{ai_score:.3f}")
            self._si_pb['value'] = ai_score * 100
        else:
            self._si_lbl.config(text="—")
            self._si_pb['value'] = 0

    def _build_notebook(self):
        panel = tk.Frame(self, bg="#1e1e2e", padx=20, pady=8)
        panel.pack(fill=tk.BOTH, expand=True)

        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TNotebook",     background="#1e1e2e", borderwidth=0)
        style.configure("TNotebook.Tab", background="#313244",
                        foreground="#cdd6f4", padding=[12, 5])
        style.map("TNotebook.Tab",
                  background=[("selected", "#89b4fa")],
                  foreground=[("selected", "#1e1e2e")])

        self.notebook = ttk.Notebook(panel)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        tabs = [
            ("  Resumo  ",       'summary_text'),
            ("  Texto Completo  ",'full_text'),
            ("  Secções  ",      'sections_text'),
            ("  🔬 Análise  ",   'analysis_text'),
            ("  🤖 Deteção IA  ",'ai_text'),
            ("  📋 Histórico  ", 'history_text'),
        ]
        for label, attr in tabs:
            tab = tk.Frame(self.notebook, bg="#181825")
            self.notebook.add(tab, text=label)
            setattr(self, attr, self._make_textbox(tab))

    def _make_textbox(self, parent) -> tk.Text:
        frame = tk.Frame(parent, bg="#181825")
        frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        sb = tk.Scrollbar(frame)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        tb = tk.Text(
            frame, bg="#181825", fg="#cdd6f4",
            font=("Helvetica", 10), relief=tk.FLAT,
            wrap=tk.WORD, yscrollcommand=sb.set,
            state=tk.DISABLED, padx=10, pady=10
        )
        tb.pack(fill=tk.BOTH, expand=True)
        sb.config(command=tb.yview)
        return tb

    def _build_status_bar(self):
        self.status_var = tk.StringVar(value="Holmes v0.2.0 — Pronto.")
        tk.Label(
            self, textvariable=self.status_var,
            bg="#181825", fg="#6c7086",
            font=("Helvetica", 9), anchor=tk.W, padx=10
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # ------------------------------------------------------------------ #
    #  Eventos — Pesquisa                                                  #
    # ------------------------------------------------------------------ #

    def _on_theme_change(self, event=None):
        selected_pt = self.theme_var.get()
        selected_en = _EN_THEMES.get(selected_pt, selected_pt)
        subthemes_en = CONFIG['themes'].get(selected_en, [])
        self.subtheme_combo['values'] = [TRANSLATIONS["subthemes"].get(s, s) for s in subthemes_en]
        self.subtheme_combo.set('')

    def _on_search(self):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("Holmes", "Por favor insere um termo de pesquisa.")
            return
        self._set_status(f"⏳ A analisar: '{query}'...")
        self.search_btn.config(state=tk.DISABLED)
        self._clear_results()
        Thread(target=self._fetch_and_display, args=(query,), daemon=True).start()

    def _fetch_and_display(self, query: str):
        # Resolve os nomes PT de volta às chaves EN para a API e FilterEngine
        theme_pt    = self.theme_var.get()
        subtheme_pt = self.subtheme_combo.get()
        theme    = _EN_THEMES.get(theme_pt, theme_pt)
        subtheme = _EN_SUBTHEMES.get(subtheme_pt, subtheme_pt)

        # Resolve o idioma selecionado para o código interno ('en' ou 'pt')
        lang_label = self.lang_var.get()
        language   = next((code for code, label in self._lang_options if label == lang_label), 'en')

        article   = self.fetcher.fetch(query, language=language)
        quality   = self.scorer.evaluate(article)                  if article else None
        relevance = self.filter.evaluate(article, theme, subtheme,
                                         language=language) if article else None
        ai        = self.detector.analyze(article.get('text',''), theme=theme)  if article else None

        if article and quality and relevance and ai:
            self.db.save_search(
                query, article, quality, relevance,
                ai=ai, theme=theme, subtheme=subtheme
            )

        self.after(0, self._display_results, article, quality, relevance, ai, query)

    def _display_results(self, article, quality, relevance, ai, query):
        self.search_btn.config(state=tk.NORMAL)

        if article is None:
            self._set_status(f"❌ '{query}' não encontrado.")
            messagebox.showerror("Holmes", f"Página '{query}' não encontrada.")
            return

        self.current_article   = article
        self.current_quality   = quality
        self.current_relevance = relevance
        self.current_ai        = ai

        self._write_to(self.summary_text,
            f"📖 {article['title']}\n{'─'*60}\n"
            f"🔗 {article['url']}\n"
            f"📏 {article['length']:,} caracteres\n\n"
            f"{article['summary']}"
        )
        self._write_full_text(self.full_text, article)

        sec_str = f"📚 Secções: {article['title']}\n{'─'*60}\n\n"
        for s in article['sections']:
            indent = "  " * s['level']
            prefix = "►" if s['level'] == 0 else "·"
            sec_str += f"{indent}{prefix} {s['title']}\n"
        self._write_to(self.sections_text, sec_str)

        self._write_to(self.analysis_text,
            self._build_analysis_report(article, quality, relevance))
        self._write_to(self.ai_text,
            self._build_ai_report(article, ai))

        self._set_status(
            f"✅ '{article['title']}' | "
            f"Qualidade: {quality['total']}/100 | "
            f"Relevância: {relevance['label']} | "
            f"IA: {ai['label']}"
        )
        self._update_score_bar(quality, relevance, ai)
        self.notebook.select(4)

    # ------------------------------------------------------------------ #
    #  Eventos — Ações                                                     #
    # ------------------------------------------------------------------ #

    def _open_dashboard(self):
        if not self.current_article:
            messagebox.showinfo("Holmes", "Faz primeiro uma pesquisa.")
            return
        self.dashboard.show(
            self.current_article,
            self.current_quality,
            self.current_relevance,
            self.current_ai
        )

    def _export_txt(self):
        if not self.current_article:
            messagebox.showinfo("Holmes", "Faz primeiro uma pesquisa.")
            return
        path = self.exporter.export_txt(
            self.current_article,
            self.current_quality,
            self.current_relevance,
            self.current_ai
        )
        messagebox.showinfo(
            "Holmes — Exportado",
            f"Relatório TXT guardado em:\n{path}"
        )
        self._set_status(f"💾 TXT exportado: {os.path.basename(path)}")

    def _export_json(self):
        if not self.current_article:
            messagebox.showinfo("Holmes", "Faz primeiro uma pesquisa.")
            return
        path = self.exporter.export_json(
            self.current_article,
            self.current_quality,
            self.current_relevance,
            self.current_ai
        )
        messagebox.showinfo(
            "Holmes — Exportado",
            f"Relatório JSON guardado em:\n{path}"
        )
        self._set_status(f"📋 JSON exportado: {os.path.basename(path)}")

    def _clear_history(self):
        if messagebox.askyesno(
            "Holmes", "Tens a certeza que queres apagar todo o histórico?"
        ):
            self.db.clear_history()
            self._write_to(self.history_text, "📋 Histórico apagado.")
            self._set_status("🗑 Histórico apagado.")

    def _load_history(self):
        history = self.db.get_history()
        if not history:
            self._write_to(self.history_text, "📋 Histórico vazio.")
            self.notebook.select(5)
            return

        lines = f"📋 HISTÓRICO ({len(history)} registos)\n{'═'*60}\n\n"
        for row in history:
            ai_info = ""
            if row.get('ai_score') is not None and row['ai_score'] >= 0:
                ai_info = f"\n  🤖 IA          : {row['ai_score']:.3f} — {row.get('ai_label','N/A')}"

            lines += (
                f"[{row['searched_at']}]\n"
                f"  🔍 Query      : {row['query']}\n"
                f"  📖 Artigo    : {row['title']}\n"
                f"  🏷  Tema      : {row.get('theme') or '—'} › {row.get('subtheme') or '—'}\n"
                f"  📊 Qualidade  : {row['quality_score']}/100 — {row['quality_label']}\n"
                f"  🎯 Relevância : {row['relevance_label']}"
                f"{ai_info}\n"
                f"  {'─'*52}\n"
            )

        self._write_to(self.history_text, lines)
        self.notebook.select(5)

    # ------------------------------------------------------------------ #
    #  Relatórios                                                          #
    # ------------------------------------------------------------------ #

    def _build_analysis_report(self, article, quality, relevance) -> str:
        q = quality
        r = relevance

        hits_str  = '\n'.join(
            f"    • '{h['keyword']}' → {h['count']}x"
            for h in r['hits'][:8]
        ) or "    (nenhuma keyword encontrada)"

        flags_str = '\n'.join(
            f"    ⚠  {f}" for f in q['flags_found']
        ) or "    ✅ Nenhuma flag de aviso encontrada"

        return f"""
🔬 RELATÓRIO HOLMES
{'═'*55}

📖 Artigo : {article['title']}
🔗 URL    : {article['url']}

{'─'*55}
📊 SCORE DE QUALIDADE: {q['total']}/100  {q['label']}
{'─'*55}

  Dimensão do artigo    : {q['breakdown']['length']:>3}/25 pts
    → {q['details']['char_count']:,} caracteres

  Estrutura (secções)   : {q['breakdown']['sections']:>3}/25 pts
    → {q['details']['section_count']} secções encontradas

  Secções de referência : {q['breakdown']['references']:>3}/25 pts
    → {q['details']['ref_section_count']} secções de referência

  Flags de aviso        : {q['breakdown']['flags']:>3}/25 pts
{flags_str}

{'─'*55}
🎯 RELEVÂNCIA TEMÁTICA: {r['label']}  (score: {r['score']})
{'─'*55}

  Tema    : {r.get('theme')    or 'Não definido'}
  Subtema : {r.get('subtheme') or 'Não definido'}

  Keywords encontradas ({r['hit_count']}/{r['total_kw']}):
{hits_str}

{'═'*55}
""".strip()

    def _build_ai_report(self, article, ai) -> str:
        if not ai.get('sufficient'):
            return (
                f"🤖 DETEÇÃO DE IA — {article['title']}\n"
                f"{'═'*55}\n\n"
                f"⚪ Texto insuficiente para análise.\n"
            )
        m      = ai['metrics']
        s      = ai['stats']
        score  = ai['ai_score']
        filled = int(score * 30)
        bar    = '█' * filled + '░' * (30 - filled)

        # Secção HF condicional
        if ai.get('hf_available'):
            hf_section = f"""  Modelo LLM (RoBERTa)  : {ai.get('hf_score', -1):.3f}
    → Análise por modelo treinado em texto GPT"""
        else:
            hf_section = """  Modelo LLM            : Não disponível
    → Corre: pip install transformers torch"""

        return f"""
🤖 DETEÇÃO DE IA
{'═'*55}

📖 Artigo : {article['title']}

{'─'*55}
🎯 SCORE DE IA: {score:.3f} / 1.000
{'─'*55}

  [{bar}]
  {ai['label']}

  0.00 ──────── 0.35 ──────── 0.60 ──────── 1.00
  Humano           Inconclusivo            IA

{'─'*55}
📐 MÉTRICAS DETALHADAS
{'─'*55}

  Burstiness (variação de frase) : {m.get('burstiness','N/A')}
    → Baixo = uniforme (típico de IA)

  Vocabulário (diversidade TTR)  : {m.get('vocabulary','N/A')}
    → Alto = repetitivo (típico de IA)

  Repetição (padrões sintáticos) : {m.get('repetition','N/A')}
    → Alto = repetitivo (típico de IA)

  Uniformidade gramatical (POS)  : {m.get('pos','N/A')}
    → Alto = dominância de substantivos (típico de IA)

{'─'*55}
🧠 MODELO LLM (RoBERTa)
{'─'*55}

{hf_section}

{'─'*55}
📊 ESTATÍSTICAS DO TEXTO
{'─'*55}

  Frases analisadas : {s.get('sentence_count','N/A')}
  Total de palavras : {s.get('word_count','N/A')}
  Palavras únicas   : {s.get('unique_words','N/A')}
  Média palavras/fr.: {s.get('avg_sent_len','N/A')}

{'═'*55}
⚠️  NOTA: Esta análise é estatística e indicativa.
    Não substitui verificação humana especializada.
{'═'*55}
""".strip()

    # ------------------------------------------------------------------ #
    #  Helpers UI                                                          #
    # ------------------------------------------------------------------ #

    def _write_to(self, widget: tk.Text, content: str):
        widget.config(state=tk.NORMAL)
        widget.delete(1.0, tk.END)
        widget.insert(tk.END, content)
        widget.config(state=tk.DISABLED)

    def _write_full_text(self, widget: tk.Text, article: dict):
        """Escreve o texto completo com títulos de nível 0 em negrito."""
        widget.config(state=tk.NORMAL)
        widget.delete(1.0, tk.END)
        widget.tag_configure(
            "bold_title",
            font=("Helvetica", 11, "bold"),
            foreground="#89b4fa"
        )
        widget.tag_configure("sub_title", font=("Helvetica", 10, "italic"))
        for s in article.get('sections', []):
            indent = "  " * s['level']
            if s['level'] == 0:
                widget.insert(tk.END, f"\n{indent}{s['title']}\n", "bold_title")
            else:
                widget.insert(tk.END, f"\n{indent}{s['title']}\n", "sub_title")
            text = s.get('text', '')
            if text:
                widget.insert(tk.END, f"{text}\n")
        widget.config(state=tk.DISABLED)

    def _clear_results(self):
        for w in [self.summary_text, self.full_text,
                  self.sections_text, self.analysis_text, self.ai_text]:
            self._write_to(w, '')

    def _on_close(self):
        self.fetcher.save_cache()
        self.destroy()

    def _set_status(self, message: str):
        self.status_var.set(message)
        logger.info(message)