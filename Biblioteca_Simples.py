# -*- coding: utf-8 -*-
"""Acervo local da biblioteca — protótipo para o D4.

Requer somente Python 3.10 ou superior. Não precisa de pip, Flask ou pastas
de telas. Dê dois cliques neste arquivo, ou execute: py Biblioteca_Simples.py
O navegador abre automaticamente. Mantenha a janela do programa aberta.
Os livros ficam em acervo_biblioteca.db, na mesma pasta deste arquivo.
Guarde uma cópia desse banco para preservar os cadastros.
Esta versão local não implementa empréstimos nem contas de usuário.
"""

from contextlib import contextmanager
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
import re
import secrets
import sqlite3
import threading
import unicodedata
import webbrowser


DB = Path(__file__).resolve().with_name("acervo_biblioteca.db")
TOKEN = secrets.token_urlsafe(32)
FIELDS = ("numero", "titulo", "autor", "classificacao", "localizacao", "observacoes")
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f5f7f5;color:#1c3029;
font:17px/1.55 system-ui,-apple-system,'Segoe UI',sans-serif}
header{background:#164c3b;color:white;padding:24px 0}header a{color:white;text-decoration:none}
header h1{margin:0;font-size:27px}header p{margin:4px 0 0;color:#dcece4;font-size:15px}
.wrap{max-width:900px;margin:auto;padding:0 22px}main{padding-top:24px;padding-bottom:36px}
h2{font-size:26px;margin:12px 0 20px}a{color:#16543c}button,.button{display:inline-block;
background:#16543c;color:white;border:0;border-radius:9px;padding:11px 18px;
font:inherit;text-decoration:none;cursor:pointer}button:hover,.button:hover{background:#0c3d2b}
input,textarea{display:block;width:100%;padding:12px;border:1px solid #83968b;
border-radius:8px;font:inherit;background:white;color:#172e23}
input:focus,textarea:focus,a:focus-visible,button:focus-visible{outline:3px solid #dc9a22;outline-offset:3px}
.row{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
.search{background:#e7eee8;padding:18px;border-radius:12px;margin:14px 0 22px}
.search label{display:block;margin-bottom:8px;font-weight:600}.search .row{flex-wrap:nowrap}
.cards{list-style:none;margin:0;padding:0}.cards li{margin-bottom:12px;background:white;
border:1px solid #d7e0d9;border-radius:10px}.cards a{display:block;padding:17px 20px;text-decoration:none}
.cards strong{display:block;font-size:19px}.cards span,.muted{color:#4c6255;font-size:15px}
.empty{background:white;padding:28px;border:1px dashed #93a99a;border-radius:12px}
.form{max-width:680px;background:white;padding:22px;border-radius:12px;margin-top:18px}
.form label{display:block;margin:15px 0 6px;font-weight:600}.form label:first-of-type{margin-top:0}
.form .row{margin-top:24px}.notice{background:#e4f3e7;padding:13px 17px;border-radius:9px}
.error{background:#fff0ce;padding:13px 17px;border-radius:9px}
dl{background:white;padding:22px;border-radius:12px}dt{font-weight:700;margin-top:15px}
dt:first-child{margin-top:0}dd{margin:3px 0 0;white-space:pre-wrap;overflow-wrap:anywhere}
footer{padding:20px 0;border-top:1px solid #d7e0d9;color:#4c6255;font-size:14px}
@media(max-width:560px){.wrap{padding-left:16px;padding-right:16px}.search .row{flex-wrap:wrap}
.search button{width:100%}h2{font-size:23px}.form{padding:17px}}
"""


def h(value):
    return escape(str(value if value is not None else ""), quote=True)


def normalizar(value):
    return "".join(c for c in unicodedata.normalize("NFD", str(value)).casefold()
                   if not unicodedata.combining(c))


@contextmanager
def banco():
    conn = sqlite3.connect(DB, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.create_function("normalizar", 1, normalizar)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def iniciar_banco():
    with banco() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS livros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero TEXT NOT NULL COLLATE NOCASE UNIQUE,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL DEFAULT '',
            classificacao TEXT NOT NULL DEFAULT '',
            localizacao TEXT NOT NULL DEFAULT '',
            observacoes TEXT NOT NULL DEFAULT ''
        )""")


def pagina(titulo, conteudo):
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(titulo)} · Acervo da biblioteca</title><style>{CSS}</style></head>
<body><header><div class="wrap"><h1><a href="/">Acervo da biblioteca</a></h1>
<p>Protótipo para avaliação com o Sr. Geraldo</p></div></header>
<main class="wrap">{conteudo}</main><footer><div class="wrap">
Os dados ficam salvos neste computador. Projeto acadêmico · versão local.</div></footer>
</body></html>"""


def formulario(livro=None, erro="", edicao=False):
    livro = livro or {}
    titulo = "Editar livro" if edicao else "Cadastrar livro"
    campos = ""
    rotulos = ("Número do caderno *", "Título *", "Autor", "Classificação / CDD",
               "Localização física (opcional)", "Observações sobre o item")
    for campo, rotulo in zip(FIELDS, rotulos):
        campos += f'<label for="{campo}">{rotulo}</label>'
        valor = h(livro.get(campo, ""))
        if campo == "observacoes":
            campos += f'<textarea id="{campo}" name="{campo}" rows="3" maxlength="2000">{valor}</textarea>'
        else:
            obrigatorio = "required" if campo in ("numero", "titulo") else ""
            campos += f'<input id="{campo}" name="{campo}" value="{valor}" maxlength="250" {obrigatorio}>'
    aviso = f'<p class="error" role="alert">{h(erro)}</p>' if erro else ""
    return pagina(titulo, f"""<a href="/">← Voltar ao acervo</a><h2>{titulo}</h2>{aviso}
<p class="muted">Os campos marcados com * são obrigatórios.</p>
<form method="post" class="form"><input type="hidden" name="token" value="{TOKEN}">
{campos}<div class="row"><button type="submit">Salvar livro</button>
<a href="/">Cancelar</a></div></form>""")


class Aplicacao(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Evita encher a janela com cada acesso do navegador.
        pass

    def local(self):
        host = self.headers.get("Host", "")
        permitido = f"127.0.0.1:{self.server.server_port}"
        if host != permitido:
            self.responder(pagina("Acesso inválido", '<h2>Abra o endereço exibido na janela do programa.</h2>'), 403)
            return False
        return True

    def responder(self, conteudo, status=200):
        corpo = conteudo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(corpo)

    def redirecionar(self, destino):
        self.send_response(303)
        self.send_header("Location", destino)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def encontrar(self, livro_id):
        with banco() as conn:
            registro = conn.execute("SELECT * FROM livros WHERE id = ?", (livro_id,)).fetchone()
        return dict(registro) if registro else None

    def inexistente(self):
        self.responder(pagina("Item não encontrado", '<h2>Item não encontrado</h2><a href="/">Voltar ao acervo</a>'), 404)

    def do_GET(self):
        if not self.local():
            return
        rota = urlsplit(self.path)
        parametros = parse_qs(rota.query)
        if rota.path == "/":
            busca = parametros.get("q", [""])[0].strip()[:250]
            with banco() as conn:
                if busca:
                    termo = normalizar(busca).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                    termo = "%" + termo + "%"
                    livros = conn.execute("""SELECT * FROM livros
                        WHERE normalizar(numero) LIKE ? ESCAPE '\\'
                        OR normalizar(titulo) LIKE ? ESCAPE '\\'
                        OR normalizar(autor) LIKE ? ESCAPE '\\'
                        ORDER BY normalizar(titulo)""", (termo, termo, termo)).fetchall()
                else:
                    livros = conn.execute("SELECT * FROM livros ORDER BY normalizar(titulo)").fetchall()
            mensagem = {"salvo": "Livro cadastrado.", "editado": "Livro atualizado."}.get(parametros.get("ok", [""])[0], "")
            aviso = f'<p class="notice" role="status">{mensagem}</p>' if mensagem else ""
            lista = '<ul class="cards">'
            for livro in livros:
                complemento = f" · {h(livro['autor'])}" if livro["autor"] else ""
                lista += f'<li><a href="/livro/{livro["id"]}"><strong>{h(livro["titulo"])}</strong><span>Nº {h(livro["numero"])}{complemento}</span></a></li>'
            lista += "</ul>"
            if not livros:
                texto = "Nenhum livro encontrado para essa pesquisa." if busca else "Cadastre o primeiro livro para começar a organizar o acervo."
                lista = f'<div class="empty">{texto}</div>'
            self.responder(pagina("Acervo", f"""{aviso}<div class="row"><h2>Livros cadastrados</h2>
<a class="button" href="/novo">+ Cadastrar livro</a></div>
<form class="search" method="get" action="/"><label for="q">Pesquisar por número, título ou autor</label>
<div class="row"><input type="search" id="q" name="q" value="{h(busca)}" maxlength="250">
<button type="submit">Pesquisar</button></div></form>
<p class="muted">{len(livros)} resultado(s){' · <a href="/">Mostrar todos</a>' if busca else ''}</p>{lista}"""))
        elif rota.path == "/novo":
            self.responder(formulario())
        else:
            detalhe = re.fullmatch(r"/livro/(\d+)", rota.path)
            editar = re.fullmatch(r"/livro/(\d+)/editar", rota.path)
            if detalhe or editar:
                livro = self.encontrar(int((detalhe or editar).group(1)))
                if not livro:
                    self.inexistente()
                elif editar:
                    self.responder(formulario(livro, edicao=True))
                else:
                    dados = "<dl>"
                    for campo, rotulo in zip(FIELDS, ("Número do caderno", "Título", "Autor", "Classificação / CDD", "Localização física", "Observações")):
                        dados += f'<dt>{rotulo}</dt><dd>{h(livro[campo]) or "Não informado"}</dd>'
                    dados += "</dl>"
                    self.responder(pagina(livro["titulo"], f'<a href="/">← Voltar ao acervo</a><div class="row"><h2>{h(livro["titulo"])}</h2><a class="button" href="/livro/{livro["id"]}/editar">Editar livro</a></div>{dados}'))
            else:
                self.inexistente()

    def do_POST(self):
        if not self.local():
            return
        rota = urlsplit(self.path).path
        editar = re.fullmatch(r"/livro/(\d+)/editar", rota)
        if rota != "/novo" and not editar:
            self.inexistente()
            return
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            tamanho = 0
        if not 0 < tamanho <= 20000:
            self.responder(pagina("Formulário inválido", "<h2>Formulário inválido.</h2>"), 400)
            return
        dados = parse_qs(self.rfile.read(tamanho).decode("utf-8", errors="replace"), keep_blank_values=True)
        if not secrets.compare_digest(dados.get("token", [""])[0], TOKEN):
            self.responder(pagina("Reabra o formulário", '<h2>Reabra o formulário para continuar.</h2><a href="/">Voltar ao acervo</a>'), 403)
            return
        livro = {campo: dados.get(campo, [""])[0].strip() for campo in FIELDS}
        if editar and not self.encontrar(int(editar.group(1))):
            self.inexistente()
            return
        erro = ""
        if not livro["numero"] or not livro["titulo"]:
            erro = "Preencha o número do caderno e o título."
        elif any(len(livro[c]) > (2000 if c == "observacoes" else 250) for c in FIELDS):
            erro = "Use até 250 caracteres por campo e até 2.000 nas observações."
        if erro:
            self.responder(formulario(livro, erro, bool(editar)), 400)
            return
        try:
            with banco() as conn:
                if editar:
                    conn.execute("""UPDATE livros SET numero=:numero, titulo=:titulo,
                        autor=:autor, classificacao=:classificacao, localizacao=:localizacao,
                        observacoes=:observacoes WHERE id=:id""", {**livro, "id": int(editar.group(1))})
                else:
                    conn.execute("""INSERT INTO livros (numero,titulo,autor,classificacao,localizacao,observacoes)
                        VALUES (:numero,:titulo,:autor,:classificacao,:localizacao,:observacoes)""", livro)
        except sqlite3.IntegrityError:
            self.responder(formulario(livro, "Esse número do caderno já está cadastrado. Confira o item ou informe outro número.", bool(editar)), 400)
            return
        self.redirecionar("/?" + urlencode({"ok": "editado" if editar else "salvo"}))


def executar():
    iniciar_banco()
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Aplicacao)
    endereco = f"http://127.0.0.1:{servidor.server_port}"
    print("\nACERVO DA BIBLIOTECA — PROTOTIPO LOCAL")
    print("\nO navegador vai abrir o sistema.")
    print("Se ele nao abrir, copie este endereco no navegador:")
    print(endereco)
    print("\nMantenha esta janela aberta enquanto usar o sistema.")
    print("Para encerrar, feche esta janela ou pressione Ctrl+C.")
    print("\nBanco de dados:", DB)
    abertura = threading.Timer(0.8, webbrowser.open, args=(endereco,))
    abertura.daemon = True
    abertura.start()
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    try:
        executar()
    except Exception as erro:
        print("\nNao foi possivel iniciar o sistema:", erro)
        input("\nPressione Enter para fechar. Mostre essa mensagem para receber ajuda.")
