"""
Script utilitário para criar as tabelas e popular os dados iniciais (seed) do Paty Shop.
Funciona tanto no MySQL local quanto no MySQL em nuvem (ex: Aiven).

Uso:
    python init_db.py
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from database import get_connection
from werkzeug.security import generate_password_hash

load_dotenv()


def init_database():
    db_name = os.getenv("DB_NAME", "paty_shop")
    is_cloud = os.getenv("DB_SSL", "false").lower() == "true"

    # Em ambiente local, garante que o schema/banco exista antes de conectar nele
    if not is_cloud:
        conn_root = get_connection(include_db=False)
        try:
            with conn_root.cursor() as cur:
                cur.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            conn_root.commit()
        finally:
            conn_root.close()

    schema_path = Path(__file__).parent / "schema.sql"
    sql_script = schema_path.read_text(encoding="utf-8")

    # Remove linhas de comentário puro e executa cada instrução SQL
    statements = []
    current = []
    for line in sql_script.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(current))
            current = []

    conn = get_connection(include_db=True)
    try:
        with conn.cursor() as cur:
            for stmt in statements:
                cur.execute(stmt)

            # Garante usuária administradora padrão
            email = os.getenv("ADMIN_EMAIL", "paty@patyshop.com.br")
            password = os.getenv("ADMIN_PASSWORD", "DemoPaty@2026")
            cur.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO usuarios (nome, email, senha_hash, cargo) VALUES (%s, %s, %s, 'admin')",
                    ("Patrícia (Paty Shop)", email, generate_password_hash(password)),
                )

            # Cria agendamentos de demonstração para hoje se a agenda ainda estiver vazia
            cur.execute("SELECT COUNT(*) AS total FROM agendamentos")
            if cur.fetchone()["total"] == 0:
                cur.execute("SELECT id FROM usuarios ORDER BY id ASC LIMIT 1")
                admin_id = cur.fetchone()["id"]
                cur.execute(
                    """
                    INSERT INTO agendamentos (pet_id, servico_id, usuario_id, data_hora, status, valor_cobrado, observacoes)
                    VALUES
                        (1, 3, %s, CONCAT(CURDATE(), ' 10:00:00'), 'Em andamento', 75.00, 'Secador em temperatura morna'),
                        (3, 2, %s, CONCAT(CURDATE(), ' 14:00:00'), 'Agendado', 65.00, 'Tutor busca às 15h30'),
                        (4, 4, %s, CONCAT(CURDATE(), ' 16:00:00'), 'Agendado', 110.00, 'Shampoo hipoalergênico')
                    """,
                    (admin_id, admin_id, admin_id),
                )
        conn.commit()
        print(f"[OK] Banco '{db_name}' inicializado com sucesso!")
        print(f"[INFO] Login admin: {email} / {password}")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
