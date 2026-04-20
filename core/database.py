import os
import sqlite3
from datetime import datetime

from utils.logger import get_logger
from utils.paths import DB_PATH

logger = get_logger('database')


class Database:
    """
    Gere o histórico de pesquisas em SQLite.
    v0.2.0 — adiciona score e label de deteção de IA.
    """

    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self._init_db()
        logger.info(f"Database iniciada: {DB_PATH}")

    def _init_db(self):
        with self._connect() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS searches (
                    id                INTEGER PRIMARY KEY AUTOINCREMENT,
                    query             TEXT    NOT NULL,
                    title             TEXT,
                    url               TEXT,
                    theme             TEXT,
                    subtheme          TEXT,
                    quality_score     INTEGER,
                    quality_label     TEXT,
                    relevance_score   REAL,
                    relevance_label   TEXT,
                    ai_score          REAL,
                    ai_label          TEXT,
                    char_count        INTEGER,
                    searched_at       TEXT    NOT NULL
                )
            ''')
            # Migração suave — adiciona colunas IA se não existirem
            # (para bases de dados criadas nas fases anteriores)
            try:
                conn.execute('ALTER TABLE searches ADD COLUMN ai_score REAL')
                conn.execute('ALTER TABLE searches ADD COLUMN ai_label TEXT')
                logger.info("Migração DB: colunas ai_score e ai_label adicionadas.")
            except Exception:
                pass  # Colunas já existem
        logger.info("Tabela 'searches' verificada/criada.")

    def save_search(
        self,
        query    : str,
        article  : dict,
        quality  : dict,
        relevance: dict,
        ai       : dict  = None,
        theme    : str   = None,
        subtheme : str   = None
    ):
        ai_score = ai.get('ai_score') if ai else None
        ai_label = ai.get('label')    if ai else None

        with self._connect() as conn:
            conn.execute('''
                INSERT INTO searches (
                    query, title, url, theme, subtheme,
                    quality_score, quality_label,
                    relevance_score, relevance_label,
                    ai_score, ai_label,
                    char_count, searched_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                query,
                article.get('title'),
                article.get('url'),
                theme,
                subtheme,
                quality.get('total'),
                quality.get('label'),
                relevance.get('score'),
                relevance.get('label'),
                ai_score,
                ai_label,
                article.get('length'),
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ))
        logger.info(f"Pesquisa guardada: '{article.get('title')}'")

    def get_history(self, limit: int = 50) -> list:
        with self._connect() as conn:
            cursor = conn.execute('''
                SELECT id, query, title, theme, subtheme,
                       quality_score, quality_label,
                       relevance_label,
                       ai_score, ai_label,
                       searched_at
                FROM searches
                ORDER BY searched_at DESC
                LIMIT ?
            ''', (limit,))
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def clear_history(self):
        with self._connect() as conn:
            conn.execute('DELETE FROM searches')
        logger.info("Histórico apagado.")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(DB_PATH)