
import sqlite3
from datetime import datetime
from pathlib import Path


class Learning:

    def __init__(self, database_path=None):

        project_dir = Path(__file__).resolve().parent.parent

        if database_path is None:
            data_dir = project_dir / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            database_path = data_dir / "neura_memory.db"

        self.database_path = Path(database_path)

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(
            self.database_path,
            timeout=10
        )

        self.create_tables()

    def create_tables(self):

        cursor = self.connection.cursor()

        # Correções já utilizadas pelo Brain.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original TEXT NOT NULL,
                correction TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # Exemplos que podem ser reutilizados pela aprendizagem.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_examples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                source TEXT NOT NULL DEFAULT 'manual',
                created_at TEXT NOT NULL
            )
        """)

        # Registo de erros identificados.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_message TEXT NOT NULL,
                neura_response TEXT NOT NULL,
                error_type TEXT NOT NULL,
                corrected_response TEXT,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                resolved_at TEXT
            )
        """)

        # Histórico das avaliações automáticas.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                evaluation_name TEXT NOT NULL,
                score REAL NOT NULL,
                details TEXT,
                created_at TEXT NOT NULL
            )
        """)

        self.connection.commit()

    def save_correction(self, original, correction):

        original = str(original).strip()
        correction = str(correction).strip()

        if not original or not correction:
            raise ValueError(
                "A pergunta e a correção não podem estar vazias."
            )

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

        return cursor.lastrowid

    def get_corrections(self):

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT id, original, correction
            FROM corrections
            ORDER BY id DESC
        """)

        return cursor.fetchall()

    def save_example(
        self,
        question,
        answer,
        category="general",
        source="manual"
    ):

        question = str(question).strip()
        answer = str(answer).strip()

        if not question or not answer:
            raise ValueError(
                "A pergunta e a resposta não podem estar vazias."
            )

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO learning_examples (
                question,
                answer,
                category,
                source,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            question,
            answer,
            str(category).strip(),
            str(source).strip(),
            datetime.now().isoformat()
        ))

        self.connection.commit()

        return cursor.lastrowid

    def get_examples(self, category=None, limit=100):

        limit = max(1, min(int(limit), 1000))

        cursor = self.connection.cursor()

        if category:
            cursor.execute("""
                SELECT id, question, answer, category, source
                FROM learning_examples
                WHERE category = ?
                ORDER BY id DESC
                LIMIT ?
            """, (
                category,
                limit
            ))
        else:
            cursor.execute("""
                SELECT id, question, answer, category, source
                FROM learning_examples
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

        return cursor.fetchall()

    def save_error(
        self,
        user_message,
        neura_response,
        error_type="other"
    ):

        user_message = str(user_message).strip()
        neura_response = str(neura_response).strip()

        if not user_message or not neura_response:
            raise ValueError(
                "A mensagem e a resposta não podem estar vazias."
            )

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO learning_errors (
                user_message,
                neura_response,
                error_type,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_message,
            neura_response,
            str(error_type).strip(),
            datetime.now().isoformat()
        ))

        self.connection.commit()

        return cursor.lastrowid

    def get_errors(self, unresolved_only=False, limit=100):

        limit = max(1, min(int(limit), 1000))

        cursor = self.connection.cursor()

        if unresolved_only:
            cursor.execute("""
                SELECT
                    id,
                    user_message,
                    neura_response,
                    error_type,
                    corrected_response,
                    resolved,
                    created_at
                FROM learning_errors
                WHERE resolved = 0
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))
        else:
            cursor.execute("""
                SELECT
                    id,
                    user_message,
                    neura_response,
                    error_type,
                    corrected_response,
                    resolved,
                    created_at
                FROM learning_errors
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

        return cursor.fetchall()

    def resolve_error(self, error_id, corrected_response):

        corrected_response = str(
            corrected_response
        ).strip()

        if not corrected_response:
            raise ValueError(
                "A resposta corrigida não pode estar vazia."
            )

        cursor = self.connection.cursor()

        cursor.execute("""
            SELECT user_message
            FROM learning_errors
            WHERE id = ?
        """, (error_id,))

        result = cursor.fetchone()

        if result is None:
            return False

        user_message = result[0]

        cursor.execute("""
            UPDATE learning_errors
            SET corrected_response = ?,
                resolved = 1,
                resolved_at = ?
            WHERE id = ?
        """, (
            corrected_response,
            datetime.now().isoformat(),
            error_id
        ))

        cursor.execute("""
            INSERT INTO corrections (
                original,
                correction,
                created_at
            )
            VALUES (?, ?, ?)
        """, (
            user_message,
            corrected_response,
            datetime.now().isoformat()
        ))

        cursor.execute("""
            INSERT INTO learning_examples (
                question,
                answer,
                category,
                source,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            user_message,
            corrected_response,
            "correction",
            "resolved_error",
            datetime.now().isoformat()
        ))

        self.connection.commit()

        return True

    def record_evaluation(
        self,
        evaluation_name,
        score,
        details=""
    ):

        score = float(score)

        if not 0 <= score <= 100:
            raise ValueError(
                "A avaliação deve estar entre 0 e 100."
            )

        cursor = self.connection.cursor()

        cursor.execute("""
            INSERT INTO learning_evaluations (
                evaluation_name,
                score,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            str(evaluation_name).strip(),
            score,
            str(details),
            datetime.now().isoformat()
        ))

        self.connection.commit()

        return cursor.lastrowid

    def get_evaluation_history(
        self,
        evaluation_name=None,
        limit=100
    ):

        limit = max(1, min(int(limit), 1000))

        cursor = self.connection.cursor()

        if evaluation_name:
            cursor.execute("""
                SELECT
                    id,
                    evaluation_name,
                    score,
                    details,
                    created_at
                FROM learning_evaluations
                WHERE evaluation_name = ?
                ORDER BY id DESC
                LIMIT ?
            """, (
                evaluation_name,
                limit
            ))
        else:
            cursor.execute("""
                SELECT
                    id,
                    evaluation_name,
                    score,
                    details,
                    created_at
                FROM learning_evaluations
                ORDER BY id DESC
                LIMIT ?
            """, (limit,))

        return cursor.fetchall()

    def get_statistics(self):

        cursor = self.connection.cursor()

        tables = {
            "corrections": "corrections",
            "examples": "learning_examples",
            "errors": "learning_errors",
            "evaluations": "learning_evaluations"
        }

        statistics = {}

        for name, table in tables.items():

            cursor.execute(
                f"SELECT COUNT(*) FROM {table}"
            )

            statistics[name] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM learning_errors
            WHERE resolved = 0
        """)

        statistics["unresolved_errors"] = (
            cursor.fetchone()[0]
        )

        cursor.execute("""
            SELECT AVG(score)
            FROM learning_evaluations
        """)

        statistics["average_score"] = (
            cursor.fetchone()[0]
        )

        return statistics

    def close(self):

        if self.connection:
            self.connection.close()
            self.connection = None
