import tkinter as tk

from utils.logger import get_logger

logger = get_logger('dashboard')

# Importação defensiva do matplotlib
try:
    import matplotlib
    matplotlib.use('TkAgg')
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    MATPLOTLIB_OK = True
except ImportError:
    MATPLOTLIB_OK = False
    logger.warning("matplotlib não disponível — dashboard desativado.")

# Importação defensiva do mplcursors
try:
    import mplcursors
    MPLCURSORS_OK = True
except ImportError:
    MPLCURSORS_OK = False


class Dashboard:
    """
    Janela de dashboard com gráficos dos scores Holmes.
    Abre numa janela Toplevel separada.
    """

    def __init__(self, parent: tk.Tk):
        self.parent = parent
        logger.info("Dashboard iniciado.")

    def show(
        self,
        article  : dict,
        quality  : dict,
        relevance: dict,
        ai       : dict
    ):
        """Abre a janela de dashboard com os gráficos do artigo atual."""
        if not MATPLOTLIB_OK:
            tk.messagebox.showerror(
                "Holmes — Dashboard",
                "matplotlib não está instalado.\n"
                "Corre: pip install matplotlib"
            )
            return

        win = tk.Toplevel(self.parent)
        win.title(f"🔍 Holmes Dashboard — {article['title']}")
        win.geometry("900x600")
        win.configure(bg="#1e1e2e")
        win.grab_set()  # Modal

        # ── Título ─────────────────────────────────────────────────────
        tk.Label(
            win,
            text=f"📊 Dashboard — {article['title']}",
            font=("Helvetica", 14, "bold"),
            bg="#1e1e2e", fg="#cdd6f4"
        ).pack(pady=(15, 5))

        tk.Label(
            win,
            text=article['url'],
            font=("Helvetica", 8),
            bg="#1e1e2e", fg="#6c7086"
        ).pack()

        # ── Canvas matplotlib ──────────────────────────────────────────
        fig = self._build_figure(quality, relevance, ai)
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

        # ── Toolbar de navegação matplotlib ──────────────────────────────────
        toolbar_frame = tk.Frame(win, bg="#1e1e2e")
        toolbar_frame.pack(fill=tk.X, padx=15)
        toolbar = NavigationToolbar2Tk(canvas, toolbar_frame)
        toolbar.config(background="#1e1e2e")
        toolbar.update()

        # ── Botão fechar ───────────────────────────────────────────────
        tk.Button(
            win,
            text="Fechar",
            command=win.destroy,
            bg="#313244", fg="#cdd6f4",
            font=("Helvetica", 10),
            relief=tk.FLAT, padx=20, pady=5,
            cursor="hand2"
        ).pack(pady=(0, 15))

    # ------------------------------------------------------------------ #
    #  Construção da figura matplotlib                                     #
    # ------------------------------------------------------------------ #

    def _build_figure(self, quality, relevance, ai):
        """
        Cria uma figura com 3 subplots:
          1. Gauge de qualidade
          2. Breakdown de qualidade (barras)
          3. Gauge de score IA + métricas
        """
        DARK_BG   = '#1e1e2e'
        PANEL_BG  = '#181825'
        TEXT_CLR  = '#cdd6f4'
        MUTED_CLR = '#6c7086'

        fig, axes = plt.subplots(1, 3, figsize=(13, 4.5))
        fig.patch.set_facecolor(DARK_BG)

        for ax in axes:
            ax.set_facecolor(PANEL_BG)
            ax.tick_params(colors=TEXT_CLR)
            for spine in ax.spines.values():
                spine.set_edgecolor(MUTED_CLR)

        # ── Subplot 1: Qualidade — gauge semicircular ──────────────────
        self._draw_gauge(
            ax       = axes[0],
            value    = quality['total'],
            max_val  = 100,
            title    = 'Qualidade',
            label    = quality['label'],
            colors   = ['#f38ba8', '#fab387', '#f9e2af', '#a6e3a1'],
            thresholds = [20, 40, 60, 80],
            text_clr = TEXT_CLR,
            bg       = PANEL_BG
        )

        # ── Subplot 2: Breakdown de qualidade — barras horizontais ─────
        self._draw_breakdown(
            ax       = axes[1],
            quality  = quality,
            relevance= relevance,
            text_clr = TEXT_CLR,
            muted    = MUTED_CLR
        )

        # ── Subplot 3: Score IA — gauge + métricas ────────────────────
        ai_score = ai.get('ai_score', 0)
        ai_label = ai.get('label', 'N/A')

        self._draw_gauge(
            ax         = axes[2],
            value      = ai_score,
            max_val    = 1.0,
            title      = 'Score de IA',
            label      = ai_label,
            colors     = ['#a6e3a1', '#f9e2af', '#f38ba8'],
            thresholds = [0.35, 0.60, 1.0],
            text_clr   = TEXT_CLR,
            bg         = PANEL_BG,
            fmt        = '.3f'
        )

        plt.tight_layout(pad=2.0)
        return fig

    def _draw_gauge(
        self, ax, value, max_val, title,
        label, colors, thresholds,
        text_clr, bg, fmt='d'
    ):
        """Desenha um gauge semicircular (donut chart metade)."""
        ax.set_aspect('equal')
        ax.set_title(title, color=text_clr, fontsize=11, pad=10)

        # Arcos de fundo (escala)
        total_angle = 180
        prev        = 0

        for i, thresh in enumerate(thresholds):
            angle = (thresh / max_val) * total_angle

            wedge = mpatches.Wedge(
                center=(0, 0),
                r=1.0,
                theta1=180 - angle,
                theta2=180 - prev,
                width=0.35,
                facecolor=colors[i % len(colors)],
                alpha=0.3,
                edgecolor='none'
            )
            ax.add_patch(wedge)
            prev = angle

        # Arco do valor atual
        val_angle = (min(value, max_val) / max_val) * total_angle
        color     = self._value_color(value, max_val, thresholds, colors)

        wedge_val = mpatches.Wedge(
            center=(0, 0),
            r=1.0,
            theta1=180 - val_angle,
            theta2=180,
            width=0.35,
            facecolor=color,
            alpha=0.9,
            edgecolor='none'
        )
        ax.add_patch(wedge_val)

        # Texto central
        display = f"{value:{fmt}}" if value >= 0 else "N/A"
        ax.text(0, -0.1, display, ha='center', va='center',
                fontsize=18, fontweight='bold', color=text_clr)
        # Texto secundário: peso percentual do score
        if value >= 0:
            pct_text = f"{value}%" if fmt == 'd' else f"{value * 100:.1f}%"
            ax.text(0, -0.28, pct_text, ha='center', va='center',
                    fontsize=8, color='#6c7086')
        ax.text(0, -0.43, label.replace('✅','').replace('⚠️','').replace('🤖','').strip(),
                ha='center', va='center', fontsize=7, color=text_clr, wrap=True)

        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-0.6, 1.2)
        ax.axis('off')

    def _draw_breakdown(self, ax, quality, relevance, text_clr, muted):
        """Barras horizontais com o breakdown de qualidade e relevância."""
        ax.set_title('Breakdown de Scores', color=text_clr, fontsize=11, pad=10)

        labels = [
            'Dimensão',
            'Secções',
            'Referências',
            'Sem Flags',
            'Relevância'
        ]
        q  = quality['breakdown']
        rel_score = relevance['score'] if relevance['score'] >= 0 else 0

        values  = [
            q['length'],
            q['sections'],
            q['references'],
            q['flags'],
            rel_score * 25   # normalizar para 0-25
        ]
        max_vals = [25, 25, 25, 25, 25]
        bar_colors = [
            '#89b4fa',
            '#89dceb',
            '#a6e3a1',
            '#cba6f7',
            '#fab387'
        ]

        y_pos = range(len(labels))
        value_bars = []
        for i, (val, max_v, clr) in enumerate(zip(values, max_vals, bar_colors)):
            # Barra de fundo
            ax.barh(i, max_v, color='#313244', height=0.5)
            # Barra de valor
            bar = ax.barh(i, val, color=clr, height=0.5, alpha=0.9)
            value_bars.append(bar)
            # Label de valor
            ax.text(
                max_v + 0.5, i,
                f"{val:.1f}" if isinstance(val, float) else str(val),
                va='center', color=text_clr, fontsize=9
            )

        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(labels, color=text_clr, fontsize=9)
        ax.set_xlim(0, 30)
        ax.set_xlabel('Pontuação', color=muted, fontsize=8)
        ax.tick_params(axis='x', colors=muted)
        ax.set_facecolor('#181825')

        # Tooltips interativos com mplcursors
        if MPLCURSORS_OK:
            patch_info = {}
            for idx, container in enumerate(value_bars):
                for patch in container.patches:
                    patch_info[id(patch)] = (labels[idx], values[idx], max_vals[idx])

            cursor = mplcursors.cursor(value_bars, hover=True)

            @cursor.connect("add")
            def on_add(sel):
                info = patch_info.get(id(sel.artist))
                if info:
                    lbl, val, max_v = info
                    val_str = f"{val:.1f}" if isinstance(val, float) else str(val)
                    sel.annotation.set_text(f"{lbl}: {val_str}/{max_v} pts")
                else:
                    sel.annotation.set_text("")
                sel.annotation.get_bbox_patch().set(
                    facecolor='#313244', edgecolor='#89b4fa', alpha=0.9
                )
                sel.annotation.set_color('#cdd6f4')

    def _value_color(self, value, max_val, thresholds, colors):
        """Devolve a cor correspondente ao valor atual."""
        ratio = value / max_val if max_val > 0 else 0
        for i, thresh in enumerate(thresholds):
            if value <= thresh:
                return colors[i % len(colors)]
        return colors[-1]