
import sqlite3
from datetime import datetime
from pathlib import Path


class Learning:

    def __init__(self):
        project_dir = Path(__file__).resolve().parent.parent
        database_path = project_dir / "data" / "neura_memory.db"

        self.connection = sqlite3.connect(database_path)

    def save_correction(self, original, correction):
        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO corrections (
                original,
                correction,
                created_at
            )
            VALUES (?, ?, ?)
        """, (
            original,
            correction,
            datetime.now().isoformat()
        ))

        self.connection.commit()

        print("Correção guardada com sucesso!")

    def get_corrections(self):
        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, original, correction
            FROM corrections
            ORDER BY id DESC
        """)

        return cursor.fetchall()

    def close(self):
        self.connection.close()
