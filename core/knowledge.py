
import sqlite3
from pathlib import Path


class Knowledge:

    def __init__(self):
        project_dir = Path(__file__).resolve().parent.parent
        data_dir = project_dir / "data"
        data_dir.mkdir(exist_ok=True)

        self.database_path = data_dir / "neura_memory.db"
        self.connection = sqlite3.connect(self.database_path)

        self.create_table()

    def create_table(self):
        cursor = self.connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                keywords TEXT NOT NULL
            )
        """)

        self.connection.commit()

    def save_knowledge(self, question, answer, keywords):
        keywords = sorted(set(keywords))
        keywords_text = ",".join(keywords)

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id FROM knowledge
            WHERE keywords = ?
        """, (keywords_text,))

        existing = cursor.fetchone()

        if existing:
            cursor.execute("""
                UPDATE knowledge
                SET question = ?, answer = ?
                WHERE id = ?
            """, (question, answer, existing[0]))
        else:
            cursor.execute("""
                INSERT INTO knowledge (question, answer, keywords)
                VALUES (?, ?, ?)
            """, (question, answer, keywords_text))

        self.connection.commit()

    def search(self, words):
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, question, answer, keywords
            FROM knowledge
        """)

        results = cursor.fetchall()

        input_words = set(words)

        for item in results:
            knowledge_id, question, answer, keywords = item

            stored_words = set(keywords.split(","))

            if stored_words and stored_words.issubset(input_words):
                return knowledge_id, question, answer

        return None

    def close(self):
        self.connection.close()
