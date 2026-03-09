"""Modelo de dados para a entidade Vaga."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Vaga:
    """Representa uma vaga de emprego."""

    id: Optional[int]
    titulo: str
    empresa: str
    localizacao: Optional[str]
    link: str
    descricao: Optional[str]
    plataforma: str  # 'LinkedIn' | 'Gupy'
    status: str  # 'pendente' | 'aplicado' | 'ignorado'
    data_criacao: Optional[datetime]

    @classmethod
    def from_row(cls, row: tuple) -> "Vaga":
        """Cria uma Vaga a partir de uma tupla retornada pelo cursor."""
        return cls(
            id=row[0],
            titulo=row[1],
            empresa=row[2],
            localizacao=row[3],
            link=row[4],
            descricao=row[5],
            plataforma=row[6],
            status=row[7],
            data_criacao=row[8],
        )
