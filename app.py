"""Gestão de Estoque — Setor de Aprovisionamento (3º CGEO).

Local:  SQLite (estoque.db), sem senha.
Vercel: PostgreSQL (DATABASE_URL) + senha do setor (APP_PASSWORD).
"""
import csv
import hashlib
import hmac
import io
import math
import os
import json
import re
import secrets
import sys
import time
import unicodedata
from datetime import date, datetime, timedelta
from statistics import NormalDist

from flask import (Flask, g, jsonify, make_response, redirect, render_template, request,
                   send_file, session, url_for)

import sso

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "estoque.db")

DATABASE_URL = (
    os.environ.get("DATABASE_URL", "")
    or os.environ.get("POSTGRES_URL", "")
    or os.environ.get("DATABASE_POSTGRES_URL", "")
    or os.environ.get("NEON_URL", "")
).strip()
USE_POSTGRES = DATABASE_URL.startswith("postgres")

APP_PASSWORD = (os.environ.get("APP_PASSWORD") or os.environ.get("SENHA_SETOR") or "").strip()

app = Flask(__name__)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=USE_POSTGRES,  # produção (Vercel) é sempre HTTPS
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)
# A chave da sessão precisa ser a MESMA em todas as instâncias do Vercel.
app.secret_key = (
    os.environ.get("SECRET_KEY")
    or (hashlib.sha256(("estoque|" + APP_PASSWORD + "|" + DATABASE_URL).encode()).hexdigest()
        if APP_PASSWORD else secrets.token_hex(32))
)

EPS = 1e-9
TIPOS = ("ENTRADA", "SAIDA", "AJUSTE")

# ============================================================================
# Banco de dados: SQLite local / PostgreSQL em produção (mesma interface)
# ============================================================================
if USE_POSTGRES:
    import psycopg
    from psycopg.rows import dict_row

    def _pg_connect():
        url = DATABASE_URL
        if "sslmode" not in url:
            url += ("&" if "?" in url else "?") + "sslmode=require"
        if "connect_timeout" not in url:
            url += ("&" if "?" in url else "?") + "connect_timeout=5"
        # Neon grátis "dorme" quando ocioso: tenta de novo para absorver o wake-up.
        for tentativa in range(4):
            try:
                return psycopg.connect(url, row_factory=dict_row)
            except Exception:
                if tentativa == 3:
                    raise
                time.sleep(1 + tentativa)

    class PgCursor:
        def __init__(self, cur, lastrowid=None):
            self._cur, self.lastrowid = cur, lastrowid

        def fetchone(self):
            return self._cur.fetchone()

        def fetchall(self):
            return self._cur.fetchall()

    class PgDb:
        def __init__(self, conn):
            self.conn = conn

        def execute(self, sql, params=()):
            psql = sql.replace("?", "%s")
            cur = self.conn.cursor()
            lastrowid = None
            if psql.lstrip().upper().startswith("INSERT"):
                psql += " RETURNING id"
                cur.execute(psql, tuple(params))
                row = cur.fetchone()
                lastrowid = row["id"] if row else None
            else:
                cur.execute(psql, tuple(params))
            return PgCursor(cur, lastrowid)

        def commit(self):
            self.conn.commit()

        def rollback(self):
            self.conn.rollback()

        def close(self):
            self.conn.close()

    def get_db():
        if "db" not in g:
            g.db = PgDb(_pg_connect())
        return g.db

    def _conexao_init():
        return _pg_connect()

    PK = "SERIAL PRIMARY KEY"
    REAL = "DOUBLE PRECISION"
else:
    import sqlite3

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(DB_PATH)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    def _conexao_init():
        con = sqlite3.connect(DB_PATH)
        con.row_factory = sqlite3.Row
        return con

    PK = "INTEGER PRIMARY KEY AUTOINCREMENT"
    REAL = "REAL"

