
import sqlite3
from datetime import datetime
from pathlib import Path


class Memory:

    def __init__(self):

        # Caminho da base de dados
        project_dir = Path(__file__).resolve().parent.parent
        data_dir = project_dir / "data"

        data_dir.mkdir(exist_ok=True)

        self.database_path = data_dir / "neura_memory.db"

        self.connection = sqlite3.connect(self.database_path)

        self.create_tables()

    def create_tables(self):

        cursor = self.connection.cursor()

        # Memórias permanentes
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Histórico de conversas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                neura_response TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Correções e aprendizagem
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original TEXT NOT NULL,
                correction TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        self.connection.commit()

    def save_memory(self, category, content):

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO memories (category, content, created_at)
            VALUES (?, ?, ?)
        """, (
            category,
            content,
            datetime.now().isoformat()
        ))

        self.connection.commit()

        return cursor.lastrowid

    def get_memories(self):

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, category, content
            FROM memories
            ORDER BY id DESC
        """)

        return cursor.fetchall()

    def save_interaction(self, user_message, neura_response):

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO interactions
            (user_message, neura_response, created_at)
            VALUES (?, ?, ?)
        """, (
            user_message,
            neura_response,
            datetime.now().isoformat()
        ))

        self.connection.commit()

    def close(self):
        self.connection.close()
