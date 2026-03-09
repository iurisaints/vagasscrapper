#!/usr/bin/env python3
"""
Script de inicialização: verifica .env, cria a tabela vagas se necessário e inicia o Streamlit.
Execute: python run.py
"""

import os
import sys

# Garante que a raiz do projeto está no path
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.chdir(ROOT)

# Carrega .env se existir (antes de importar database)
from pathlib import Path

env_path = Path(ROOT) / ".env"
if not env_path.exists():
    print("Erro: arquivo .env não encontrado na raiz do projeto.")
    print("Copie .env.example para .env e configure DB_HOST, DB_USER, DB_PASSWORD, DB_NAME.")
    sys.exit(1)

from dotenv import load_dotenv

load_dotenv(env_path)


def tabela_vagas_existe():
    """Verifica se a tabela 'vagas' existe no banco."""
    from src.database import Database
    from mysql.connector import Error

    db = Database()
    conn = None
    cursor = None
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SHOW TABLES LIKE 'vagas'")
        return cursor.fetchone() is not None
    except Error:
        return False
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def criar_tabela_vagas():
    """Executa o script SQL que cria a tabela vagas."""
    from src.database import Database
    from mysql.connector import Error

    sql_path = Path(ROOT) / "sql" / "create_vagas_table.sql"
    if not sql_path.exists():
        print(f"Erro: arquivo não encontrado: {sql_path}")
        return False

    sql = sql_path.read_text(encoding="utf-8").strip()
    db = Database()
    conn = None
    cursor = None
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        for statement in sql.split(";"):
            statement = statement.strip()
            if statement:
                cursor.execute(statement)
        conn.commit()
        print("Tabela 'vagas' criada ou já existente.")
        return True
    except Error as e:
        if conn:
            conn.rollback()
        print(f"Erro ao criar tabela: {e}")
        return False
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def main():
    # 1. .env já verificado no início

    # 2. Verifica/cria tabela no MySQL
    try:
        if not tabela_vagas_existe():
            print("Tabela 'vagas' não encontrada. Executando sql/create_vagas_table.sql ...")
            if not criar_tabela_vagas():
                sys.exit(1)
        else:
            print("Banco de dados OK (tabela 'vagas' existe).")
    except Exception as e:
        print(f"Erro ao verificar/criar banco: {e}")
        print("Confira .env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME) e se o MySQL está rodando.")
        sys.exit(1)

    # 3. Inicia o Streamlit (usa o mesmo Python do venv: python -m streamlit)
    app_path = str(Path(ROOT) / "src" / "app.py")
    os.system(f'"{sys.executable}" -m streamlit run "{app_path}"')


if __name__ == "__main__":
    main()