SCHEMA = [
    f"""CREATE TABLE IF NOT EXISTS itens (
        id {PK},
        codigo TEXT NOT NULL,
        descricao TEXT NOT NULL,
        categoria TEXT,
        unidade TEXT,
        estoque_minimo {REAL} DEFAULT 0,
        estoque_maximo {REAL} DEFAULT 0,
        ativo INTEGER DEFAULT 1,
        observacoes TEXT,
        criado_em TEXT)""",
    "CREATE INDEX IF NOT EXISTS idx_itens_codigo ON itens(codigo)",
    # qtde com sinal: ENTRADA > 0, SAIDA < 0, AJUSTE +/-  (saldo = SUM(qtde))
    f"""CREATE TABLE IF NOT EXISTS movimentos (
        id {PK},
        item_id INTEGER NOT NULL REFERENCES itens(id) ON DELETE CASCADE,
        tipo TEXT NOT NULL,
        qtde {REAL} NOT NULL,
        data TEXT NOT NULL,
        observacoes TEXT,
        usuario TEXT,
        criado_em TEXT)""",
    "CREATE INDEX IF NOT EXISTS idx_mov_item ON movimentos(item_id)",
    "CREATE INDEX IF NOT EXISTS idx_mov_data ON movimentos(data)",
    # Auditoria sem FK de propósito: sobrevive às exclusões
    f"""CREATE TABLE IF NOT EXISTS auditoria (
        id {PK}, quando TEXT, usuario TEXT, acao TEXT, entidade TEXT,
        entidade_id INTEGER, item_id INTEGER, descricao TEXT)""",
    # Histórico do módulo Arranchamento/QDAA: separado do histórico do estoque
    f"""CREATE TABLE IF NOT EXISTS arr_historico (
        id {PK}, quando TEXT, usuario TEXT, acao TEXT, entidade TEXT,
        entidade_id INTEGER, descricao TEXT)""",
    # Alimentados de outras OM e civis, por dia (entram nos vales, na nota para BI e no Ef Alim)
    f"""CREATE TABLE IF NOT EXISTS qdaa_outras_om (
        id {PK}, data TEXT NOT NULL, of INTEGER DEFAULT 0, sgt INTEGER DEFAULT 0, cb INTEGER DEFAULT 0,
        hto INTEGER DEFAULT 0, civis INTEGER DEFAULT 0, cafe INTEGER DEFAULT 0, almoco INTEGER DEFAULT 0,
        jantar INTEGER DEFAULT 0, ceia INTEGER DEFAULT 0)""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_qdaa_outras ON qdaa_outras_om(data)",
    # Cardápio semanal (cadastro e impressão; independente dos mapas)
    f"""CREATE TABLE IF NOT EXISTS cardapio (
        id {PK}, data TEXT NOT NULL, slot TEXT NOT NULL, valor TEXT)""",
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_cardapio ON cardapio(data, slot)",
    f"""CREATE TABLE IF NOT EXISTS login_falhas (
        id {PK}, ip TEXT, quando TEXT)""",
    f"""CREATE TABLE IF NOT EXISTS config (
        id {PK}, chave TEXT UNIQUE, valor TEXT)""",
    f"""CREATE TABLE IF NOT EXISTS arranchamento (
        id {PK},
        data TEXT NOT NULL UNIQUE,
        cafe_of INTEGER DEFAULT 0,
        cafe_sgt INTEGER DEFAULT 0,
        cafe_cb INTEGER DEFAULT 0,
        almoco_of INTEGER DEFAULT 0,
        almoco_sgt INTEGER DEFAULT 0,
        almoco_cb INTEGER DEFAULT 0,
        jantar_of INTEGER DEFAULT 0,
        jantar_sgt INTEGER DEFAULT 0,
        jantar_cb INTEGER DEFAULT 0,
        ceia_of INTEGER DEFAULT 0,
        ceia_sgt INTEGER DEFAULT 0,
        ceia_cb INTEGER DEFAULT 0,
        observacoes TEXT,
        atualizado_por TEXT,
        atualizado_em TEXT)""",
    f"""CREATE TABLE IF NOT EXISTS qdaa_generos (
        id {PK},
        tipo TEXT NOT NULL,
        nome TEXT NOT NULL,
        per_capita {REAL} DEFAULT 0,
        unidade TEXT DEFAULT 'kg',
        regra TEXT DEFAULT 'AJ',
        ordem INTEGER DEFAULT 0,
        ativo INTEGER DEFAULT 1)""",
    f"""CREATE TABLE IF NOT EXISTS qdaa_dia (
        id {PK},
        data TEXT NOT NULL,
        genero_id INTEGER NOT NULL,
        fornecido {REAL},
        ef_alim {REAL},
        refeicoes TEXT)""",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_qdaa_dia ON qdaa_dia(data, genero_id)",
    f"""CREATE TABLE IF NOT EXISTS qdaa_grupos (
        id {PK}, nome TEXT NOT NULL, secao TEXT NOT NULL, fc {REAL} DEFAULT 0, ordem INTEGER DEFAULT 0)""",
    f"""CREATE TABLE IF NOT EXISTS qdaa_guias (
        id {PK}, nr TEXT NOT NULL, data TEXT NOT NULL, observacoes TEXT, usuario TEXT, criado_em TEXT)""",
    f"""CREATE TABLE IF NOT EXISTS qdaa_guia_itens (
        id {PK}, guia_id INTEGER NOT NULL, genero_id INTEGER NOT NULL, qtd {REAL} NOT NULL, lote TEXT, validade TEXT)""",
    "CREATE INDEX IF NOT EXISTS idx_qdaa_gi ON qdaa_guia_itens(guia_id)",
    f"""CREATE TABLE IF NOT EXISTS qdaa_saldo (
        id {PK}, mes TEXT NOT NULL, genero_id INTEGER NOT NULL, saldo {REAL} DEFAULT 0)""",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_qdaa_saldo ON qdaa_saldo(mes, genero_id)",
    f"""CREATE TABLE IF NOT EXISTS qdaa_outros (
        id {PK}, data TEXT NOT NULL, genero_id INTEGER NOT NULL, qtd {REAL} NOT NULL, observacoes TEXT, usuario TEXT)""",
    f"""CREATE TABLE IF NOT EXISTS qr_tabelar (
        id {PK},
        genero TEXT, preparo TEXT, uso TEXT, per_capita TEXT, fator TEXT, calculada TEXT)""",
]


# grupo, seção, fator de consumo (FC, informado pela RM; vem da planilha)
GRUPOS_QDAA = [("Açúcar", "SECOS", 920), ("Arroz", "SECOS", 2068), ("Café", "SECOS", 230), ("Feijão", "SECOS", 1378),
               ("Macarrão", "SECOS", 345), ("Leite em pó", "SECOS", 690), ("Óleo vegetal", "SECOS", 287),
               ("Carne bovina", "FRIGO", 4594), ("Pescado", "FRIGO", 4594), ("Carne de pernil / lombo", "FRIGO", 4594),
               ("Carne de frango", "FRIGO", 4594), ("Creme vegetal e margarina", "FRIGO", 230)]


def grupo_do_genero(nome):
    n = nome.lower()
    for chave, grupo in (("açúcar", "Açúcar"), ("arroz", "Arroz"), ("café", "Café"), ("feij", "Feijão"), ("macarr", "Macarrão"),
                         ("leite", "Leite em pó"), ("óleo", "Óleo vegetal"), ("margarina", "Creme vegetal e margarina"),
                         ("suína", "Carne de pernil / lombo"), ("bisteca", "Carne de pernil / lombo"),
                         ("peixe", "Pescado"), ("tilápia", "Pescado"), ("frango", "Carne de frango"), ("sobrecoxa", "Carne de frango"),
                         ("filé de peito", "Carne de frango")):
        if chave in n:
            return grupo
    return "Carne bovina"


def _semear_qdaa(db):
    """Primeira vez: carrega os gêneros e a Quantidade Tabelar de QR da planilha QDAA."""
    from qdaa_dados import SUBSISTENCIA, QR_GENEROS, QR_TABELAR
    if not db.execute("SELECT COUNT(*) AS n FROM qdaa_generos").fetchone()["n"]:
        for i, (nome, pc, und, regra) in enumerate(SUBSISTENCIA):
            db.execute("INSERT INTO qdaa_generos (tipo, nome, per_capita, unidade, regra, ordem) VALUES ('SUBS', ?, ?, ?, ?, ?)",
                       (nome, pc, und, regra, i))
        for i, (nome, pc, und) in enumerate(QR_GENEROS):
            db.execute("INSERT INTO qdaa_generos (tipo, nome, per_capita, unidade, regra, ordem) VALUES ('QR', ?, ?, ?, 'QR', ?)",
                       (nome, pc, und, i))
    if not db.execute("SELECT COUNT(*) AS n FROM qdaa_grupos").fetchone()["n"]:
        for i, (nome, secao, fc) in enumerate(GRUPOS_QDAA):
            db.execute("INSERT INTO qdaa_grupos (nome, secao, fc, ordem) VALUES (?, ?, ?, ?)", (nome, secao, fc, i))
    for r in db.execute("SELECT id, nome FROM qdaa_generos WHERE tipo = 'SUBS' AND (grupo IS NULL OR grupo = '')").fetchall():
        db.execute("UPDATE qdaa_generos SET grupo = ? WHERE id = ?", (grupo_do_genero(r["nome"]), r["id"]))
    if not db.execute("SELECT COUNT(*) AS n FROM qr_tabelar").fetchone()["n"]:
        for r in QR_TABELAR:
            db.execute("INSERT INTO qr_tabelar (genero, preparo, uso, per_capita, fator, calculada) VALUES (?, ?, ?, ?, ?, ?)", tuple(r))


def init_db():
    con = _conexao_init()
    try:
        for s in SCHEMA:
            con.execute(s)
        con.commit()
        for alt in ("ALTER TABLE qdaa_dia ADD COLUMN refeicoes TEXT", "ALTER TABLE qdaa_generos ADD COLUMN grupo TEXT"):
            try:  # bancos criados antes: colunas novas
                con.execute(alt)
                con.commit()
            except Exception:
                con.rollback()
        _semear_qdaa(PgDb(con) if USE_POSTGRES else con)
        con.commit()
    finally:
        con.close()


@app.errorhandler(500)
def erro_500(e):
    original = getattr(e, "original_exception", None) or e
    print("ERRO 500:", repr(original), file=sys.stderr)
    nome = type(original).__name__
    banco_off = "Operational" in nome or "Connection" in nome or "Timeout" in nome
    if request.path.startswith("/api/"):
        if banco_off:
            return jsonify({"erro": "banco_indisponivel",
                            "mensagem": "O banco de dados estava dormindo e está acordando. Tente de novo em alguns segundos."}), 503
        return jsonify({"erro": "erro_interno",
                        "mensagem": "Ocorreu um erro inesperado no servidor. Se persistir, avise o responsável pelo sistema."}), 500
    return render_template("erro.html", banco_off=banco_off), 503 if banco_off else 500


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ============================================================================
# Utilidades
# ============================================================================
def agora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def hoje():
    return date.today().strftime("%Y-%m-%d")


def parse_num(v):
    """Aceita '1.234,56', '1234,56', '1234.56', '22.5', 'R$ 10' e números."""
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"R\$|\s", "", str(v))
    if not s:
        return 0.0
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif "." in s:
        if not (s.count(".") == 1 and re.search(r"\.\d{1,2}$", s)):
            s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        raise ValueError(f"Número inválido: {v!r}")


def parse_data(s):
    s = (s or "").strip()
    if not s:
        return hoje()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        try:
            date(int(m[1]), int(m[2]), int(m[3]))
            return f"{m[1]}-{m[2]}-{m[3]}"
        except ValueError:
            pass
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m:
        try:
            return date(int(m[3]), int(m[2]), int(m[1])).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError("Data inválida.")


def txt(v, n=200):
    return (str(v).strip() if v is not None else "")[:n]


def erro(msg, status=400):
    return jsonify({"ok": False, "error": msg}), status


def sem_acento(s):
    return unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower().strip()


# ============================================================================
# Login (senha única do setor + nome de quem usa, para o histórico)
# ============================================================================
def auth_ativa():
    return bool(APP_PASSWORD)


def usuario_atual():
    return session.get("nome") or ("local" if not auth_ativa() else "?")


ROTAS_LIVRES = {"login", "logout", "static", "favicon", "entrar_por_passe"}


@app.before_request
def exigir_login():
    if request.endpoint in ROTAS_LIVRES:
        return None
    if not auth_ativa():
        if USE_POSTGRES:  # em produção, sem senha = bloqueado
            if request.path.startswith("/api/"):
                return jsonify({"erro": "sem_senha", "mensagem": "Sistema sem senha configurada (APP_PASSWORD)."}), 503
            return render_template("login.html", sem_senha=True), 503
        return None
    if session.get("ok"):
        return None
    if request.path.startswith("/api/"):
        return jsonify({"erro": "nao_autenticado", "mensagem": "Sua sessão expirou. Entre novamente."}), 401
    return redirect(url_for("login", next=request.full_path if request.query_string else request.path))


def iniciais(nome):
    partes = [p for p in re.split(r"\s+", (nome or "").strip()) if p and p[0].isalpha()]
    if not partes:
        return "•"
    return (partes[0][0] + (partes[-1][0] if len(partes) > 1 else "")).upper()


@app.context_processor
def contexto_templates():
    return {"usuario": session.get("nome"), "auth_ativa": auth_ativa(), "iniciais": iniciais(session.get("nome")), "outro_sistema": "Empenhos" if url_empenhos() else None}


def _ip():
    return (request.headers.get("X-Forwarded-For") or request.remote_addr or "?").split(",")[0].strip()


@app.route("/login", methods=["GET", "POST"])
def login():
    if not auth_ativa():
        if USE_POSTGRES:
            return render_template("login.html", sem_senha=True), 503
        return redirect("/")
    erro_msg, nome = None, ""
    if request.args.get("aviso") == "passe":
        erro_msg = "O acesso direto expirou ou não foi aceito. Entre com a senha."
    if request.method == "POST":
        db = get_db()
        nome = (request.form.get("nome") or "").strip()[:60]
        senha = request.form.get("senha") or ""
        limite = (datetime.now() - timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")
        falhas = db.execute("SELECT COUNT(*) AS n FROM login_falhas WHERE ip = ? AND quando > ?",
                            (_ip(), limite)).fetchone()["n"]
        if falhas >= 5:
            erro_msg = "Muitas tentativas erradas. Aguarde 15 minutos e tente de novo."
        elif not nome:
            erro_msg = "Informe seu nome (ele aparece no histórico de alterações)."
        elif not hmac.compare_digest(senha.encode(), APP_PASSWORD.encode()):
            db.execute("INSERT INTO login_falhas (ip, quando) VALUES (?, ?)", (_ip(), agora()))
            db.commit()
            time.sleep(0.5)
            erro_msg = "Senha incorreta."
        else:
            session.clear()
            session.permanent = True
            session["ok"] = True
            session["nome"] = nome
            db.execute("DELETE FROM login_falhas WHERE ip = ?", (_ip(),))
            registrar(db, "LOGIN", "sessao", None, None, f"{nome} entrou no sistema")
            db.commit()
            destino = request.args.get("next") or "/"
            if not destino.startswith("/") or destino.startswith("//"):
                destino = "/"
            return redirect(destino)
    return render_template("login.html", erro=erro_msg, nome=nome)


@app.route("/favicon.ico")
def favicon():
    return send_file(os.path.join(BASE_DIR, "static", "img", "favicon.ico"),
                     mimetype="image/vnd.microsoft.icon", max_age=86400)


# ============================================================================
# ATALHO PARA O SISTEMA DE EMPENHOS (entrada direta, sem digitar a senha de novo)
# Variáveis: EMPENHOS_URL (endereço do outro sistema) e SSO_SECRET (a mesma nos dois). Ver sso.py.
# ============================================================================
def url_empenhos():
    url = (os.environ.get("EMPENHOS_URL") or "").strip().rstrip("/")
    if url and not re.match(r"^https?://", url):
        url = "https://" + url
    return url


@app.route("/ir/empenhos")
def ir_empenhos():
    url = url_empenhos()
    if not url:
        return redirect("/")
    passe = sso.gerar_passe(session.get("nome"), "empenhos") if auth_ativa() and session.get("ok") else None
    if not passe:  # sem SSO_SECRET: só abre o outro sistema, que pede a senha
        return redirect(url + "/")
    resp = make_response(render_template("passagem.html", sistema="Empenhos", acao=url + "/entrar", passe=passe))
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/entrar", methods=["POST"])
def entrar_por_passe():
    if not auth_ativa():
        return redirect("/")
    nome = sso.validar_passe(request.form.get("passe") or "", "estoque")
    if not nome:
        return redirect(url_for("login", aviso="passe"))
    session.clear()
    session.permanent = True
    session["ok"] = True
    session["nome"] = nome
    db = get_db()
    registrar(db, "LOGIN", "sessao", None, None, f"{nome} entrou vindo do sistema de Empenhos")
    db.commit()
    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login") if auth_ativa() else "/")


def registrar(db, acao, entidade, entidade_id, item_id, descricao):
    db.execute(
        "INSERT INTO auditoria (quando, usuario, acao, entidade, entidade_id, item_id, descricao)"
        " VALUES (?,?,?,?,?,?,?)",
        (agora(), usuario_atual(), acao, entidade, entidade_id, item_id, descricao))


def registrar_arr(db, acao, entidade, entidade_id, _item_id, descricao):
    """Histórico próprio do Arranchamento/QDAA (não toca no histórico do estoque)."""
    db.execute(
        "INSERT INTO arr_historico (quando, usuario, acao, entidade, entidade_id, descricao)"
        " VALUES (?,?,?,?,?,?)",
        (agora(), usuario_atual(), acao, entidade, entidade_id, descricao))


# ============================================================================
# Regras de estoque
# ============================================================================
def fmt_qtd(v):
    v = round(float(v or 0), 3)
    return str(int(v)) if v == int(v) else f"{v:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def situacao(saldo, minimo, maximo):
    """zerado > baixo (abaixo do mínimo) > excesso (acima do máximo) > ok"""
    if saldo <= EPS:
        return "zerado"
    if minimo and saldo < minimo - EPS:
        return "baixo"
    if maximo and saldo > maximo + EPS:
        return "excesso"
    return "ok"


class SaldoNegativo(ValueError):
    pass


def recalcular_item(db, item_id):
    """Confere, em ordem cronológica, que o saldo nunca fica negativo. Recusa
    (SaldoNegativo) qualquer histórico inconsistente — assim saídas e estornos
    nunca deixam o estoque errado."""
    movs = db.execute("SELECT qtde, data FROM movimentos WHERE item_id = ? ORDER BY data, id", (item_id,)).fetchall()
    saldo = 0.0
    for m in movs:
        saldo += float(m["qtde"])
        if saldo < -EPS:
            raise SaldoNegativo(
                f"Saldo ficaria negativo em {fmt_data(m['data'])} ({fmt_qtd(saldo)}). "
                "Confira as datas e quantidades.")
    return saldo


def fmt_data(s):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s or "")
    return f"{m[3]}/{m[2]}/{m[1]}" if m else (s or "")


SQL_ITENS = """SELECT i.*, COALESCE((SELECT SUM(m.qtde) FROM movimentos m WHERE m.item_id = i.id), 0) AS saldo,
    (SELECT COUNT(*) FROM movimentos m WHERE m.item_id = i.id) AS n_mov,
    (SELECT MAX(m.data) FROM movimentos m WHERE m.item_id = i.id) AS ultima_mov
    FROM itens i"""


def completar_item(r):
    d = dict(r)
    saldo = float(d["saldo"] or 0)
    if abs(saldo) < 1e-9:
        saldo = 0.0
    minimo, maximo = float(d["estoque_minimo"] or 0), float(d["estoque_maximo"] or 0)
    d["saldo"] = round(saldo, 6)
    d["estoque_minimo"], d["estoque_maximo"] = minimo, maximo
    d["situacao"] = situacao(saldo, minimo, maximo)
    d["ativo"] = bool(d["ativo"])
    # sugestão de reposição: o que falta para chegar ao máximo (ou ao dobro do mínimo)
    alvo = maximo or (minimo * 2)
    d["repor"] = round(max(0.0, alvo - saldo), 3) if d["situacao"] in ("zerado", "baixo") and alvo else 0.0
    return d


def item_completo(db, iid):
    r = db.execute(SQL_ITENS + " WHERE i.id = ?", (iid,)).fetchone()
    return completar_item(r) if r else None


def nome_item(it):
    return f"{it['codigo']} — {it['descricao']}"


def dados_item(data):
    """Valida o corpo de criar/editar item. Devolve (dict, erro)."""
    codigo, descricao = txt(data.get("codigo"), 40), txt(data.get("descricao"), 200)
    if not codigo:
        return None, "Informe o código do item."
    if not descricao:
        return None, "Informe a descrição do item."
    try:
        minimo, maximo = parse_num(data.get("estoque_minimo")), parse_num(data.get("estoque_maximo"))
    except ValueError as e:
        return None, str(e)
    if minimo < 0 or maximo < 0:
        return None, "Estoque mínimo e máximo não podem ser negativos."
    if maximo and minimo and maximo < minimo:
        return None, "O estoque máximo não pode ser menor que o mínimo."
    return {
        "codigo": codigo, "descricao": descricao,
        "categoria": txt(data.get("categoria"), 60), "unidade": txt(data.get("unidade"), 12).upper() or "UN",
        "estoque_minimo": minimo, "estoque_maximo": maximo,
        "observacoes": txt(data.get("observacoes"), 500),
    }, None


def codigo_existe(db, codigo, ignorar_id=None):
    for r in db.execute("SELECT id, codigo FROM itens").fetchall():
        if sem_acento(r["codigo"]) == sem_acento(codigo) and r["id"] != ignorar_id:
            return r["id"]
    return None


def inserir_movimento(db, item_id, tipo, qtde_assinada, data, obs):
    cur = db.execute(
        "INSERT INTO movimentos (item_id, tipo, qtde, data, observacoes, usuario, criado_em)"
        " VALUES (?,?,?,?,?,?,?)",
        (item_id, tipo, qtde_assinada, data, obs, usuario_atual(), agora()))
    return cur.lastrowid


# ============================================================================
# Páginas
# ============================================================================
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/estoque")
def pag_estoque():
    return render_template("estoque.html")


@app.route("/movimentacoes")
def pag_movimentacoes():
    return render_template("movimentacoes.html")


@app.route("/historico")
def pag_historico():
    return render_template("historico.html")


@app.route("/importar")
def pag_importar():
    return render_template("importar.html")


# ============================================================================
# API — itens
# ============================================================================
@app.route("/api/itens")
def api_itens():
    db = get_db()
    return jsonify([completar_item(r) for r in db.execute(SQL_ITENS + " ORDER BY i.descricao").fetchall()])


@app.route("/api/itens", methods=["POST"])
def api_criar_item():
    db = get_db()
    data = request.get_json(silent=True) or {}
    d, msg = dados_item(data)
    if msg:
        return erro(msg)
    if codigo_existe(db, d["codigo"]):
        return erro(f"Já existe um item com o código {d['codigo']}.", 409)
    try:
        saldo_ini = parse_num(data.get("saldo_inicial"))
        dt = parse_data(data.get("data"))
    except ValueError as e:
        return erro(str(e))
    if saldo_ini < 0:
        return erro("O saldo inicial não pode ser negativo.")
    try:
        cur = db.execute(
            "INSERT INTO itens (codigo, descricao, categoria, unidade, estoque_minimo,"
            " estoque_maximo, ativo, observacoes, criado_em) VALUES (?,?,?,?,?,?,1,?,?)",
            (d["codigo"], d["descricao"], d["categoria"], d["unidade"],
             d["estoque_minimo"], d["estoque_maximo"], d["observacoes"], agora()))
        iid = cur.lastrowid
        if saldo_ini > EPS:
            inserir_movimento(db, iid, "ENTRADA", saldo_ini, dt, "Saldo inicial")
            recalcular_item(db, iid)
        registrar(db, "CRIAR", "item", iid, iid,
                  f"Cadastrou o item {d['codigo']} — {d['descricao']}"
                  + (f" com saldo inicial de {fmt_qtd(saldo_ini)} {d['unidade']}" if saldo_ini > EPS else ""))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "id": iid})


@app.route("/api/itens/<int:iid>")
def api_detalhe_item(iid):
    db = get_db()
    it = item_completo(db, iid)
    if not it:
        return erro("Item não encontrado.", 404)
    movs = [dict(r) for r in db.execute(
        "SELECT * FROM movimentos WHERE item_id = ? ORDER BY data, id", (iid,)).fetchall()]
    acc = 0.0
    for m in movs:  # kardex: saldo após cada movimento
        acc += float(m["qtde"])
        m["saldo_apos"] = round(acc, 6)
    movs.reverse()
    return jsonify({"item": it, "movimentos": movs})


@app.route("/api/itens/<int:iid>", methods=["PUT"])
def api_editar_item(iid):
    db = get_db()
    atual = item_completo(db, iid)
    if not atual:
        return erro("Item não encontrado.", 404)
    d, msg = dados_item(request.get_json(silent=True) or {})
    if msg:
        return erro(msg)
    if codigo_existe(db, d["codigo"], ignorar_id=iid):
        return erro(f"Já existe outro item com o código {d['codigo']}.", 409)
    db.execute(
        "UPDATE itens SET codigo=?, descricao=?, categoria=?, unidade=?, estoque_minimo=?,"
        " estoque_maximo=?, observacoes=? WHERE id=?",
        (d["codigo"], d["descricao"], d["categoria"], d["unidade"],
         d["estoque_minimo"], d["estoque_maximo"], d["observacoes"], iid))
    registrar(db, "EDITAR", "item", iid, iid, f"Editou o item {d['codigo']} — {d['descricao']}")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/itens/<int:iid>/arquivar", methods=["POST"])
def api_arquivar_item(iid):
    db = get_db()
    it = item_completo(db, iid)
    if not it:
        return erro("Item não encontrado.", 404)
    novo = 0 if it["ativo"] else 1
    if novo == 0 and it["saldo"] > EPS:
        return erro("Só é possível arquivar item com saldo zerado. Dê baixa no saldo restante antes.", 409)
    db.execute("UPDATE itens SET ativo = ? WHERE id = ?", (novo, iid))
    registrar(db, "EDITAR", "item", iid, iid, f"{'Reativou' if novo else 'Arquivou'} o item {nome_item(it)}")
    db.commit()
    return jsonify({"ok": True, "ativo": bool(novo)})


@app.route("/api/itens/<int:iid>", methods=["DELETE"])
def api_excluir_item(iid):
    db = get_db()
    it = item_completo(db, iid)
    if not it:
        return erro("Item não encontrado.", 404)
    if it["n_mov"]:
        return erro("Este item tem movimentações e não pode ser excluído. Use “Arquivar” para tirá-lo da lista.", 409)
    db.execute("DELETE FROM itens WHERE id = ?", (iid,))
    registrar(db, "EXCLUIR", "item", iid, None, f"Excluiu o item {nome_item(it)} (sem movimentações)")
    db.commit()
    return jsonify({"ok": True})


# ============================================================================
# API — movimentações
# ============================================================================
@app.route("/api/movimentos")
def api_movimentos():
    db = get_db()
    sql = ("SELECT m.*, i.codigo, i.descricao, i.unidade FROM movimentos m JOIN itens i ON i.id = m.item_id"
           " WHERE 1=1")
    p = []
    for campo, col in (("item_id", "m.item_id"), ("tipo", "m.tipo")):
        v = request.args.get(campo)
        if v:
            sql += f" AND {col} = ?"
            p.append(int(v) if campo == "item_id" else v.upper())
    if request.args.get("de"):
        sql += " AND m.data >= ?"
        p.append(request.args["de"])
    if request.args.get("ate"):
        sql += " AND m.data <= ?"
        p.append(request.args["ate"])
    try:
        limite = max(1, min(int(request.args.get("limite", 500)), 5000))
    except ValueError:
        limite = 500
    sql += f" ORDER BY m.data DESC, m.id DESC LIMIT {limite}"
    rows = [dict(r) for r in db.execute(sql, tuple(p)).fetchall()]
    return jsonify(rows)


@app.route("/api/movimentos", methods=["POST"])
def api_criar_movimento():
    db = get_db()
    data = request.get_json(silent=True) or {}
    tipo = str(data.get("tipo") or "").upper()
    if tipo not in TIPOS:
        return erro("Tipo de movimentação inválido.")
    try:
        iid = int(data.get("item_id"))
    except (TypeError, ValueError):
        return erro("Escolha o item.")
    it = item_completo(db, iid)
    if not it:
        return erro("Item não encontrado.", 404)
    if not it["ativo"]:
        return erro("Este item está arquivado. Reative-o antes de movimentar.", 409)
    try:
        dt = parse_data(data.get("data"))
        if dt > hoje():
            return erro("A data da movimentação não pode estar no futuro.")
        obs = txt(data.get("observacoes"), 300)
        if tipo == "AJUSTE":
            contado = parse_num(data.get("saldo_contado"))
            if contado < 0:
                return erro("O saldo contado não pode ser negativo.")
            qtde = contado - it["saldo"]
            if abs(qtde) < 1e-9:
                return erro("O saldo contado é igual ao saldo do sistema; nada a ajustar.")
            if not obs:
                return erro("Explique o motivo do ajuste (ex.: contagem física, avaria, perda).")
        else:
            q = parse_num(data.get("qtde"))
            if q <= 0:
                return erro("A quantidade deve ser maior que zero.")
            if tipo == "ENTRADA":
                qtde = q
            else:
                if q > it["saldo"] + EPS:
                    return erro(f"Saldo insuficiente: há {fmt_qtd(it['saldo'])} {it['unidade']} em estoque.", 409)
                qtde = -q
    except ValueError as e:
        return erro(str(e))
    try:
        mid = inserir_movimento(db, iid, tipo, qtde, dt, obs)
        recalcular_item(db, iid)
        rot = {"ENTRADA": "Entrada", "SAIDA": "Saída", "AJUSTE": "Ajuste"}[tipo]
        sinal = "+" if qtde > 0 else "−"
        registrar(db, tipo, "movimento", mid, iid,
                  f"{rot} de {sinal}{fmt_qtd(abs(qtde))} {it['unidade']} — {nome_item(it)}")
        db.commit()
    except SaldoNegativo as e:
        db.rollback()
        return erro(str(e), 409)
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "id": mid, "item": item_completo(db, iid)})


@app.route("/api/movimentos/<int:mid>", methods=["DELETE"])
def api_estornar_movimento(mid):
    db = get_db()
    m = db.execute("SELECT * FROM movimentos WHERE id = ?", (mid,)).fetchone()
    if not m:
        return erro("Movimentação não encontrada.", 404)
    it = item_completo(db, m["item_id"])
    try:
        db.execute("DELETE FROM movimentos WHERE id = ?", (mid,))
        recalcular_item(db, m["item_id"])
        registrar(db, "ESTORNAR", "movimento", mid, m["item_id"],
                  f"Estornou {m['tipo'].lower()} de {fmt_qtd(abs(m['qtde']))} {it['unidade']} de {fmt_data(m['data'])} — {nome_item(it)}")
        db.commit()
    except SaldoNegativo as e:
        db.rollback()
        return erro("Não dá para estornar: " + str(e), 409)
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True})


# ============================================================================
# Baixa de vários materiais de uma vez
# ============================================================================
@app.route("/api/movimentos/lote", methods=["POST"])
def api_saida_lote():
    """Dá baixa em vários itens de uma vez. É tudo ou nada: se alguma linha não puder ser
    lançada, nada é gravado e a resposta lista o que corrigir."""
    db = get_db()
    data = request.get_json(silent=True) or {}
    linhas = data.get("itens")
    if not isinstance(linhas, list) or not linhas:
        return erro("Escolha ao menos um material.")
    if len(linhas) > 200:
        return erro("Máximo de 200 materiais por baixa.")
    try:
        dt = parse_data(data.get("data"))
    except ValueError as e:
        return erro(str(e))
    if dt > hoje():
        return erro("A data da baixa não pode estar no futuro.")
    obs = txt(data.get("observacoes"), 300)
    erros, feitos = [], []
    try:
        for n, ln in enumerate(linhas, start=1):
            try:
                iid = int(ln.get("item_id"))
                q = parse_num(ln.get("qtde"))
            except (TypeError, ValueError, AttributeError):
                erros.append(f"Linha {n}: item ou quantidade inválidos.")
                continue
            it = item_completo(db, iid)
            if not it:
                erros.append(f"Linha {n}: item não encontrado.")
                continue
            if not it["ativo"]:
                erros.append(f"{nome_item(it)}: item arquivado.")
                continue
            if q <= 0:
                erros.append(f"{nome_item(it)}: a quantidade deve ser maior que zero.")
                continue
            mid = inserir_movimento(db, iid, "SAIDA", -q, dt, obs)
            try:
                recalcular_item(db, iid)
            except SaldoNegativo:
                erros.append(f"{nome_item(it)}: saldo insuficiente (há {fmt_qtd(it['saldo'])} {it['unidade']}, "
                             f"pedido {fmt_qtd(q)}).")
                continue
            registrar(db, "SAIDA", "movimento", mid, iid,
                      f"Saída de −{fmt_qtd(q)} {it['unidade']} — {nome_item(it)} (baixa em lote)")
            feitos.append(iid)
        if erros:
            db.rollback()
            return jsonify({"ok": False, "error": "Nada foi lançado. Corrija os itens abaixo e tente de novo.",
                            "erros": erros}), 409
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "lancadas": len(feitos)})


# ============================================================================
# Zerar o sistema
# ============================================================================
@app.route("/api/zerar", methods=["POST"])
def api_zerar():
    """Apaga todos os itens e movimentações. O Histórico é mantido e recebe o registro desta ação."""
    db = get_db()
    if str((request.get_json(silent=True) or {}).get("confirmacao") or "").strip().upper() != "ZERAR":
        return erro("Para confirmar, digite ZERAR.")
    n_it = db.execute("SELECT COUNT(*) AS n FROM itens").fetchone()["n"]
    n_mv = db.execute("SELECT COUNT(*) AS n FROM movimentos").fetchone()["n"]
    try:
        db.execute("DELETE FROM movimentos")
        db.execute("DELETE FROM itens")
        registrar(db, "EXCLUIR", "sistema", None, None,
                  f"ZEROU O SISTEMA: apagou {n_it} item(ns) e {n_mv} movimentação(ões)")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "itens": n_it, "movimentos": n_mv})



# ============================================================================
# Arranchamento: quantos militares comem no quartel em cada refeição
# ============================================================================
REFEICOES = [("cafe", "Café da manhã"), ("almoco", "Almoço"), ("jantar", "Jantar"), ("ceia", "Ceia")]
CATEGORIAS = [("of", "Oficiais"), ("sgt", "ST / Sgt"), ("cb", "Cb / Sd")]
DIAS_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]
CAMPOS_ARR = [f"{r}_{c}" for r, _ in REFEICOES for c, _ in CATEGORIAS]
SIG_PADRAO = {
    "sig_local": "Quartel em Olinda - PE",
    "sig_aprov": "Marcos Christopher de Sousa Martins – 1° TEN",
    "sig_aprov_funcao": "Aprovisionador",
    "sig_furriel": "",
    "sig_furriel_funcao": "Furriel",
    "sig_ccap": "",
    "sig_ccap_funcao": "Comandante da CCAP",
    "sig_fisc": "",
    "sig_fisc_funcao": "Fiscal Administrativo",
    "sig_od": "",
    "sig_od_funcao": "Ordenador de Despesas",
}


def data_extenso(iso):
    d = date.fromisoformat(iso)
    return f"{d.day:02d} de {MESES[d.month - 1]} de {d.year}"


def valida_dia(s):
    try:
        return date.fromisoformat(str(s or "")[:10]).isoformat()
    except ValueError:
        raise ValueError("Data inválida.")


def arr_vazio(data):
    d = {"data": data, "observacoes": ""}
    d.update({k: 0 for k in CAMPOS_ARR})
    return d


def arr_do_dia(db, data):
    r = db.execute("SELECT * FROM arranchamento WHERE data = ?", (data,)).fetchone()
    return (dict(r) if r else arr_vazio(data)), bool(r)


def arr_totais(d):
    """Totais por refeição e por categoria, e as etapas completas (maior efetivo entre as refeições)."""
    ref = {}
    for r, _ in REFEICOES:
        ref[r] = {c: int(d.get(f"{r}_{c}") or 0) for c, _ in CATEGORIAS}
        ref[r]["total"] = sum(ref[r][c] for c, _ in CATEGORIAS)
    comp = {c: max(ref[r][c] for r, _ in REFEICOES) for c, _ in CATEGORIAS}
    comp["total"] = sum(comp.values())
    return {"refeicoes": ref, "completas": comp}


def arr_valores(data):
    """Lê o corpo da requisição: {refeicao: {categoria: n}} -> campos da tabela."""
    v = {}
    src = data.get("valores") or {}
    for r, rot in REFEICOES:
        for c, crot in CATEGORIAS:
            bruto = (src.get(r) or {}).get(c)
            try:
                n = int(parse_num(bruto)) if bruto not in (None, "") else 0
            except ValueError:
                raise ValueError(f"Quantidade inválida em {rot} / {crot}.")
            if n < 0 or n > 99999:
                raise ValueError(f"Quantidade inválida em {rot} / {crot}: use um número inteiro de 0 a 99.999.")
            v[f"{r}_{c}"] = n
    return v


def arr_gravar(db, data, v, obs=None):
    existe = db.execute("SELECT id FROM arranchamento WHERE data = ?", (data,)).fetchone()
    cols = CAMPOS_ARR
    if existe:
        sets = ", ".join(f"{c} = ?" for c in cols) + (", observacoes = ?" if obs is not None else "") + ", atualizado_por = ?, atualizado_em = ?"
        args = [v[c] for c in cols] + ([obs] if obs is not None else []) + [usuario_atual(), agora(), existe["id"]]
        db.execute(f"UPDATE arranchamento SET {sets} WHERE id = ?", args)
    else:
        db.execute(
            f"INSERT INTO arranchamento (data, {', '.join(cols)}, observacoes, atualizado_por, atualizado_em)"
            f" VALUES (?, {', '.join('?' for _ in cols)}, ?, ?, ?)",
            [data] + [v[c] for c in cols] + [obs or "", usuario_atual(), agora()])
    return bool(existe)


def resumo_arr(d):
    t = arr_totais(d)["refeicoes"]
    return ", ".join(f"{rot} {t[r]['total']}" for r, rot in REFEICOES)


@app.route("/arranchamento")
def pag_arranchamento():
    return render_template("arranchamento.html", refeicoes=REFEICOES, categorias=CATEGORIAS)


@app.route("/api/arranchamento")
def api_arranchamento():
    db = get_db()
    try:
        data = valida_dia(request.args.get("data") or hoje())
    except ValueError as e:
        return erro(str(e))
    d, existe = arr_do_dia(db, data)
    ant = db.execute("SELECT data FROM arranchamento WHERE data < ? ORDER BY data DESC LIMIT 1", (data,)).fetchone()
    d.update(arr_totais(d))
    return jsonify({"ok": True, "registro": d, "existe": existe, "anterior": ant["data"] if ant else None,
                    "dia_semana": DIAS_SEMANA[date.fromisoformat(data).weekday()]})


@app.route("/api/arranchamento", methods=["PUT"])
def api_arranchamento_salvar():
    db = get_db()
    body = request.get_json(silent=True) or {}
    try:
        data = valida_dia(body.get("data"))
        v = arr_valores(body)
    except ValueError as e:
        return erro(str(e))
    obs = txt(body.get("observacoes"), 300) if "observacoes" in body else None
    try:
        edit = arr_gravar(db, data, v, obs)
        d, _ = arr_do_dia(db, data)
        registrar(db, "EDITAR" if edit else "CRIAR", "arranchamento", None, None,
                  f"Arranchamento de {data_extenso(data)}: {resumo_arr(d)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    d.update(arr_totais(d))
    return jsonify({"ok": True, "registro": d})


@app.route("/api/arranchamento", methods=["DELETE"])
def api_arranchamento_limpar():
    db = get_db()
    try:
        data = valida_dia(request.args.get("data"))
    except ValueError as e:
        return erro(str(e))
    if db.execute("DELETE FROM arranchamento WHERE data = ?", (data,)).rowcount:
        registrar_arr(db, "EXCLUIR", "arranchamento", None, None, f"Apagou o arranchamento de {data_extenso(data)}")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/arranchamento/periodo", methods=["POST"])
def api_arranchamento_periodo():
    """Aplica os mesmos quantitativos a vários dias (por exemplo, todos os dias úteis do mês)."""
    db = get_db()
    body = request.get_json(silent=True) or {}
    try:
        de, ate = valida_dia(body.get("de")), valida_dia(body.get("ate"))
        v = arr_valores(body)
    except ValueError as e:
        return erro(str(e))
    d0, d1 = date.fromisoformat(de), date.fromisoformat(ate)
    if d1 < d0:
        return erro("A data final deve ser igual ou posterior à inicial.")
    if (d1 - d0).days > 92:
        return erro("O período pode ter no máximo 93 dias.")
    dias = body.get("dias_semana")
    dias = set(int(x) for x in dias) if isinstance(dias, list) and dias else set(range(7))
    n = 0
    try:
        d = d0
        while d <= d1:
            if d.weekday() in dias:
                arr_gravar(db, d.isoformat(), v)
                n += 1
            d += timedelta(days=1)
        if not n:
            return erro("Nenhum dia do período coincide com os dias da semana escolhidos.")
        registrar_arr(db, "EDITAR", "arranchamento", None, None,
                  f"Aplicou o mesmo arranchamento a {n} dia(s), de {data_extenso(de)} a {data_extenso(ate)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "dias": n})


def arr_mes(db, mes):
    ano, m = int(mes[:4]), int(mes[5:7])
    ini = date(ano, m, 1)
    fim = (date(ano + (m == 12), m % 12 + 1, 1) - timedelta(days=1))
    rows = {r["data"]: dict(r) for r in db.execute(
        "SELECT * FROM arranchamento WHERE data >= ? AND data <= ?", (ini.isoformat(), fim.isoformat())).fetchall()}
    dias, soma = [], {r: {**{c: 0 for c, _ in CATEGORIAS}, "total": 0} for r, _ in REFEICOES}
    for n in range(1, fim.day + 1):
        iso = date(ano, m, n).isoformat()
        r = rows.get(iso)
        t = arr_totais(r or arr_vazio(iso))
        if r:
            for rf, _ in REFEICOES:
                for c, _ in CATEGORIAS:
                    soma[rf][c] += t["refeicoes"][rf][c]
                soma[rf]["total"] += t["refeicoes"][rf]["total"]
        dias.append({"dia": n, "data": iso, "semana": DIAS_SEMANA[date(ano, m, n).weekday()][:3],
                     "preenchido": bool(r), **t})
    return {"mes": f"{ano:04d}-{m:02d}", "rotulo": f"{MESES[m - 1]} de {ano}", "dias": dias, "soma": soma,
            "preenchidos": sum(1 for x in dias if x["preenchido"])}


@app.route("/api/arranchamento/mes")
def api_arranchamento_mes():
    mes = request.args.get("mes") or hoje()[:7]
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes):
        return erro("Mês inválido.")
    return jsonify({"ok": True, **arr_mes(get_db(), mes)})


def ler_assinaturas(db):
    cfg = dict(SIG_PADRAO)
    for r in db.execute("SELECT chave, valor FROM config").fetchall():
        if r["chave"] in cfg:
            cfg[r["chave"]] = r["valor"] or ""
    return cfg


@app.route("/api/assinaturas", methods=["GET", "PUT"])
def api_assinaturas():
    db = get_db()
    if request.method == "PUT":
        body = request.get_json(silent=True) or {}
        for k in SIG_PADRAO:
            if k in body:
                val = txt(body[k], 120)
                if db.execute("SELECT id FROM config WHERE chave = ?", (k,)).fetchone():
                    db.execute("UPDATE config SET valor = ? WHERE chave = ?", (val, k))
                else:
                    db.execute("INSERT INTO config (chave, valor) VALUES (?, ?)", (k, val))
        registrar(db, "EDITAR", "config", None, None, "Alterou local e assinaturas dos relatórios")
        db.commit()
    return jsonify({"ok": True, "assinaturas": ler_assinaturas(db)})


@app.route("/arranchamento/relatorio")
def pag_arranchamento_relatorio():
    """Relatório para impressão: do dia (?data=AAAA-MM-DD) ou do mês (?mes=AAAA-MM)."""
    db = get_db()
    sig = ler_assinaturas(db)
    mes = request.args.get("mes")
    if mes:
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes):
            return "Mês inválido.", 400
        return render_template("arranchamento_relatorio.html", modo="mes", rel=arr_mes(db, mes), sig=sig,
                               refeicoes=REFEICOES, categorias=CATEGORIAS, emitido=data_extenso(hoje()), gerado=agora()[8:10] + "/" + agora()[5:7] + "/" + agora()[:4] + " " + agora()[11:16])
    try:
        data = valida_dia(request.args.get("data") or hoje())
    except ValueError:
        return "Data inválida.", 400
    d, existe = arr_do_dia(db, data)
    return render_template("arranchamento_relatorio.html", modo="dia", reg=d, existe=existe, tot=arr_totais(d),
                           data_ext=data_extenso(data), semana=DIAS_SEMANA[date.fromisoformat(data).weekday()],
                           sig=sig, refeicoes=REFEICOES, categorias=CATEGORIAS, emitido=data_extenso(hoje()), gerado=agora()[8:10] + "/" + agora()[5:7] + "/" + agora()[:4] + " " + agora()[11:16])


# ============================================================================
# API — painel
# ============================================================================
@app.route("/api/stats")
def api_stats():
    db = get_db()
    itens = [completar_item(r) for r in db.execute(SQL_ITENS).fetchall()]
    ativos = [i for i in itens if i["ativo"]]
    cont = {"ok": 0, "baixo": 0, "zerado": 0, "excesso": 0}
    for i in ativos:
        cont[i["situacao"]] += 1

    hj = date.today()
    ini_mes = hj.replace(day=1).strftime("%Y-%m-%d")
    ini_12 = (hj.replace(day=1) - timedelta(days=335)).replace(day=1).strftime("%Y-%m-%d")
    ini_30 = (hj - timedelta(days=30)).strftime("%Y-%m-%d")
    movs = db.execute("SELECT item_id, tipo, qtde, data FROM movimentos WHERE data >= ?",
                      (min(ini_12, ini_30),)).fetchall()
    meses = {}
    y, mth = hj.year, hj.month
    for _ in range(12):
        meses[f"{y:04d}-{mth:02d}"] = {"mes": f"{y:04d}-{mth:02d}", "entradas": 0, "saidas": 0}
        mth -= 1
        if mth == 0:
            y, mth = y - 1, 12
    saidas30, n_mes, ent_mes, sai_mes = {}, 0, 0, 0
    for m in movs:
        q = float(m["qtde"])
        chave = m["data"][:7]
        if chave in meses:
            if m["tipo"] == "ENTRADA":
                meses[chave]["entradas"] += 1
            elif m["tipo"] == "SAIDA":
                meses[chave]["saidas"] += 1
        if m["data"] >= ini_mes:
            n_mes += 1
            if m["tipo"] == "ENTRADA":
                ent_mes += 1
            elif m["tipo"] == "SAIDA":
                sai_mes += 1
        if m["tipo"] == "SAIDA" and m["data"] >= ini_30:
            saidas30[m["item_id"]] = saidas30.get(m["item_id"], 0.0) + abs(q)
    por_id = {i["id"]: i for i in itens}
    top_saidas = sorted(saidas30.items(), key=lambda kv: -kv[1])[:5]
    cat = {}
    for i in ativos:
        c = i["categoria"] or "Sem categoria"
        cat[c] = cat.get(c, 0) + 1
    criticos = sorted([i for i in ativos if i["situacao"] in ("zerado", "baixo")],
                      key=lambda i: (0 if i["situacao"] == "zerado" else 1,
                                     (i["saldo"] / i["estoque_minimo"]) if i["estoque_minimo"] else 0))
    return jsonify({
        "itens_ativos": len(ativos), "itens_arquivados": len(itens) - len(ativos),
        "situacao": cont,
        "movimentos_mes": n_mes, "entradas_mes": ent_mes, "saidas_mes": sai_mes,
        "criticos_total": len(criticos),
        "no_ponto_pedido": analise_reposicao(db)["pedir"],
        "criticos": [{k: c[k] for k in ("id", "codigo", "descricao", "unidade", "saldo", "estoque_minimo",
                                          "situacao", "repor")} for c in criticos[:8]],
        "top_saldo": [{"id": i["id"], "codigo": i["codigo"], "descricao": i["descricao"], "unidade": i["unidade"],
                       "saldo": i["saldo"]} for i in sorted(ativos, key=lambda i: -i["saldo"])[:5] if i["saldo"] > 0],
        "top_saidas": [{"id": iid, "codigo": por_id[iid]["codigo"], "descricao": por_id[iid]["descricao"],
                        "unidade": por_id[iid]["unidade"], "qtde": round(q, 3)}
                       for iid, q in top_saidas if iid in por_id],
        "categorias": [{"categoria": k, "itens": v} for k, v in sorted(cat.items(), key=lambda kv: -kv[1])[:6]],
        "evolucao": [meses[k] for k in sorted(meses)],
    })


@app.route("/api/alertas")
def api_alertas():
    """Leve: só o contador do menu (itens ativos zerados ou abaixo do mínimo)."""
    db = get_db()
    n = sum(1 for r in db.execute(SQL_ITENS + " WHERE i.ativo = 1").fetchall()
            if completar_item(r)["situacao"] in ("zerado", "baixo"))
    return jsonify({"repor": n})


@app.route("/api/historico")
def api_historico():
    db = get_db()
    try:
        limite = max(1, min(int(request.args.get("limite", 1000)), 5000))
    except ValueError:
        limite = 1000
    rows = db.execute(
        "SELECT a.*, i.codigo FROM auditoria a LEFT JOIN itens i ON i.id = a.item_id"
        " WHERE a.entidade NOT IN ('arranchamento', 'qdaa')"
        f" ORDER BY a.id DESC LIMIT {limite}").fetchall()
    return jsonify([dict(r) for r in rows])



# ============================================================================
# Reposição: consumo, estoque de segurança, ponto de pedido e cobertura
# ============================================================================
CONFIG_PADRAO = {"janela": 180, "prazo": 7.0, "ns": 95.0}
JANELAS = (30, 60, 90, 180, 365)


def ler_config(db):
    cfg = dict(CONFIG_PADRAO)
    for r in db.execute("SELECT chave, valor FROM config").fetchall():
        if r["chave"] in cfg:
            try:
                cfg[r["chave"]] = float(r["valor"])
            except (TypeError, ValueError):
                pass
    cfg["janela"] = int(cfg["janela"])
    cfg["prazo"] = int(cfg["prazo"])
    return cfg


def _ceil(x):
    return float(math.ceil(round(x, 6)))


def analise_reposicao(db, janela=None):
    """Para cada item ativo: consumo médio diário (d) e desvio (σ), estoque de segurança
    SS = Z · σ · √L, ponto de pedido PP = d · L + SS e cobertura em dias. O prazo de entrega (L)
    e o nível de serviço são parâmetros gerais da tela Reposição."""
    cfg = ler_config(db)
    W = int(janela or cfg["janela"])
    L = cfg["prazo"]
    ns = max(50.0, min(99.9, cfg["ns"]))
    z = NormalDist().inv_cdf(ns / 100)
    hj = date.today()
    ini = (hj - timedelta(days=W - 1)).strftime("%Y-%m-%d")
    itens = [completar_item(r) for r in db.execute(SQL_ITENS + " WHERE i.ativo = 1").fetchall()]
    primeiro = {r["item_id"]: r["d"] for r in db.execute(
        "SELECT item_id, MIN(data) AS d FROM movimentos GROUP BY item_id").fetchall()}
    diario = {}
    for r in db.execute("SELECT item_id, data, qtde FROM movimentos WHERE tipo = 'SAIDA' AND data >= ?", (ini,)).fetchall():
        dd = diario.setdefault(r["item_id"], {})
        dd[r["data"]] = dd.get(r["data"], 0.0) + abs(float(r["qtde"]))

    linhas = []
    for it in itens:
        vals = list((diario.get(it["id"]) or {}).values())
        total = sum(vals)
        pri = primeiro.get(it["id"])
        hist = (hj - date.fromisoformat(pri[:10])).days + 1 if pri else 1
        n = max(1, min(W, hist))  # itens novos: só conta os dias que existem de histórico
        media = total / n
        if n > 1:
            var = max(0.0, (sum(v * v for v in vals) - n * media * media) / (n - 1))
        else:
            var = 0.0
        desvio = math.sqrt(var)
        ss = _ceil(z * desvio * math.sqrt(L)) if L > 0 else 0.0
        pp = _ceil(media * L + ss) if L > 0 else 0.0
        l = {
            "id": it["id"], "codigo": it["codigo"], "descricao": it["descricao"], "unidade": it["unidade"],
            "categoria": it["categoria"], "saldo": it["saldo"], "estoque_maximo": it["estoque_maximo"],
            "consumo": round(total, 3), "dias_base": n,
            "consumo_dia": round(media, 4), "desvio_dia": round(desvio, 4),
            "poucos_dados": n < 30, "seguranca": ss, "ponto_pedido": pp,
        }
        l["cobertura_dias"] = round(l["saldo"] / media, 1) if media > 0 else None
        l["pedir"] = bool(L > 0 and total > 0 and l["saldo"] <= pp)
        l["qtd_sugerida"] = (_ceil(max(0.0, l["estoque_maximo"] - l["saldo"]))
                             if l["pedir"] and l["estoque_maximo"] > 0 else None)
        linhas.append(l)

    # Quem precisa de pedido primeiro; depois quem tem menos cobertura; itens sem consumo no fim.
    linhas.sort(key=lambda l: (0 if l["pedir"] else 1,
                               l["cobertura_dias"] if l["cobertura_dias"] is not None else 1e9,
                               l["descricao"]))
    return {"janela": W, "config": cfg, "z": round(z, 3),
            "pedir": len([l for l in linhas if l["pedir"]]),
            "sem_consumo": len([l for l in linhas if l["consumo"] <= 0]),
            "total_consumo": round(sum(l["consumo"] for l in linhas), 3), "itens": linhas}


@app.route("/reposicao")
def pag_reposicao():
    return render_template("reposicao.html")


@app.route("/api/reposicao")
def api_reposicao():
    db = get_db()
    j = request.args.get("janela", type=int)
    if j is not None and not (7 <= j <= 730):
        return erro("Período inválido (use de 7 a 730 dias).")
    return jsonify(analise_reposicao(db, j))


@app.route("/api/config", methods=["PUT"])
def api_config():
    db = get_db()
    data = request.get_json(silent=True) or {}
    novos = {}
    try:
        if "janela" in data:
            j = int(parse_num(data["janela"]))
            if not 7 <= j <= 730:
                return erro("O período de análise deve ficar entre 7 e 730 dias.")
            novos["janela"] = j
        if "prazo" in data:
            p = parse_num(data["prazo"])
            if not 1 <= p <= 365 or p != int(p):
                return erro("O prazo de entrega deve ser um número inteiro de dias, de 1 a 365.")
            novos["prazo"] = int(p)
    except ValueError as e:
        return erro(str(e))
    for k, v in novos.items():
        if db.execute("SELECT id FROM config WHERE chave = ?", (k,)).fetchone():
            db.execute("UPDATE config SET valor = ? WHERE chave = ?", (str(v), k))
        else:
            db.execute("INSERT INTO config (chave, valor) VALUES (?, ?)", (k, str(v)))
    if novos:
        registrar(db, "EDITAR", "config", None, None, "Alterou os parâmetros de reposição: " +
                  ", ".join(f"{k}={v:g}" for k, v in novos.items()))
    db.commit()
    return jsonify({"ok": True, "config": ler_config(db)})


@app.route("/api/reposicao.xlsx")
def api_reposicao_xlsx():
    from openpyxl import Workbook
    db = get_db()
    an = analise_reposicao(db, request.args.get("janela", type=int))
    wb = Workbook()
    ws = wb.active
    ws.title = "Reposição"
    ws.append(["Código", "Item", "Unidade", "Saldo", f"Consumo ({an['janela']} dias)", "Consumo médio/dia",
               "Desvio/dia", "Estoque de segurança", "Ponto de pedido", "Cobertura (dias)", "Situação", "Qtd. sugerida"])
    for l in an["itens"]:
        ws.append([l["codigo"], l["descricao"], l["unidade"], l["saldo"], l["consumo"],
                   l["consumo_dia"], l["desvio_dia"], l["seguranca"], l["ponto_pedido"],
                   l["cobertura_dias"], "Pedir agora" if l["pedir"] else ("Sem consumo" if l["consumo"] <= 0 else "Ok"),
                   l["qtd_sugerida"]])
    _estilo_planilha(ws, [14, 44, 9, 10, 16, 16, 12, 16, 14, 14, 14, 14])
    ws2 = wb.create_sheet("Parâmetros")
    ws2.append(["Parâmetro", "Valor"])
    ws2.append(["Prazo de entrega (dias)", an["config"]["prazo"]])
    ws2.append(["Período analisado (dias)", an["janela"]])
    _estilo_planilha(ws2, [28, 12])
    registrar(db, "EXPORTAR", "planilha", None, None, "Exportou a análise de reposição para Excel")
    db.commit()
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"reposicao_{hoje()}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ============================================================================
# Excel: exportar / modelo / importar
# ============================================================================
def _estilo_planilha(ws, larguras):
    from openpyxl.styles import Alignment, Font, PatternFill
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1A3373")
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    for i, w in enumerate(larguras, 1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w


ROT_SIT = {"ok": "Normal", "baixo": "Abaixo do mínimo", "zerado": "Zerado", "excesso": "Acima do máximo"}


@app.route("/api/exportar.xlsx")
def api_exportar():
    from openpyxl import Workbook
    db = get_db()
    wb = Workbook()
    ws = wb.active
    ws.title = "Estoque"
    ws.append(["Código", "Descrição", "Categoria", "Unidade", "Saldo", "Estoque mínimo",
               "Estoque máximo", "Situação", "Ativo"])
    for r in db.execute(SQL_ITENS + " ORDER BY i.descricao").fetchall():
        i = completar_item(r)
        ws.append([i["codigo"], i["descricao"], i["categoria"], i["unidade"], i["saldo"],
                   i["estoque_minimo"], i["estoque_maximo"], ROT_SIT[i["situacao"]], "Sim" if i["ativo"] else "Não"])
    _estilo_planilha(ws, [14, 44, 18, 9, 11, 14, 14, 18, 8])
    ws2 = wb.create_sheet("Movimentações")
    ws2.append(["Data", "Tipo", "Código", "Item", "Quantidade", "Unidade", "Observações", "Usuário"])
    for m in db.execute("SELECT m.*, i.codigo, i.descricao, i.unidade FROM movimentos m JOIN itens i ON i.id = m.item_id"
                        " ORDER BY m.data DESC, m.id DESC").fetchall():
        ws2.append([fmt_data(m["data"]), {"ENTRADA": "Entrada", "SAIDA": "Saída", "AJUSTE": "Ajuste"}[m["tipo"]],
                    m["codigo"], m["descricao"], m["qtde"], m["unidade"], m["observacoes"], m["usuario"]])
    _estilo_planilha(ws2, [12, 10, 14, 44, 12, 9, 30, 16])
    registrar(db, "EXPORTAR", "planilha", None, None, "Exportou o estoque para Excel")
    db.commit()
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name=f"estoque_{hoje()}.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


COLUNAS_MODELO = ["Código", "Descrição", "Categoria", "Unidade", "Estoque mínimo",
                  "Estoque máximo", "Saldo inicial", "Data do saldo inicial (opcional)"]
ALIAS = {
    "codigo": "codigo", "cod": "codigo", "descricao": "descricao", "item": "descricao", "nome": "descricao",
    "categoria": "categoria", "grupo": "categoria", "unidade": "unidade", "und": "unidade", "un": "unidade",
    "estoque minimo": "estoque_minimo", "minimo": "estoque_minimo",
    "estoque maximo": "estoque_maximo", "maximo": "estoque_maximo",
    "data do saldo inicial (opcional)": "data_saldo", "data do saldo inicial": "data_saldo", "data do saldo": "data_saldo", "data saldo": "data_saldo",
    "saldo inicial": "saldo_inicial", "saldo": "saldo_inicial", "quantidade": "saldo_inicial", "qtde": "saldo_inicial",
}


@app.route("/api/importar/modelo.xlsx")
def api_modelo_importacao():
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Itens"
    ws.append(COLUNAS_MODELO)
    ws.append(["PAP-A4", "Papel A4 75g (resma 500 fls)", "Material de expediente", "RESMA", 20, 100, 45, ""])
    ws.append(["CAN-AZ", "Caneta esferográfica azul", "Material de expediente", "UN", 50, 300, 120, ""])
    _estilo_planilha(ws, [14, 44, 24, 10, 15, 15, 14, 20])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="modelo_importacao_estoque.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def _ler_planilha(arq):
    nome = (arq.filename or "").lower()
    bruto = arq.read()
    if nome.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook
        ws = load_workbook(io.BytesIO(bruto), read_only=True, data_only=True).active
        return [list(r) for r in ws.iter_rows(values_only=True)]
    if nome.endswith(".csv"):
        for enc in ("utf-8-sig", "latin-1"):
            try:
                texto = bruto.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        try:
            dialeto = csv.Sniffer().sniff(texto[:4096], delimiters=";,\t")
        except csv.Error:
            dialeto = csv.excel
        return [r for r in csv.reader(io.StringIO(texto), dialeto)]
    raise ValueError("Envie um arquivo .xlsx ou .csv.")


@app.route("/api/importar", methods=["POST"])
def api_importar():
    arq = request.files.get("arquivo")
    if not arq or not arq.filename:
        return erro("Escolha um arquivo .xlsx ou .csv.")
    try:
        linhas = _ler_planilha(arq)
    except ValueError as e:
        return erro(str(e))
    except Exception:
        return erro("Não consegui ler o arquivo. Use o modelo para montar a planilha.")
    linhas = [l for l in linhas if l and any(c not in (None, "") for c in l)]
    if len(linhas) < 2:
        return erro("A planilha está vazia (precisa do cabeçalho e de ao menos um item).")
    mapa = {}
    for idx, cab in enumerate(linhas[0]):
        k = ALIAS.get(sem_acento(cab))
        if k and k not in mapa:
            mapa[k] = idx
    if "codigo" not in mapa or "descricao" not in mapa:
        return erro("Faltam as colunas “Código” e “Descrição”. Baixe o modelo para ver o formato.")
    if len(linhas) > 2001:
        return erro("Máximo de 2.000 itens por importação.")

    db = get_db()
    existentes = {sem_acento(r["codigo"]): r["id"] for r in db.execute("SELECT id, codigo FROM itens").fetchall()}
    criados = atualizados = 0
    erros = []
    try:
        for n, lin in enumerate(linhas[1:], start=2):
            def col(k):
                i = mapa.get(k)
                return lin[i] if i is not None and i < len(lin) else None
            try:
                d, msg = dados_item({k: col(k) for k in ("codigo", "descricao", "categoria", "unidade",
                                                         "estoque_minimo", "estoque_maximo")})
                if msg:
                    erros.append(f"Linha {n}: {msg}")
                    continue
                chave = sem_acento(d["codigo"])
                if chave in existentes:
                    db.execute("UPDATE itens SET descricao=?, categoria=?, unidade=?, estoque_minimo=?,"
                               " estoque_maximo=? WHERE id=?",
                               (d["descricao"], d["categoria"], d["unidade"],
                                d["estoque_minimo"], d["estoque_maximo"], existentes[chave]))
                    atualizados += 1
                    # Reimportar com saldo/data do saldo inicial corrige o saldo inicial, mas só se o item
                    # ainda não teve nenhuma outra movimentação (nada é reescrito no histórico real).
                    if col("saldo_inicial") not in (None, "") or col("data_saldo") not in (None, ""):
                        iid = existentes[chave]
                        movs = db.execute("SELECT id, tipo, qtde, data, observacoes FROM movimentos WHERE item_id = ?",
                                          (iid,)).fetchall()
                        if len(movs) == 1 and movs[0]["tipo"] == "ENTRADA" and movs[0]["observacoes"] == "Saldo inicial importado":
                            novo_saldo = parse_num(col("saldo_inicial")) if col("saldo_inicial") not in (None, "") else float(movs[0]["qtde"])
                            bruto = col("data_saldo")
                            if hasattr(bruto, "strftime"):
                                bruto = bruto.strftime("%Y-%m-%d")
                            nova_data = parse_data(str(bruto)) if bruto not in (None, "") else movs[0]["data"]
                            if novo_saldo <= EPS or nova_data > hoje():
                                erros.append(f"Linha {n}: saldo inicial deve ser maior que zero e a data não pode ser futura.")
                            else:
                                db.execute("UPDATE movimentos SET qtde = ?, data = ? WHERE id = ?",
                                           (novo_saldo, nova_data, movs[0]["id"]))
                                recalcular_item(db, iid)
                else:
                    saldo = parse_num(col("saldo_inicial"))
                    if saldo < 0:
                        erros.append(f"Linha {n}: o saldo não pode ser negativo.")
                        continue
                    bruto = col("data_saldo")
                    if hasattr(bruto, "strftime"):
                        bruto = bruto.strftime("%Y-%m-%d")
                    dt_saldo = parse_data(str(bruto) if bruto is not None else "")
                    if dt_saldo > hoje():
                        erros.append(f"Linha {n}: a data do saldo inicial não pode estar no futuro.")
                        continue
                    cur = db.execute(
                        "INSERT INTO itens (codigo, descricao, categoria, unidade, estoque_minimo,"
                        " estoque_maximo, ativo, observacoes, criado_em) VALUES (?,?,?,?,?,?,1,?,?)",
                        (d["codigo"], d["descricao"], d["categoria"], d["unidade"],
                         d["estoque_minimo"], d["estoque_maximo"], "", agora()))
                    iid = cur.lastrowid
                    existentes[chave] = iid
                    if saldo > EPS:
                        inserir_movimento(db, iid, "ENTRADA", saldo, dt_saldo, "Saldo inicial importado")
                        recalcular_item(db, iid)
                    criados += 1
            except ValueError as e:
                erros.append(f"Linha {n}: {e}")
        if criados or atualizados:
            registrar(db, "IMPORTAR", "planilha", None, None,
                      f"Importou planilha “{arq.filename}”: {criados} item(ns) novo(s), {atualizados} atualizado(s)")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "criados": criados, "atualizados": atualizados, "erros": erros[:50], "total_erros": len(erros)})


# ============================================================================
# Saídas em lote (planilha)
# ============================================================================
COLUNAS_SAIDAS = ["Código", "Quantidade", "Data", "Observações"]
ALIAS_SAIDAS = {
    "codigo": "codigo", "cod": "codigo", "item": "codigo",
    "quantidade": "qtde", "qtde": "qtde", "qtd": "qtde", "quant": "qtde",
    "data": "data", "data da saida": "data",
    "observacoes": "obs", "observacao": "obs", "obs": "obs",
}


@app.route("/api/importar/saidas/modelo.xlsx")
def api_modelo_saidas():
    from openpyxl import Workbook
    db = get_db()
    itens = db.execute("SELECT id, codigo, descricao, unidade FROM itens WHERE ativo = 1 ORDER BY codigo").fetchall()
    wb = Workbook()
    ws = wb.active
    ws.title = "Saídas"
    ws.append(COLUNAS_SAIDAS)
    exemplo = [(i["codigo"]) for i in itens[:2]] or ["PAP-A4", "CAN-AZ"]
    ws.append([exemplo[0], 5, hoje(), "Exemplo — apague esta linha"])
    ws.append([exemplo[-1], 20, hoje(), ""])
    _estilo_planilha(ws, [16, 12, 14, 40])
    ref = wb.create_sheet("Itens cadastrados")
    ref.append(["Código", "Descrição", "Unidade", "Saldo atual"])
    for i in itens:
        ref.append([i["codigo"], i["descricao"], i["unidade"], item_completo(db, i["id"])["saldo"]])
    _estilo_planilha(ref, [16, 46, 10, 14])
    ajuda = wb.create_sheet("Como preencher")
    ajuda.append(["Instruções"])
    for t in ("Preencha a aba “Saídas”: uma linha por saída. Só Código e Quantidade são obrigatórios.",
              "O Código precisa existir no estoque (veja a aba “Itens cadastrados”).",
              "Data: dd/mm/aaaa. Em branco = hoje. Não pode ser futura.",
              "As saídas são lançadas na ordem das linhas. Se o saldo não bastar, a linha é ignorada e o motivo aparece no resultado.",
              "Apague as linhas de exemplo antes de enviar."):
        ajuda.append([t])
    _estilo_planilha(ajuda, [110])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="modelo_saidas_estoque.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/api/importar/saidas", methods=["POST"])
def api_importar_saidas():
    arq = request.files.get("arquivo")
    if not arq or not arq.filename:
        return erro("Escolha um arquivo .xlsx ou .csv.")
    try:
        linhas = _ler_planilha(arq)
    except ValueError as e:
        return erro(str(e))
    except Exception:
        return erro("Não consegui ler o arquivo. Use o modelo de saídas para montar a planilha.")
    linhas = [l for l in linhas if l and any(c not in (None, "") for c in l)]
    if len(linhas) < 2:
        return erro("A planilha está vazia (precisa do cabeçalho e de ao menos uma saída).")
    mapa = {}
    for idx, cab in enumerate(linhas[0]):
        k = ALIAS_SAIDAS.get(sem_acento(cab))
        if k and k not in mapa:
            mapa[k] = idx
    if "codigo" not in mapa or "qtde" not in mapa:
        return erro("Faltam as colunas “Código” e “Quantidade”. Baixe o modelo de saídas para ver o formato.")
    if len(linhas) > 2001:
        return erro("Máximo de 2.000 saídas por importação.")

    db = get_db()
    por_codigo = {sem_acento(r["codigo"]): r["id"] for r in db.execute("SELECT id, codigo FROM itens").fetchall()}
    lancadas = 0
    erros = []
    try:
        for n, lin in enumerate(linhas[1:], start=2):
            def col(k):
                i = mapa.get(k)
                return lin[i] if i is not None and i < len(lin) else None
            try:
                cod = txt(col("codigo"), 60)
                iid = por_codigo.get(sem_acento(cod))
                if not iid:
                    erros.append(f"Linha {n}: código “{cod}” não encontrado.")
                    continue
                it = item_completo(db, iid)
                if not it["ativo"]:
                    erros.append(f"Linha {n}: {cod} está arquivado.")
                    continue
                q = parse_num(col("qtde"))
                if q <= 0:
                    erros.append(f"Linha {n}: a quantidade deve ser maior que zero.")
                    continue
                bruto = col("data")
                if hasattr(bruto, "strftime"):
                    bruto = bruto.strftime("%Y-%m-%d")
                dt = parse_data(str(bruto) if bruto is not None else "")
                if dt > hoje():
                    erros.append(f"Linha {n}: a data não pode estar no futuro.")
                    continue
                obs = txt(col("obs"), 300)
                mid = inserir_movimento(db, iid, "SAIDA", -q, dt, obs)
                try:
                    recalcular_item(db, iid)
                except SaldoNegativo:
                    db.execute("DELETE FROM movimentos WHERE id = ?", (mid,))
                    erros.append(f"Linha {n}: saldo insuficiente de {cod} para sair {fmt_qtd(q)} {it['unidade']}.")
                    continue
                registrar(db, "SAIDA", "movimento", mid, iid,
                          f"Saída de −{fmt_qtd(q)} {it['unidade']} — {nome_item(it)} (planilha)")
                lancadas += 1
            except ValueError as e:
                erros.append(f"Linha {n}: {e}")
        if lancadas:
            registrar(db, "IMPORTAR", "planilha", None, None,
                      f"Importou saídas da planilha “{arq.filename}”: {lancadas} lançada(s), {len(erros)} ignorada(s)")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "lancadas": lancadas, "erros": erros[:50], "total_erros": len(erros)})


# ============================================================================
# QDAA — mapas do dia, grades e quantidade tabelar de QR (independentes do estoque)
# ============================================================================
DOCS_DIA = [("vale", "Vale total de rações"), ("bi", "Nota para BI"), ("mapa", "Mapa de gêneros"), ("qr", "Mapa de gêneros de QR")]
CFG_QDAA = {"val_rr": "1,26", "val_qr": "0,84"}


@app.template_filter("br")
def filtro_br(v, casas=2):
    """Número no padrão brasileiro (vírgula decimal, ponto de milhar)."""
    if v is None or v == "":
        return ""
    try:
        t = f"{float(v):,.{int(casas)}f}"
    except (TypeError, ValueError):
        return str(v)
    return t.replace(",", "X").replace(".", ",").replace("X", ".")


MEALS = [("C", "Café", "cafe"), ("A", "Almoço", "almoco"), ("J", "Jantar", "jantar"), ("E", "Ceia", "ceia")]
_LEGADO = {"C": "C", "AJ": "A,J", "CAJ": "C,A,J", "QR": "A,J"}


def refeicoes_str(v):
    """'C,A,J' (ordem fixa, sem repetir). Aceita também os códigos antigos (AJ, CAJ, QR)."""
    v = _LEGADO.get(v, v) if isinstance(v, str) else ""
    letras = {x.strip() for x in str(v).replace(";", ",").split(",")}
    return ",".join(k for k, _, _ in MEALS if k in letras)


def ef_das_refeicoes(refs, tot):
    """Ef Alim a partir das refeições em que o gênero foi usado.
    Café, almoço+jantar e ceia são três ocasiões; a ração do dia se divide igualmente entre as ocasiões usadas,
    e dentro de almoço/jantar entre as refeições usadas. Reproduz a planilha: só café = C;
    almoço e jantar = (A+J)/2; café + almoço + jantar = C/2 + (A+J)/4."""
    usadas = set(refs.split(",")) if refs else set()
    n = {k: tot["refeicoes"][c]["total"] for k, _, c in MEALS}
    grupos = [g for g in (["C"], ["A", "J"], ["E"]) if any(m in usadas for m in g)]
    if not grupos:
        return 0.0
    peso = 1 / len(grupos)
    ef = 0.0
    for g in grupos:
        us = [m for m in g if m in usadas]
        ef += peso * sum(n[m] for m in us) / len(us)
    return round(ef, 4)


OUTRAS_CAMPOS = ["of", "sgt", "cb", "hto", "civis", "cafe", "almoco", "jantar", "ceia"]


def outras_om_do_dia(db, data):
    r = db.execute("SELECT * FROM qdaa_outras_om WHERE data = ?", (data,)).fetchone()
    return {c: int((r[c] if r else 0) or 0) for c in OUTRAS_CAMPOS}


def tot_com_outras(tot, o):
    """Soma o pessoal de outras OM aos totais do 3º CGEO. Mantém os próprios em tot['proprio']."""
    import copy
    t = copy.deepcopy(tot)
    t["proprio"] = copy.deepcopy(tot)
    t["outras"] = dict(o)
    comp_o = o["of"] + o["sgt"] + o["cb"] + o["hto"]
    for c in ("of", "sgt", "cb"):
        t["completas"][c] += o[c]
    t["completas"]["hto"] = o["hto"]
    t["completas"]["total"] = tot["completas"]["total"] + comp_o
    for r, _ in REFEICOES:
        t["refeicoes"][r]["total"] = tot["refeicoes"][r]["total"] + comp_o + o[r]
        t["refeicoes"][r]["outras"] = comp_o + o[r]
    return t


def dia_qdaa(db, data):
    """Tudo o que os quatro documentos do dia precisam."""
    d, existe = arr_do_dia(db, data)
    outras = outras_om_do_dia(db, data)
    tot = tot_com_outras(arr_totais(d), outras)
    marc = {r["genero_id"]: r for r in db.execute("SELECT * FROM qdaa_dia WHERE data = ?", (data,)).fetchall()}
    gen = []
    for g in db.execute("SELECT * FROM qdaa_generos WHERE ativo = 1 ORDER BY tipo, ordem, id").fetchall():
        g = dict(g)
        m = marc.get(g["id"])
        g["refeicoes_padrao"] = refeicoes_str(g["regra"])
        ov_ref = refeicoes_str(m["refeicoes"]) if m and m["refeicoes"] else ""
        g["refeicoes"] = ov_ref or g["refeicoes_padrao"]
        ov = m["ef_alim"] if m else None
        g["ef_calc"] = ef_das_refeicoes(g["refeicoes"], tot)
        g["ef_alim"] = ov if ov is not None else g["ef_calc"]
        g["ef_editado"] = ov is not None
        g["qnt_cal"] = round((g["per_capita"] or 0) * g["ef_alim"], 4)
        g["fornecido"] = m["fornecido"] if m else None
        gen.append(g)
    return {"data": data, "ext": data_extenso(data), "semana": DIAS_SEMANA[date.fromisoformat(data).weekday()],
            "existe": existe, "arr": d, "tot": tot,
            "subs": [g for g in gen if g["tipo"] == "SUBS"], "qr": [g for g in gen if g["tipo"] == "QR"]}


def cfg_qdaa(db):
    cfg = dict(CFG_QDAA)
    for r in db.execute("SELECT chave, valor FROM config").fetchall():
        if r["chave"] in cfg and r["valor"]:
            cfg[r["chave"]] = r["valor"]
    return cfg


@app.route("/qdaa")
def pag_qdaa():
    linhas = get_db().execute("SELECT * FROM qr_tabelar ORDER BY id").fetchall()
    return render_template("qdaa.html", meals=MEALS, docs=DOCS_DIA, docs_estoque=DOCS_ESTOQUE, linhas=linhas)


@app.route("/api/qdaa/dia")
def api_qdaa_dia():
    try:
        data = valida_dia(request.args.get("data") or hoje())
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    r = dia_qdaa(db, data)
    ant = db.execute("SELECT DISTINCT data FROM qdaa_dia WHERE data < ? ORDER BY data DESC LIMIT 1", (data,)).fetchone()
    r["anterior"] = ant["data"] if ant else None
    return jsonify({"ok": True, **r})


@app.route("/api/qdaa/outras", methods=["PUT"])
def api_qdaa_outras():
    body = request.get_json(silent=True) or {}
    try:
        data = valida_dia(body.get("data"))
        vals = [max(0, min(int(parse_num(body.get(c)) if body.get(c) not in (None, "") else 0), 100000)) for c in OUTRAS_CAMPOS]
    except (ValueError, TypeError):
        return erro("Há um número inválido.")
    db = get_db()
    try:
        db.execute("DELETE FROM qdaa_outras_om WHERE data = ?", (data,))
        if any(vals):
            db.execute(f"INSERT INTO qdaa_outras_om (data, {', '.join(OUTRAS_CAMPOS)}) VALUES (?{', ?' * len(OUTRAS_CAMPOS)})", (data, *vals))
        registrar_arr(db, "EDITAR", "qdaa", None, None, f"Outras OM e civis de {data_extenso(data)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, **dia_qdaa(db, data)})


@app.route("/api/qdaa/dia", methods=["PUT"])
def api_qdaa_dia_salvar():
    body = request.get_json(silent=True) or {}
    try:
        data = valida_dia(body.get("data"))
    except ValueError as e:
        return erro(str(e))
    itens = body.get("itens")
    if not isinstance(itens, list) or len(itens) > 500:
        return erro("Lista de itens inválida.")
    db = get_db()
    padrao = {r["id"]: refeicoes_str(r["regra"]) for r in db.execute("SELECT id, regra FROM qdaa_generos").fetchall()}
    ids = set(padrao)
    novos = []
    for it in itens:
        try:
            gid = int(it.get("id"))
            forn = it.get("fornecido")
            ef = it.get("ef_alim")
            refs = refeicoes_str(it.get("refeicoes")) if it.get("refeicoes") else None
            forn = None if forn in (None, "") else parse_num(forn)
            ef = None if ef in (None, "") else parse_num(ef)
        except (ValueError, TypeError, AttributeError):
            return erro("Há um número inválido na lista.")
        if gid not in ids:
            continue
        if (forn is not None and (forn < 0 or forn > 1e7)) or (ef is not None and (ef < 0 or ef > 1e6)):
            return erro("Quantidade fora do limite.")
        novos.append((gid, forn, ef, refs))
    try:
        db.execute("DELETE FROM qdaa_dia WHERE data = ?", (data,))
        n = 0
        for gid, forn, ef, refs in novos:
            if refs == padrao[gid]:
                refs = None  # igual ao padrão do gênero: não precisa guardar
            if forn is None and ef is None and refs is None:
                continue
            db.execute("INSERT INTO qdaa_dia (data, genero_id, fornecido, ef_alim, refeicoes) VALUES (?, ?, ?, ?, ?)",
                       (data, gid, forn, ef, refs))
            n += 1
        registrar_arr(db, "EDITAR", "qdaa", None, None, f"Mapas de gêneros de {data_extenso(data)}: {n} gênero(s) fornecido(s)")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "gravados": n})


def _gen_corpo(body, parcial=False):
    nome = txt(body.get("nome"), 80)
    if not parcial and not nome:
        raise ValueError("Informe o nome do gênero.")
    out = {}
    if "nome" in body:
        if not nome:
            raise ValueError("Informe o nome do gênero.")
        out["nome"] = nome
    if "per_capita" in body:
        try:
            pc = parse_num(body.get("per_capita")) if body.get("per_capita") not in (None, "") else 0.0
        except ValueError:
            raise ValueError("Per capita inválido.")
        if pc < 0 or pc > 100:
            raise ValueError("Per capita fora do limite.")
        out["per_capita"] = pc
    if "unidade" in body:
        out["unidade"] = txt(body.get("unidade"), 8) or "kg"
    if "regra" in body or "refeicoes" in body:
        r = refeicoes_str(body.get("refeicoes", body.get("regra")))
        if not r:
            raise ValueError("Marque ao menos uma refeição em que o gênero é usado.")
        out["regra"] = r
    return out


@app.route("/api/qdaa/generos", methods=["POST"])
def api_qdaa_genero_novo():
    body = request.get_json(silent=True) or {}
    tipo = "QR" if body.get("tipo") == "QR" else "SUBS"
    try:
        c = _gen_corpo(body)
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    prox = db.execute("SELECT COALESCE(MAX(ordem), 0) AS m FROM qdaa_generos WHERE tipo = ?", (tipo,)).fetchone()["m"] + 1
    regra = c.get("regra", "A,J")
    db.execute("INSERT INTO qdaa_generos (tipo, nome, per_capita, unidade, regra, ordem) VALUES (?, ?, ?, ?, ?, ?)",
               (tipo, c["nome"], c.get("per_capita", 0.0), c.get("unidade", "kg"), regra, prox))
    registrar_arr(db, "CRIAR", "qdaa", None, None, f"Gênero {c['nome']} ({'QR' if tipo == 'QR' else 'subsistência'})")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/generos/<int:gid>", methods=["PUT", "DELETE"])
def api_qdaa_genero(gid):
    db = get_db()
    g = db.execute("SELECT * FROM qdaa_generos WHERE id = ?", (gid,)).fetchone()
    if not g:
        return erro("Gênero não encontrado.")
    if request.method == "DELETE":
        db.execute("UPDATE qdaa_generos SET ativo = 0 WHERE id = ?", (gid,))
        registrar_arr(db, "EXCLUIR", "qdaa", gid, None, f"Gênero {g['nome']} retirado da lista")
        db.commit()
        return jsonify({"ok": True})
    try:
        c = _gen_corpo(request.get_json(silent=True) or {}, parcial=True)
    except ValueError as e:
        return erro(str(e))
    if c:
        db.execute("UPDATE qdaa_generos SET " + ", ".join(f"{k} = ?" for k in c) + " WHERE id = ?", list(c.values()) + [gid])
        registrar_arr(db, "EDITAR", "qdaa", gid, None, f"Gênero {g['nome']}: " + ", ".join(f"{k} = {v}" for k, v in c.items()))
        db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/config", methods=["GET", "PUT"])
def api_qdaa_config():
    db = get_db()
    if request.method == "PUT":
        body = request.get_json(silent=True) or {}
        for k in CFG_QDAA:
            if k in body:
                try:
                    v = parse_num(body[k])
                except ValueError:
                    return erro("Valor unitário inválido.")
                if v < 0 or v > 10000:
                    return erro("Valor unitário fora do limite.")
                txt_v = f"{v:.2f}".replace(".", ",")
                if db.execute("SELECT id FROM config WHERE chave = ?", (k,)).fetchone():
                    db.execute("UPDATE config SET valor = ? WHERE chave = ?", (txt_v, k))
                else:
                    db.execute("INSERT INTO config (chave, valor) VALUES (?, ?)", (k, txt_v))
        db.commit()
    return jsonify({"ok": True, "config": cfg_qdaa(db)})


def _dias_do_relatorio(db):
    """?data=AAAA-MM-DD (um dia) ou ?mes=AAAA-MM (todos os dias com arranchamento)."""
    if request.args.get("mes"):
        mes = request.args["mes"]
        if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes):
            raise ValueError("Mês inválido.")
        return [r["data"] for r in db.execute(
            "SELECT data FROM arranchamento WHERE data >= ? AND data <= ? ORDER BY data", (mes + "-01", mes + "-31")).fetchall()], mes
    return [valida_dia(request.args.get("data") or hoje())], None


@app.route("/qdaa/dia")
def qdaa_relatorio_dia():
    db = get_db()
    try:
        datas, mes = _dias_do_relatorio(db)
    except ValueError as e:
        return str(e), 400
    pedidos = [x for x in (request.args.get("docs") or "vale,bi,mapa,qr").split(",") if x in dict(DOCS_DIA)]
    dias = [dia_qdaa(db, d) for d in datas]
    return render_template("qdaa_dia.html", dias=dias, docs=pedidos, mes=mes, sig=ler_assinaturas(db),
                           refeicoes=REFEICOES, categorias=CATEGORIAS, emitido=data_extenso(hoje()), gerado=_gerado())


def _gerado():
    a = agora()
    return f"{a[8:10]}/{a[5:7]}/{a[:4]} {a[11:16]}"


@app.route("/qdaa/grades")
def qdaa_grades():
    mes = request.args.get("mes") or hoje()[:7]
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes):
        return "Mês inválido.", 400
    db = get_db()
    rel = arr_mes(db, mes)
    cfg = cfg_qdaa(db)
    val = {k: parse_num(cfg[k]) for k in ("val_rr", "val_qr")}
    soma = {"of": 0, "sgt": 0, "cb": 0}
    for d in rel["dias"]:
        if d["preenchido"]:
            for c in soma:
                soma[c] += d["completas"][c]
    n_rr, n_qr = soma["of"] + soma["sgt"], soma["cb"]
    metade = 16  # a planilha soma "de 01 a 16" e "de 17 a 31"
    s1 = {r: sum(d["refeicoes"][r]["total"] for d in rel["dias"][:metade] if d["preenchido"]) for r in ("cafe", "almoco", "jantar", "ceia")}
    s2 = {r: sum(d["refeicoes"][r]["total"] for d in rel["dias"][metade:] if d["preenchido"]) for r in ("cafe", "almoco", "jantar", "ceia")}
    return render_template("qdaa_grades.html", rel=rel, soma=soma, n_rr=n_rr, n_qr=n_qr, val=val,
                           v_rr=n_rr * val["val_rr"], v_qr=n_qr * val["val_qr"], s1=s1, s2=s2, metade=metade,
                           sig=ler_assinaturas(db), emitido=data_extenso(hoje()), gerado=_gerado())


@app.route("/qdaa/qr-tabelar")
def qdaa_qr_tabelar():
    db = get_db()
    linhas = db.execute("SELECT * FROM qr_tabelar ORDER BY id").fetchall()
    return render_template("qdaa_tabelar.html", linhas=linhas, gerado=_gerado())


# ----------------------------------------------------------------------------
# QDAA — estoque do mês: saldo anterior, guias de fornecimento, fichas, controle, QDAA e resumo
# ----------------------------------------------------------------------------
DOCS_ESTOQUE = [("inicio", "Início – mês anterior"), ("guias", "Guias de fornecimento"), ("ficha", "Fichas de estoque"),
                ("controle", "Controle de estoque"), ("qdaa", "QDAA"), ("resumo", "Resumo do QDAA")]
OM_PADRAO = {"conta_contabil": "11.311.01.07", "conta_corrente": "07 - Gênero de Alimentação",
             "efetivo": "", "cap_secos": "", "disp_secos": "", "cap_frigo": "", "disp_frigo": "",
             "ap1_om": "", "ap1_ef": "", "ap1_dias": "", "ap2_om": "", "ap2_ef": "", "ap2_dias": "", "ap3_om": "", "ap3_ef": "", "ap3_dias": ""}


def mes_ok(mes):
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes or ""):
        raise ValueError("Mês inválido.")
    return mes


def datas_do_mes(mes):
    ano, m = int(mes[:4]), int(mes[5:7])
    fim = date(ano + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    return [date(ano, m, n).isoformat() for n in range(1, fim.day + 1)]


def mes_anterior(mes):
    ano, m = int(mes[:4]), int(mes[5:7])
    return f"{ano - (m == 1):04d}-{(m - 2) % 12 + 1:02d}"


def rotulo_mes(mes):
    return f"{MESES[int(mes[5:7]) - 1]} de {mes[:4]}"


def om_cfg(db):
    cfg = dict(OM_PADRAO)
    r = db.execute("SELECT valor FROM config WHERE chave = 'qdaa_om'").fetchone()
    if r and r["valor"]:
        try:
            cfg.update({k: str(v) for k, v in json.loads(r["valor"]).items() if k in OM_PADRAO})
        except ValueError:
            pass
    return cfg


def fichas_mes(db, mes):
    """Ficha de cada produto no mês: saldo anterior + entradas (guias) − saídas (mapas do dia) − outras saídas."""
    datas = datas_do_mes(mes)
    ini, fim = datas[0], datas[-1]
    grupos = {g["nome"]: dict(g) for g in db.execute("SELECT * FROM qdaa_grupos ORDER BY ordem, id").fetchall()}
    gens = [dict(g) for g in db.execute("SELECT * FROM qdaa_generos WHERE tipo = 'SUBS' AND ativo = 1 ORDER BY ordem, id").fetchall()]
    saldo = {r["genero_id"]: r["saldo"] or 0 for r in db.execute("SELECT * FROM qdaa_saldo WHERE mes = ?", (mes,)).fetchall()}
    ent, docs = {}, {}
    for r in db.execute(
            "SELECT g.data, g.nr, i.genero_id, i.qtd FROM qdaa_guia_itens i JOIN qdaa_guias g ON g.id = i.guia_id "
            "WHERE g.data >= ? AND g.data <= ? ORDER BY g.data, g.id", (ini, fim)).fetchall():
        k = (r["genero_id"], r["data"])
        ent[k] = ent.get(k, 0) + (r["qtd"] or 0)
        docs.setdefault(k, []).append(f"GF {r['nr']}")
    sai = {(r["genero_id"], r["data"]): r["fornecido"] or 0 for r in db.execute(
        "SELECT genero_id, data, fornecido FROM qdaa_dia WHERE data >= ? AND data <= ? AND fornecido IS NOT NULL", (ini, fim)).fetchall()}
    outs = {}
    for r in db.execute("SELECT genero_id, data, qtd FROM qdaa_outros WHERE data >= ? AND data <= ?", (ini, fim)).fetchall():
        outs[(r["genero_id"], r["data"])] = outs.get((r["genero_id"], r["data"]), 0) + (r["qtd"] or 0)
    fichas = []
    for n, g in enumerate(gens, 1):
        ex = saldo.get(g["id"], 0.0)
        linhas, te, ts, to, dias_cons = [], 0.0, 0.0, 0.0, 0
        for d in datas:
            e, sv, o = ent.get((g["id"], d), 0.0), sai.get((g["id"], d), 0.0), outs.get((g["id"], d), 0.0)
            ex = round(ex + e - sv - o, 4)
            te += e; ts += sv; to += o
            dias_cons += 1 if sv else 0
            linhas.append({"data": d, "dia": int(d[8:]), "ent": e, "sai": sv, "out": o, "exis": ex,
                           "doc": ", ".join(docs.get((g["id"], d), []))})
        gr = grupos.get(g["grupo"]) or {"nome": g["grupo"] or "Outros", "secao": "SECOS", "fc": 0, "ordem": 99}
        fichas.append({"num": n, "g": g, "grupo": gr, "saldo_ant": saldo.get(g["id"], 0.0), "linhas": linhas,
                       "recebido": round(te, 4), "consumo": round(ts, 4), "outros": round(to, 4), "final": ex,
                       "dias_cons": dias_cons})
    return {"mes": mes, "rotulo": rotulo_mes(mes), "datas": datas, "fichas": fichas, "grupos": list(grupos.values())}


def suprido_ate(fs, fim_mes):
    """Estimativa: último dia do mês + (quantidade atual ÷ consumo médio por dia de consumo)."""
    atual, cons, dias = sum(f["final"] for f in fs), sum(f["consumo"] + f["outros"] for f in fs), max((f["dias_cons"] for f in fs), default=0)
    if atual <= 0 or cons <= 0 or dias <= 0:
        return None
    return (date.fromisoformat(fim_mes) + timedelta(days=int(atual / (cons / dias)))).isoformat()


def qdaa_consolidado(db, mes):
    fm = fichas_mes(db, mes)
    arr = arr_mes(db, mes)
    grupos = []
    for gr in fm["grupos"]:
        fs = [f for f in fm["fichas"] if f["grupo"]["nome"] == gr["nome"]]
        if not fs:
            continue
        atual = sum(f["final"] for f in fs)
        fc = gr["fc"] or 0
        grupos.append({"nome": gr["nome"], "secao": gr["secao"], "fc": fc, "fichas": fs,
                       "ant": sum(f["saldo_ant"] for f in fs), "rec": sum(f["recebido"] for f in fs),
                       "cons": sum(f["consumo"] + f["outros"] for f in fs), "atual": atual,
                       "ate": suprido_ate(fs, fm["datas"][-1]),
                       "pct": (1 - atual / fc) * 100 if fc else None})
    info = {}
    for gi in guias_do_mes(db, fm["datas"]):
        for it in gi["itens"]:
            x = info.setdefault(it["genero_id"], {"nrs": [], "lote": "", "validade": ""})
            if gi["nr"] not in x["nrs"]:
                x["nrs"].append(gi["nr"])
            x["lote"] = it.get("lote") or x["lote"]
            x["validade"] = it.get("validade") or x["validade"]
    for f in fm["fichas"]:
        x = info.get(f["g"]["id"])
        f["gf"] = {"nr": " / ".join(x["nrs"]), "lote": x["lote"], "validade": x["validade"]} if x else {"nr": "", "lote": "", "validade": ""}
    return {**fm, "grupos_q": grupos, "etapas": {r: arr["soma"][r]["total"] for r in ("cafe", "almoco", "jantar", "ceia")}}


def guias_do_mes(db, datas):
    out = []
    for g in db.execute("SELECT * FROM qdaa_guias WHERE data >= ? AND data <= ? ORDER BY data, id", (datas[0], datas[-1])).fetchall():
        its = db.execute("SELECT i.*, n.nome, n.unidade FROM qdaa_guia_itens i JOIN qdaa_generos n ON n.id = i.genero_id WHERE i.guia_id = ? ORDER BY i.id", (g["id"],)).fetchall()
        out.append({**dict(g), "itens": [dict(x) for x in its]})
    return out


@app.route("/api/qdaa/estoque")
def api_qdaa_estoque():
    try:
        mes = mes_ok(request.args.get("mes") or hoje()[:7])
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    fm = fichas_mes(db, mes)
    itens = [{"id": f["g"]["id"], "nome": f["g"]["nome"], "unidade": f["g"]["unidade"], "grupo": f["g"]["grupo"],
              "saldo_ant": f["saldo_ant"], "recebido": f["recebido"], "consumo": f["consumo"], "outros": f["outros"],
              "existente": f["final"]} for f in fm["fichas"]]
    outros = [dict(r) for r in db.execute(
        "SELECT o.*, n.nome, n.unidade FROM qdaa_outros o JOIN qdaa_generos n ON n.id = o.genero_id WHERE o.data >= ? AND o.data <= ? ORDER BY o.data, o.id",
        (fm["datas"][0], fm["datas"][-1])).fetchall()]
    return jsonify({"ok": True, "mes": mes, "rotulo": fm["rotulo"], "itens": itens, "guias": guias_do_mes(db, fm["datas"]),
                    "outros": outros, "om": om_cfg(db), "grupos": fm["grupos"]})


def _upsert_saldo(db, mes, gid, v):
    if db.execute("SELECT id FROM qdaa_saldo WHERE mes = ? AND genero_id = ?", (mes, gid)).fetchone():
        db.execute("UPDATE qdaa_saldo SET saldo = ? WHERE mes = ? AND genero_id = ?", (v, mes, gid))
    else:
        db.execute("INSERT INTO qdaa_saldo (mes, genero_id, saldo) VALUES (?, ?, ?)", (mes, gid, v))


@app.route("/api/qdaa/saldo", methods=["PUT"])
def api_qdaa_saldo():
    body = request.get_json(silent=True) or {}
    try:
        mes = mes_ok(body.get("mes"))
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    ids = {r["id"] for r in db.execute("SELECT id FROM qdaa_generos").fetchall()}
    try:
        for it in body.get("itens") or []:
            gid = int(it.get("id"))
            v = parse_num(it.get("saldo"))
            if gid not in ids:
                continue
            if abs(v) > 1e7:
                db.rollback()
                return erro("Saldo fora do limite.")
            _upsert_saldo(db, mes, gid, v)
        registrar_arr(db, "EDITAR", "qdaa", None, None, f"Saldo do mês anterior para {rotulo_mes(mes)}")
        db.commit()
    except (ValueError, TypeError):
        db.rollback()
        return erro("Há um saldo inválido.")
    return jsonify({"ok": True})


@app.route("/api/qdaa/saldo/trazer", methods=["POST"])
def api_qdaa_saldo_trazer():
    body = request.get_json(silent=True) or {}
    try:
        mes = mes_ok(body.get("mes"))
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    for f in fichas_mes(db, mes_anterior(mes))["fichas"]:
        _upsert_saldo(db, mes, f["g"]["id"], round(f["final"], 4))
    registrar_arr(db, "EDITAR", "qdaa", None, None, f"Saldo de {rotulo_mes(mes)} trazido do fim de {rotulo_mes(mes_anterior(mes))}")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/guias", methods=["POST"])
def api_qdaa_guia_nova():
    body = request.get_json(silent=True) or {}
    try:
        data = valida_dia(body.get("data"))
    except ValueError as e:
        return erro(str(e))
    nr = txt(body.get("nr"), 40)
    if not nr:
        return erro("Informe o número da guia de fornecimento.")
    db = get_db()
    ids = {r["id"] for r in db.execute("SELECT id FROM qdaa_generos WHERE tipo = 'SUBS'").fetchall()}
    itens = []
    for it in body.get("itens") or []:
        try:
            gid, q = int(it.get("genero_id")), parse_num(it.get("qtd"))
        except (ValueError, TypeError):
            return erro("Há uma quantidade inválida.")
        if gid not in ids or q <= 0:
            continue
        if q > 1e7:
            return erro("Quantidade fora do limite.")
        val = txt(it.get("validade"), 10)
        if val:
            try:
                val = valida_dia(val)
            except ValueError:
                return erro("Data de validade inválida.")
        itens.append((gid, q, txt(it.get("lote"), 40), val))
    if not itens:
        return erro("Inclua ao menos um item com quantidade.")
    try:
        cur = db.execute("INSERT INTO qdaa_guias (nr, data, observacoes, usuario, criado_em) VALUES (?, ?, ?, ?, ?)",
                         (nr, data, txt(body.get("observacoes"), 200), usuario_atual(), agora()))
        gid_guia = cur.lastrowid
        for gid, q, lote, val in itens:
            db.execute("INSERT INTO qdaa_guia_itens (guia_id, genero_id, qtd, lote, validade) VALUES (?, ?, ?, ?, ?)", (gid_guia, gid, q, lote, val))
        registrar_arr(db, "CRIAR", "qdaa", gid_guia, None, f"Guia de fornecimento {nr} de {data_extenso(data)}: {len(itens)} item(ns)")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True})


@app.route("/api/qdaa/guias/<int:gid>", methods=["DELETE"])
def api_qdaa_guia_excluir(gid):
    db = get_db()
    g = db.execute("SELECT * FROM qdaa_guias WHERE id = ?", (gid,)).fetchone()
    if not g:
        return erro("Guia não encontrada.")
    db.execute("DELETE FROM qdaa_guia_itens WHERE guia_id = ?", (gid,))
    db.execute("DELETE FROM qdaa_guias WHERE id = ?", (gid,))
    registrar_arr(db, "EXCLUIR", "qdaa", gid, None, f"Guia de fornecimento {g['nr']} de {data_extenso(g['data'])}")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/outros", methods=["POST"])
def api_qdaa_outro_novo():
    body = request.get_json(silent=True) or {}
    try:
        data = valida_dia(body.get("data"))
        gid, q = int(body.get("genero_id")), parse_num(body.get("qtd"))
    except (ValueError, TypeError):
        return erro("Confira a data, o gênero e a quantidade.")
    if q <= 0 or q > 1e7:
        return erro("Informe uma quantidade maior que zero.")
    db = get_db()
    g = db.execute("SELECT nome FROM qdaa_generos WHERE id = ? AND tipo = 'SUBS'", (gid,)).fetchone()
    if not g:
        return erro("Gênero não encontrado.")
    db.execute("INSERT INTO qdaa_outros (data, genero_id, qtd, observacoes, usuario) VALUES (?, ?, ?, ?, ?)",
               (data, gid, q, txt(body.get("observacoes"), 200), usuario_atual()))
    registrar_arr(db, "CRIAR", "qdaa", None, None, f"Outra saída de {g['nome']} em {data_extenso(data)}: {q}")
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/outros/<int:oid>", methods=["DELETE"])
def api_qdaa_outro_excluir(oid):
    db = get_db()
    db.execute("DELETE FROM qdaa_outros WHERE id = ?", (oid,))
    db.commit()
    return jsonify({"ok": True})


@app.route("/api/qdaa/om", methods=["PUT"])
def api_qdaa_om():
    body = request.get_json(silent=True) or {}
    db = get_db()
    cfg = om_cfg(db)
    for k in OM_PADRAO:
        if k in body:
            cfg[k] = txt(body[k], 80)
    valor = json.dumps(cfg, ensure_ascii=False)
    if db.execute("SELECT id FROM config WHERE chave = 'qdaa_om'").fetchone():
        db.execute("UPDATE config SET valor = ? WHERE chave = 'qdaa_om'", (valor,))
    else:
        db.execute("INSERT INTO config (chave, valor) VALUES ('qdaa_om', ?)", (valor,))
    db.commit()
    return jsonify({"ok": True, "om": cfg})


@app.route("/api/qdaa/grupos/<int:gid>", methods=["PUT"])
def api_qdaa_grupo(gid):
    body = request.get_json(silent=True) or {}
    try:
        fc = parse_num(body.get("fc"))
    except ValueError:
        return erro("Fator de consumo inválido.")
    if fc < 0 or fc > 1e8:
        return erro("Fator de consumo fora do limite.")
    db = get_db()
    db.execute("UPDATE qdaa_grupos SET fc = ? WHERE id = ?", (fc, gid))
    db.commit()
    return jsonify({"ok": True})


@app.route("/qdaa/estoque")
def qdaa_estoque_rel():
    try:
        mes = mes_ok(request.args.get("mes") or hoje()[:7])
    except ValueError as e:
        return str(e), 400
    pedidos = [x for x in (request.args.get("docs") or "ficha").split(",") if x in dict(DOCS_ESTOQUE)]
    db = get_db()
    q = qdaa_consolidado(db, mes)
    if request.args.get("genero", "").isdigit():
        q["fichas"] = [f for f in q["fichas"] if f["g"]["id"] == int(request.args["genero"])]
    return render_template("qdaa_estoque.html", q=q, docs=pedidos, guias=guias_do_mes(db, q["datas"]), om=om_cfg(db),
                           sig=ler_assinaturas(db), emitido=data_extenso(hoje()), gerado=_gerado(), consolidado=data_extenso(hoje()))



# ============================================================================
# Cardápio semanal (cadastro e impressão)
# ============================================================================
# (refeição, [(categoria, nº de linhas, chave)])
CARDAPIO_ESTRUTURA = [
    ("CAFÉ DA MANHÃ", "cafe", [("Café", 1, "cafe"), ("Laticínios", 1, "laticinios"), ("Panificados", 1, "paes"),
                               ("Raízes", 1, "raizes"), ("Complemento", 1, "compl"), ("Frios", 1, "frios"), ("Frutas", 1, "frutas")]),
    ("ALMOÇO / JANTAR", "aj", [("Prato base", 3, "base"), ("Proteína", 2, "proteina"), ("Guarnição", 2, "guarnicao"),
                               ("Salada", 2, "salada"), ("Sobremesa", 1, "sobremesa"), ("Complemento", 2, "compl"), ("Suco", 1, "suco")]),
    ("CEIA", "ceia", [("Café", 1, "cafe"), ("Prato principal", 1, "principal"), ("Complemento", 3, "compl"), ("Suco", 1, "suco")]),
]
CARDAPIO_PADRAO = {"cafe.cafe.1": "Café", "ceia.cafe.1": "Café"}
CARDAPIO_OBS = "NA FALTA DE ALGUM PRODUTO, ESTE CARDÁPIO PODERÁ SOFRER ALTERAÇÕES."


def segunda_da_semana(data):
    d = date.fromisoformat(valida_dia(data))
    return (d - timedelta(days=d.weekday())).isoformat()


def slots_cardapio():
    return [f"{ref}.{cat}.{i}" for _, ref, cats in CARDAPIO_ESTRUTURA for _, n, cat in cats for i in range(1, n + 1)]


def cardapio_semana(db, segunda):
    ini = date.fromisoformat(segunda)
    datas = [(ini + timedelta(days=i)).isoformat() for i in range(7)]
    vals = {}
    for r in db.execute("SELECT data, slot, valor FROM cardapio WHERE data >= ? AND data <= ?", (datas[0], datas[-1])).fetchall():
        vals[(r["data"], r["slot"])] = r["valor"] or ""
    dias = [{"data": d, "dia": d[8:10] + "/" + d[5:7], "semana": DIAS_SEMANA[date.fromisoformat(d).weekday()].capitalize(),
             "valores": {sl: vals.get((d, sl), "") for sl in slots_cardapio()}} for d in datas]
    return {"segunda": segunda, "dias": dias, "preenchida": bool(vals)}


@app.route("/cardapio")
def pag_cardapio():
    return render_template("cardapio.html", estrutura=CARDAPIO_ESTRUTURA)


@app.route("/api/cardapio")
def api_cardapio():
    try:
        seg = segunda_da_semana(request.args.get("data") or hoje())
    except ValueError as e:
        return erro(str(e))
    return jsonify({"ok": True, **cardapio_semana(get_db(), seg)})


@app.route("/api/cardapio", methods=["PUT"])
def api_cardapio_salvar():
    body = request.get_json(silent=True) or {}
    try:
        seg = segunda_da_semana(body.get("data"))
    except ValueError as e:
        return erro(str(e))
    dias = body.get("dias")
    validos = set(slots_cardapio())
    datas = {(date.fromisoformat(seg) + timedelta(days=i)).isoformat() for i in range(7)}
    if not isinstance(dias, dict):
        return erro("Dados inválidos.")
    db = get_db()
    try:
        db.execute("DELETE FROM cardapio WHERE data >= ? AND data <= ?", (min(datas), max(datas)))
        for d, vs in dias.items():
            if d not in datas or not isinstance(vs, dict):
                continue
            for sl, v in vs.items():
                v = txt(v)[:120] if v is not None else ""
                if sl in validos and v:
                    db.execute("INSERT INTO cardapio (data, slot, valor) VALUES (?, ?, ?)", (d, sl, v))
        registrar_arr(db, "EDITAR", "cardapio", None, None, f"Cardápio da semana de {data_extenso(seg)}")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, **cardapio_semana(db, seg)})


@app.route("/cardapio/imprimir")
def cardapio_imprimir():
    db = get_db()
    try:
        if request.args.get("mes"):
            mes = mes_ok(request.args["mes"])
            primeiro = date.fromisoformat(mes + "-01")
            ult = (primeiro.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            segs, d = [], date.fromisoformat(segunda_da_semana(primeiro.isoformat()))
            while d <= ult:
                segs.append(d.isoformat()); d += timedelta(days=7)
        else:
            segs = [segunda_da_semana(request.args.get("data") or hoje())]
    except ValueError as e:
        return str(e), 400
    semanas = [cardapio_semana(db, sg) for sg in segs]
    if request.args.get("mes"):
        semanas = [w for w in semanas if w["preenchida"]] or semanas[:1]
    return render_template("cardapio_imprimir.html", estrutura=CARDAPIO_ESTRUTURA, semanas=semanas, obs=CARDAPIO_OBS,
                           sig=ler_assinaturas(db), gerado=_gerado(),
                           voltar="/cardapio?data=" + semanas[0]["segunda"])



# ----------------------------------------------------------------------------
# Mapas de gêneros a partir do cardápio
# ----------------------------------------------------------------------------
# palavra no cardápio -> nome do gênero (comparação sem acento e sem maiúsculas; vale o 1º que casar)
CARD_REGRAS = [
    ("filé de peito", "Filé de peito"), ("file de peito", "Filé de peito"), ("peito", "Peito de Frango"),
    ("sobrecoxa", "Sobrecoxa / Coxa da asa"), ("coxa", "Sobrecoxa / Coxa da asa"),
    ("contra", "Contra Filé"), ("alcatra", "Alcatra"), ("maminha", "Maminha"), ("patinho", "Patinho"),
    ("coxão duro", "Coxão Duro"), ("coxao duro", "Coxão Duro"), ("coxão mole", "Coxão Mole"), ("coxao mole", "Coxão Mole"),
    ("acém", "Acém"), ("acem", "Acém"), ("paleta", "Paleta"), ("lagarto", "Lagarto"),
    ("pernil", "Carne suína (pernil / lombo)"), ("lombo", "Carne suína (pernil / lombo)"), ("bisteca", "Bisteca suína"),
    ("pargo", "Peixe pargo"), ("tilápia", "Filé de Tilápia"), ("tilapia", "Filé de Tilápia"), ("guaiub", "Peixe guiaubo"), ("guiaub", "Peixe guiaubo"),
    ("feijão preto", "Feijão Preto"), ("feijao preto", "Feijão Preto"), ("preto", "Feijão Preto"),
    ("feijão", "Feijão Cores"), ("feijao", "Feijão Cores"),
    ("espaguete", "Macarrão espaguete"), ("penne", "Macarrão Penne"), ("parafuso", "Macarrão parafuso"), ("talharim", "Macarrão Talharim"),
    ("macarrão", "Macarrão espaguete"), ("macarrao", "Macarrão espaguete"),
    ("arroz", "Arroz"), ("margarina", "Margarina vegetal"), ("leite em pó", "Leite em pó"), ("leite em po", "Leite em pó"),
    ("mortadela", "MORTADELA"), ("ovo", "OVOS DE GALINHA"), ("mussarela", "QUEIJO MUSSARELA"), ("queijo", "QUEIJO MUSSARELA"),
    ("requeijão", "REQUEIJÃO CREMOSO"), ("requeijao", "REQUEIJÃO CREMOSO"), ("apresuntado", "APRESUNTADO"),
    ("linguiça", "LINGUIÇA CALABRESA"), ("linguica", "LINGUIÇA CALABRESA"), ("salsicha", "SALSICHA"), ("cachorro", "SALSICHA"),
    ("inhame", "INHAME /CARÁ"), ("cará", "INHAME /CARÁ"), ("aipim", "MANDIOCA OU AIPIM"), ("mandioca", "MANDIOCA OU AIPIM"),
    ("batata-doce", "BATATA-DOCE"), ("batata doce", "BATATA-DOCE"), ("alface", "ALFACE"), ("tomate", "TOMATE IN NATURA"),
    ("cebola", "CEBOLA"), ("cenoura", "CENOURA"), ("pepino", "PEPINO"), ("repolho", "REPOLHO"), ("chucrute", "REPOLHO"),
    ("beterraba", "BETERRABA"), ("pimentão", "PIMENTÃO"), ("pimentao", "PIMENTÃO"), ("limão", "LIMÃO"), ("limao", "LIMÃO"),
    ("vinagrete", "TOMATE IN NATURA"), ("maionese", "MAIONESE"), ("mamão", "MAMÃO"), ("mamao", "MAMÃO"), ("melancia", "MELANCIA"),
    ("melão", "MELÃO"), ("melao", "MELÃO"), ("goiaba", "GOIABA"), ("creme de leite", "CREME DE LEITE"), ("leite condensado", "LEITE CONDENSADO"),
    ("flocos", "FLOCOS DE MILHO"), ("polpa", "POLPA DE FRUTA"),
]
CARD_IGNORAR = {"-", "", "cafe", "café", "cuscuz", "frutas", "salada simples", "salada regional", "torrada", "farofa de cuscuz"}


def _meals_do_slot(slot):
    ref = slot.split(".")[0]
    return {"cafe": "C", "aj": "A,J", "ceia": "E"}[ref]


def sugestao_cardapio(db, data):
    """Gêneros e refeições deduzidos do cardápio do dia. Devolve ({nome_do_gênero: {refeições}}, [textos sem gênero])."""
    import unicodedata
    usados, sem = {}, []
    rows = db.execute("SELECT slot, valor FROM cardapio WHERE data = ?", (data,)).fetchall()
    if not rows:
        return None, []

    def add(nome, meals):
        usados.setdefault(nome, set()).update(meals.split(","))

    for r in rows:
        slot, valor = r["slot"], (r["valor"] or "").strip()
        meals = _meals_do_slot(slot)
        # Café e açúcar acompanham o café e o suco
        if slot in ("cafe.cafe.1", "ceia.cafe.1") and valor.lower().strip(" -"):
            add("Café moído", meals); add("Açúcar", meals)
        if slot.endswith(".suco.1") and valor.strip(" -"):
            add("Açúcar", meals)
        for parte in [x.strip() for x in valor.replace(",", "/").replace(" e ", "/").split("/")]:
            baixo = parte.lower()
            if baixo in CARD_IGNORAR:
                continue
            achou = next((g for k, g in CARD_REGRAS if k in baixo), None)
            if achou:
                add(achou, meals)
            elif baixo.strip(" -") and baixo not in sem:
                sem.append(baixo)
    return usados, sem


def aplicar_cardapio_dia(db, data):
    """Grava no mapa do dia os gêneros do cardápio (substitui as marcações do dia). Devolve (nº de gêneros, sem gênero)."""
    usados, sem = sugestao_cardapio(db, data)
    if usados is None:
        return None, []
    d, _ = arr_do_dia(db, data)
    tot = tot_com_outras(arr_totais(d), outras_om_do_dia(db, data))
    db.execute("DELETE FROM qdaa_dia WHERE data = ?", (data,))
    n = 0
    for g in db.execute("SELECT * FROM qdaa_generos WHERE ativo = 1").fetchall():
        ms = usados.get(g["nome"])
        if not ms:
            continue
        refs = ",".join(m for m in ("C", "A", "J", "E") if m in ms)
        ef = ef_das_refeicoes(refs, tot)
        forn = round((g["per_capita"] or 0) * ef, 4)
        db.execute("INSERT INTO qdaa_dia (data, genero_id, fornecido, ef_alim, refeicoes) VALUES (?, ?, ?, NULL, ?)",
                   (data, g["id"], forn, None if refs == refeicoes_str(g["regra"]) else refs))
        n += 1
    return n, sem


@app.route("/api/qdaa/cardapio")
def api_qdaa_cardapio():
    """Sugestão para o dia (não grava): quais gêneros e em quais refeições."""
    try:
        data = valida_dia(request.args.get("data") or hoje())
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    usados, sem = sugestao_cardapio(db, data)
    if usados is None:
        return jsonify({"ok": True, "tem_cardapio": False, "itens": [], "sem_genero": []})
    por_nome = {g["nome"]: g["id"] for g in db.execute("SELECT id, nome FROM qdaa_generos WHERE ativo = 1").fetchall()}
    itens = [{"id": por_nome[n], "refeicoes": ",".join(m for m in ("C", "A", "J", "E") if m in ms)} for n, ms in usados.items() if n in por_nome]
    return jsonify({"ok": True, "tem_cardapio": True, "itens": itens, "sem_genero": sem})


@app.route("/api/qdaa/cardapio/aplicar", methods=["POST"])
def api_qdaa_cardapio_aplicar():
    """Aplica o cardápio aos mapas de todos os dias do mês que tenham cardápio."""
    body = request.get_json(silent=True) or {}
    try:
        mes = mes_ok(body.get("mes") or hoje()[:7])
    except ValueError as e:
        return erro(str(e))
    db = get_db()
    dias, sem_todos = 0, []
    try:
        for dt_ in datas_do_mes(mes):
            n, sem = aplicar_cardapio_dia(db, dt_)
            if n is not None:
                dias += 1
                sem_todos += [x for x in sem if x not in sem_todos]
        registrar_arr(db, "EDITAR", "qdaa", None, None, f"Mapas de {rotulo_mes(mes)} preenchidos pelo cardápio ({dias} dia(s))")
        db.commit()
    except Exception:
        db.rollback()
        raise
    return jsonify({"ok": True, "dias": dias, "sem_genero": sem_todos})


# O banco é criado/migrado ao iniciar (também no Vercel, a cada cold start).
try:
    init_db()
except Exception as _e:  # banco dormindo/indisponível: as rotas mostram o aviso
    print("init_db falhou:", repr(_e), file=sys.stderr)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
