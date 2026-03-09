"""Repositório para operações de vagas no MySQL."""

from typing import List, Optional

from mysql.connector import Error

from src.database import Database
from src.models.vaga import Vaga


class VagaRepository:
    """Acesso a dados da tabela vagas."""

    def __init__(self, db: Optional[Database] = None) -> None:
        self._db = db or Database()

    def inserir_vaga(self, vaga: Vaga) -> bool:
        """
        Insere uma vaga. Usa INSERT IGNORE para respeitar o link único.
        Retorna True se a linha foi inserida, False se foi ignorada (link duplicado).
        """
        conn = None
        try:
            conn = self._db.get_connection()
            cursor = conn.cursor()
            sql = """
                INSERT IGNORE INTO vagas
                (titulo, empresa, localizacao, link, descricao, plataforma, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    vaga.titulo,
                    vaga.empresa,
                    vaga.localizacao,
                    vaga.link,
                    vaga.descricao,
                    vaga.plataforma,
                    vaga.status or "pendente",
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        except Error as e:
            if conn:
                conn.rollback()
            raise RuntimeError(f"Erro ao inserir vaga: {e}") from e
        finally:
            if conn:
                cursor.close()
                conn.close()

    def listar_pendentes(self) -> List[Vaga]:
        """Retorna todas as vagas com status 'pendente'."""
        conn = None
        try:
            conn = self._db.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, titulo, empresa, localizacao, link, descricao,
                       plataforma, status, data_criacao
                FROM vagas
                WHERE status = 'pendente'
                ORDER BY data_criacao DESC
                """
            )
            rows = cursor.fetchall()
            return [Vaga.from_row(r) for r in rows]
        except Error as e:
            raise RuntimeError(f"Erro ao listar pendentes: {e}") from e
        finally:
            if conn:
                cursor.close()
                conn.close()

    def atualizar_status(self, vaga_id: int, status: str) -> None:
        """Atualiza o status de uma vaga (pendente, aplicado, ignorado)."""
        if status not in ("pendente", "aplicado", "ignorado"):
            raise ValueError("Status deve ser pendente, aplicado ou ignorado")
        conn = None
        try:
            conn = self._db.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE vagas SET status = %s WHERE id = %s",
                (status, vaga_id),
            )
            conn.commit()
        except Error as e:
            if conn:
                conn.rollback()
            raise RuntimeError(f"Erro ao atualizar status: {e}") from e
        finally:
            if conn:
                cursor.close()
                conn.close()
