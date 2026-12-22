import os
import re
from functools import wraps
from datetime import date, datetime
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
)
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from database import get_connection

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-in-production")


@app.template_filter("only_digits")
def only_digits_filter(value):
    return re.sub(r"\D", "", str(value or ""))


@app.template_filter("brl")
def brl_filter(value):
    try:
        num = float(value or 0)
        return f"R$ {num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except (TypeError, ValueError):
        return "R$ 0,00"


def bootstrap_admin():
    """Garante que exista uma usuária admin ao subir o servidor."""
    email = os.getenv("ADMIN_EMAIL", "paty@patyshop.com.br").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "DemoPaty@2026")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO usuarios (nome, email, senha_hash, cargo) VALUES (%s, %s, %s, 'admin')",
                    ("Patrícia (Paty Shop)", email, generate_password_hash(password)),
                )
                conn.commit()
    finally:
        conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Faça login para acessar o painel da Paty Shop.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ============================================================================
# HEALTH CHECK (Render / Monitoramento)
# ============================================================================
@app.route("/api/health")
def health_check():
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return jsonify({"status": "ok", "database": "connected", "service": "paty-shop"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500


# ============================================================================
# AUTENTICAÇÃO
# ============================================================================
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")

        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM usuarios WHERE email = %s", (email,))
                user = cur.fetchone()
        finally:
            conn.close()

        if user and check_password_hash(user["senha_hash"], senha):
            session["user_id"] = user["id"]
            session["user_name"] = user["nome"]
            session["user_cargo"] = user["cargo"]
            flash(f"Bem-vinda de volta, {user['nome'].split()[0]}!", "success")
            return redirect(url_for("dashboard"))

        flash("E-mail ou senha inválidos.", "danger")

    return render_template(
        "login.html",
        demo_email=os.getenv("ADMIN_EMAIL", "paty@patyshop.com.br"),
    )


@app.route("/logout")
def logout():
    session.clear()
    flash("Sessão encerrada com segurança.", "info")
    return redirect(url_for("login"))


# ============================================================================
# DASHBOARD OPERACIONAL
# ============================================================================
@app.route("/")
@login_required
def dashboard():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    COUNT(*) AS total_hoje,
                    COALESCE(SUM(CASE WHEN status != 'Cancelado' THEN valor_cobrado ELSE 0 END), 0) AS receita_prevista,
                    COALESCE(SUM(CASE WHEN status = 'Concluido' THEN valor_cobrado ELSE 0 END), 0) AS receita_concluida
                FROM agendamentos
                WHERE DATE(data_hora) = CURDATE()
                """
            )
            kpis_agenda = cur.fetchone()

            cur.execute("SELECT COUNT(*) AS total_clientes FROM clientes")
            total_clientes = cur.fetchone()["total_clientes"]

            cur.execute("SELECT COUNT(*) AS total_pets FROM pets")
            total_pets = cur.fetchone()["total_pets"]

            cur.execute(
                """
                SELECT id, nome, categoria, quantidade, estoque_minimo, preco_venda
                FROM produtos
                WHERE quantidade <= estoque_minimo
                ORDER BY quantidade ASC
                """
            )
            alertas_estoque = cur.fetchall()

            cur.execute(
                """
                SELECT a.id, a.data_hora, a.status, a.valor_cobrado, a.observacoes,
                       p.nome AS pet_nome, p.porte, c.nome AS cliente_nome, c.telefone,
                       s.nome AS servico_nome
                FROM agendamentos a
                JOIN pets p ON p.id = a.pet_id
                JOIN clientes c ON c.id = p.cliente_id
                JOIN servicos s ON s.id = a.servico_id
                WHERE DATE(a.data_hora) >= CURDATE() AND a.status IN ('Agendado', 'Em andamento')
                ORDER BY a.data_hora ASC
                LIMIT 8
                """
            )
            proximos = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "dashboard.html",
        kpis_agenda=kpis_agenda,
        total_clientes=total_clientes,
        total_pets=total_pets,
        alertas_estoque=alertas_estoque,
        proximos=proximos,
        hoje=date.today().strftime("%d/%m/%Y"),
    )


# ============================================================================
# AGENDA DE BANHO & TOSA
# ============================================================================
@app.route("/agenda", methods=["GET", "POST"])
@login_required
def agenda():
    conn = get_connection()
    try:
        if request.method == "POST":
            pet_id = request.form.get("pet_id")
            servico_id = request.form.get("servico_id")
            data_hora_raw = request.form.get("data_hora", "").strip()
            observacoes = request.form.get("observacoes", "").strip()

            try:
                data_hora_dt = datetime.strptime(data_hora_raw, "%Y-%m-%dT%H:%M")
                data_hora_sql = data_hora_dt.strftime("%Y-%m-%d %H:%M:%S")
            except ValueError:
                flash("Informe uma data e horário válidos.", "danger")
                return redirect(url_for("agenda"))

            with conn.cursor() as cur:
                # Valida conflito de horário (evita double-booking)
                cur.execute(
                    """
                    SELECT id FROM agendamentos
                    WHERE data_hora = %s AND status IN ('Agendado', 'Em andamento')
                    """,
                    (data_hora_sql,),
                )
                if cur.fetchone():
                    flash("Já existe um atendimento ativo exatamente nesse horário.", "danger")
                    return redirect(url_for("agenda"))

                cur.execute("SELECT preco FROM servicos WHERE id = %s", (servico_id,))
                servico = cur.fetchone()
                if not servico:
                    flash("Serviço selecionado não encontrado.", "danger")
                    return redirect(url_for("agenda"))

                cur.execute(
                    """
                    INSERT INTO agendamentos (pet_id, servico_id, usuario_id, data_hora, valor_cobrado, observacoes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (pet_id, servico_id, session["user_id"], data_hora_sql, servico["preco"], observacoes),
                )
                conn.commit()
                flash("Agendamento confirmado com sucesso!", "success")
                return redirect(url_for("agenda"))

        filtro_status = request.args.get("status", "").strip()
        filtro_data = request.args.get("data", "").strip()

        query = """
            SELECT a.*, p.nome AS pet_nome, p.porte, p.especie,
                   c.nome AS cliente_nome, c.telefone, s.nome AS servico_nome
            FROM agendamentos a
            JOIN pets p ON p.id = a.pet_id
            JOIN clientes c ON c.id = p.cliente_id
            JOIN servicos s ON s.id = a.servico_id
            WHERE 1=1
        """
        params = []
        if filtro_status:
            query += " AND a.status = %s"
            params.append(filtro_status)
        if filtro_data:
            query += " AND DATE(a.data_hora) = %s"
            params.append(filtro_data)
        query += " ORDER BY a.data_hora DESC"

        with conn.cursor() as cur:
            cur.execute(query, params)
            agendamentos = cur.fetchall()

            cur.execute(
                """
                SELECT p.id, CONCAT(p.nome, ' (', p.especie, ' • ', c.nome, ')') AS label
                FROM pets p
                JOIN clientes c ON c.id = p.cliente_id
                ORDER BY p.nome ASC
                """
            )
            pets = cur.fetchall()

            cur.execute("SELECT * FROM servicos ORDER BY nome ASC")
            servicos = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "agenda.html",
        agendamentos=agendamentos,
        pets=pets,
        servicos=servicos,
        filtro_status=filtro_status,
        filtro_data=filtro_data,
    )


@app.route("/agenda/<int:agendamento_id>/status", methods=["POST"])
@login_required
def atualizar_status_agenda(agendamento_id):
    novo_status = request.form.get("status")
    if novo_status not in ("Agendado", "Em andamento", "Concluido", "Cancelado"):
        flash("Status inválido.", "danger")
        return redirect(url_for("agenda"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE agendamentos SET status = %s WHERE id = %s",
                (novo_status, agendamento_id),
            )
            conn.commit()
            flash(f"Status atualizado para '{novo_status}'.", "success")
    finally:
        conn.close()
    return redirect(url_for("agenda"))


# ============================================================================
# CONTROLE DE ESTOQUE (TRANSAÇÃO SQL + AUDITORIA)
# ============================================================================
@app.route("/estoque", methods=["GET", "POST"])
@login_required
def estoque():
    conn = get_connection()
    try:
        if request.method == "POST":
            nome = request.form.get("nome", "").strip()
            categoria = request.form.get("categoria", "Racao")
            preco_custo = float(request.form.get("preco_custo", 0))
            preco_venda = float(request.form.get("preco_venda", 0))
            quantidade = int(request.form.get("quantidade", 0))
            estoque_minimo = int(request.form.get("estoque_minimo", 5))

            if not nome or preco_venda < 0 or quantidade < 0:
                flash("Verifique os dados do produto antes de salvar.", "danger")
                return redirect(url_for("estoque"))

            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO produtos (nome, categoria, preco_custo, preco_venda, quantidade, estoque_minimo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (nome, categoria, preco_custo, preco_venda, quantidade, estoque_minimo),
                )
                produto_id = cur.lastrowid
                if quantidade > 0:
                    cur.execute(
                        """
                        INSERT INTO movimentacoes_estoque (produto_id, usuario_id, tipo, quantidade, motivo)
                        VALUES (%s, %s, 'ENTRADA', %s, 'Estoque inicial no cadastro')
                        """,
                        (produto_id, session["user_id"], quantidade),
                    )
                conn.commit()
            flash(f"Produto '{nome}' cadastrado no estoque!", "success")
            return redirect(url_for("estoque"))

        filtro_categoria = request.args.get("categoria", "").strip()
        query = "SELECT * FROM produtos WHERE 1=1"
        params = []
        if filtro_categoria:
            query += " AND categoria = %s"
            params.append(filtro_categoria)
        query += " ORDER BY (quantidade <= estoque_minimo) DESC, nome ASC"

        with conn.cursor() as cur:
            cur.execute(query, params)
            produtos = cur.fetchall()

            cur.execute(
                """
                SELECT m.id, m.tipo, m.quantidade, m.motivo, m.criado_em,
                       p.nome AS produto_nome, u.nome AS usuario_nome
                FROM movimentacoes_estoque m
                JOIN produtos p ON p.id = m.produto_id
                JOIN usuarios u ON u.id = m.usuario_id
                ORDER BY m.criado_em DESC
                LIMIT 10
                """
            )
            movimentacoes = cur.fetchall()
    finally:
        conn.close()

    return render_template(
        "estoque.html",
        produtos=produtos,
        movimentacoes=movimentacoes,
        filtro_categoria=filtro_categoria,
    )


@app.route("/estoque/<int:produto_id>/movimentar", methods=["POST"])
@login_required
def movimentar_estoque(produto_id):
    tipo = request.form.get("tipo")
    try:
        qtd = int(request.form.get("quantidade", 0))
    except ValueError:
        qtd = 0
    motivo = request.form.get("motivo", "").strip()

    if qtd <= 0 or tipo not in ("ENTRADA", "SAIDA"):
        flash("Informe uma quantidade positiva e um tipo válido.", "danger")
        return redirect(url_for("estoque"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Lock de linha dentro da transação (evita condição de corrida)
            cur.execute(
                "SELECT quantidade, nome FROM produtos WHERE id = %s FOR UPDATE",
                (produto_id,),
            )
            produto = cur.fetchone()
            if not produto:
                conn.rollback()
                flash("Produto não encontrado.", "danger")
                return redirect(url_for("estoque"))

            nova_qtd = produto["quantidade"] + qtd if tipo == "ENTRADA" else produto["quantidade"] - qtd
            if nova_qtd < 0:
                conn.rollback()
                flash(
                    f"Estoque insuficiente para {produto['nome']} (saldo atual: {produto['quantidade']} un.).",
                    "danger",
                )
                return redirect(url_for("estoque"))

            cur.execute(
                "UPDATE produtos SET quantidade = %s WHERE id = %s",
                (nova_qtd, produto_id),
            )
            cur.execute(
                """
                INSERT INTO movimentacoes_estoque (produto_id, usuario_id, tipo, quantidade, motivo)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    produto_id,
                    session["user_id"],
                    tipo,
                    qtd,
                    motivo or ("Venda no balcão" if tipo == "SAIDA" else "Reposição de fornecedor"),
                ),
            )
            conn.commit()
            flash(
                f"{tipo.title()} de {qtd} un. registrada! Novo saldo de {produto['nome']}: {nova_qtd} un.",
                "success",
            )
    except Exception:
        conn.rollback()
        flash("Erro ao movimentar estoque. A operação foi revertida.", "danger")
    finally:
        conn.close()

    return redirect(url_for("estoque"))


# ============================================================================
# CLIENTES & PETS
# ============================================================================
@app.route("/clientes", methods=["GET", "POST"])
@login_required
def clientes():
    conn = get_connection()
    try:
        if request.method == "POST":
            cliente_nome = request.form.get("cliente_nome", "").strip()
            telefone = request.form.get("telefone", "").strip()
            endereco = request.form.get("endereco", "").strip()
            pet_nome = request.form.get("pet_nome", "").strip()
            especie = request.form.get("especie", "Cachorro")
            raca = request.form.get("raca", "").strip()
            porte = request.form.get("porte", "M")
            observacoes = request.form.get("observacoes", "").strip()

            if not cliente_nome or not telefone or not pet_nome:
                flash("Nome do tutor, telefone e nome do pet são obrigatórios.", "danger")
                return redirect(url_for("clientes"))

            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO clientes (nome, telefone, endereco) VALUES (%s, %s, %s)",
                    (cliente_nome, telefone, endereco),
                )
                cliente_id = cur.lastrowid
                cur.execute(
                    """
                    INSERT INTO pets (cliente_id, nome, especie, raca, porte, observacoes)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (cliente_id, pet_nome, especie, raca, porte, observacoes),
                )
                conn.commit()
            flash(f"Tutor '{cliente_nome}' e pet '{pet_nome}' cadastrados!", "success")
            return redirect(url_for("clientes"))

        busca = request.args.get("q", "").strip()
        with conn.cursor() as cur:
            if busca:
                like = f"%{busca}%"
                cur.execute(
                    """
                    SELECT c.id AS cliente_id, c.nome AS cliente_nome, c.telefone, c.endereco,
                           p.id AS pet_id, p.nome AS pet_nome, p.especie, p.raca, p.porte, p.observacoes
                    FROM clientes c
                    LEFT JOIN pets p ON p.cliente_id = c.id
                    WHERE c.nome LIKE %s OR c.telefone LIKE %s OR p.nome LIKE %s
                    ORDER BY c.criado_em DESC
                    """,
                    (like, like, like),
                )
            else:
                cur.execute(
                    """
                    SELECT c.id AS cliente_id, c.nome AS cliente_nome, c.telefone, c.endereco,
                           p.id AS pet_id, p.nome AS pet_nome, p.especie, p.raca, p.porte, p.observacoes
                    FROM clientes c
                    LEFT JOIN pets p ON p.cliente_id = c.id
                    ORDER BY c.criado_em DESC
                    """
                )
            registros = cur.fetchall()

            cur.execute("SELECT id, nome FROM clientes ORDER BY nome ASC")
            tutores = cur.fetchall()
    finally:
        conn.close()

    return render_template("clientes.html", registros=registros, tutores=tutores, busca=busca)


@app.route("/clientes/pets", methods=["POST"])
@login_required
def adicionar_pet():
    cliente_id = request.form.get("cliente_id")
    pet_nome = request.form.get("pet_nome", "").strip()
    especie = request.form.get("especie", "Cachorro")
    raca = request.form.get("raca", "").strip()
    porte = request.form.get("porte", "M")
    observacoes = request.form.get("observacoes", "").strip()

    if not cliente_id or not pet_nome:
        flash("Selecione o tutor e informe o nome do pet.", "danger")
        return redirect(url_for("clientes"))

    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pets (cliente_id, nome, especie, raca, porte, observacoes)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (cliente_id, pet_nome, especie, raca, porte, observacoes),
            )
            conn.commit()
        flash(f"Pet '{pet_nome}' vinculado ao tutor com sucesso!", "success")
    finally:
        conn.close()
    return redirect(url_for("clientes"))


# ============================================================================
# SERVIÇOS (TABELA DE PREÇOS)
# ============================================================================
@app.route("/servicos", methods=["GET", "POST"])
@login_required
def servicos():
    conn = get_connection()
    try:
        if request.method == "POST":
            nome = request.form.get("nome", "").strip()
            preco = float(request.form.get("preco", 0))
            duracao_min = int(request.form.get("duracao_min", 60))

            if not nome or preco < 0:
                flash("Informe um nome e preço válidos para o serviço.", "danger")
                return redirect(url_for("servicos"))

            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO servicos (nome, preco, duracao_min) VALUES (%s, %s, %s)",
                    (nome, preco, duracao_min),
                )
                conn.commit()
            flash(f"Serviço '{nome}' adicionado ao catálogo!", "success")
            return redirect(url_for("servicos"))

        with conn.cursor() as cur:
            cur.execute("SELECT * FROM servicos ORDER BY preco ASC")
            lista = cur.fetchall()
    finally:
        conn.close()

    return render_template("servicos.html", servicos=lista)


# Bootstrap automático na inicialização
try:
    bootstrap_admin()
except Exception as err:
    print(f"[AVISO] Bootstrap admin adiado (execute 'python init_db.py' se for a primeira vez): {err}")

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
