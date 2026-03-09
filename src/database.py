import os

from mysql.connector import Error, pooling
from dotenv import load_dotenv


load_dotenv()


class Database:
    """Gerencia conexoes MySQL usando pool e variaveis de ambiente."""

    def __init__(self) -> None:
        self.config = {
            "host": os.getenv("DB_HOST", "localhost"),
            "user": os.getenv("DB_USER", "root"),
            "password": os.getenv("DB_PASSWORD", ""),
            "database": os.getenv("DB_NAME", ""),
            "port": int(os.getenv("DB_PORT", "3306")),
        }
        self._pool = None

    def connect(self) -> None:
        """Inicializa o pool de conexoes."""
        if self._pool is not None:
            return

        try:
            self._pool = pooling.MySQLConnectionPool(
                pool_name="vagas_pool",
                pool_size=5,
                **self.config,
            )
            print("Conexao com MySQL inicializada com sucesso.")
        except Error as exc:
            raise ConnectionError(f"Falha ao conectar ao MySQL: {exc}") from exc

    def get_connection(self):
        """Retorna uma conexao do pool."""
        if self._pool is None:
            self.connect()
        return self._pool.get_connection()

    def test_connection(self) -> bool:
        """Testa a conexao com o banco."""
        connection = None
        try:
            connection = self.get_connection()
            return connection.is_connected()
        except Error:
            return False
        finally:
            if connection and connection.is_connected():
                connection.close()


if __name__ == "__main__":
    db = Database()
    if db.test_connection():
        print("Conexao validada com sucesso.")
    else:
        print("Nao foi possivel validar a conexao.")
