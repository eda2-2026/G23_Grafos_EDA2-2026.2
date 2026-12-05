import os, re, secrets, sqlite3, threading, time
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from grafo import Grafo
import emailer   # carrega o .env
import mensagens

BASE = os.path.dirname(os.path.abspath(__file__))
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()   # postgresql://... (Neon, Supabase, Render...). Vazio = SQLite local
if DATABASE_URL.startswith("postgres://"): DATABASE_URL = "postgresql://" + DATABASE_URL[11:]
PG = DATABASE_URL.startswith("postgresql://")
NUVEM = bool(os.environ.get("VERCEL"))   # serverless: só /tmp grava e threads morrem após a resposta
DB = "/tmp/meajudaifcte.db" if NUVEM else os.path.join(BASE, "data", "meajudaifcte.db")
if not PG: os.makedirs(os.path.dirname(DB), exist_ok=True)
if NUVEM and not PG: print("[aviso] Sem DATABASE_URL na nuvem: os dados serão perdidos a cada reinício.")
# o app roda na porta 5001; o padrão antigo (5000) quebrava os links de e-mail (apagar/cancelar)
BASE_URL = os.environ.get("BASE_URL", "http://localhost:5001").rstrip("/")
app = Flask(__name__)

# ---------------- dados das turmas (2026.2) ----------------
PEQ = {"de", "da", "do", "das", "dos", "e", "em", "para", "a", "à", "ao", "no", "na"}
def titulo(s):
    p = s.lower().split()
    return " ".join(w if (w in PEQ and i) else w.capitalize() for i, w in enumerate(p))

DIAS = {"2": "Seg", "3": "Ter", "4": "Qua", "5": "Qui", "6": "Sex", "7": "Sáb"}
TURNO = {"M": "Manhã", "T": "Tarde", "N": "Noite"}
def horario(raw):
    blocos = []
    for b in raw.split():
        m = re.fullmatch(r"(\d+)([MTN])(\d+)", b)
        if m:
            dias = "/".join(DIAS.get(d, d) for d in m[1])
            blocos.append(f"{dias} · {TURNO[m[2]]} ({m[2]}{m[3]})")
        else:
            blocos.append(b)
    return {"codigo": raw, "texto": "; ".join(blocos)}

DISC = {}   # codigo -> {codigo, nome, turmas[], docentes[]}
def carregar_turmas():
    atual = None
    with open(os.path.join(BASE, "data", "turmas_2026_2.txt"), encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            m = re.match(r"# ([A-Z]{3,5}\d{4}) - (.+)", linha)
            if m:
                atual = DISC.setdefault(m[1], {"codigo": m[1], "nome": titulo(m[2]), "turmas": [], "docentes": []})
            elif linha and not linha.startswith("#") and atual:
                t, docs, hor, vagas, ocup, local = linha.split("|")
                docs = [titulo(d) for d in docs.split(";")]
                atual["turmas"].append({"turma": t, "docentes": docs, "horario": horario(hor),
                                        "vagas": int(vagas), "ocupadas": int(ocup), "local": local})
                for d in docs:
                    if d not in atual["docentes"]:
                        atual["docentes"].append(d)

# ---------------- grafo (uso interno) ----------------
# nós: disc:<cod>, doc:<nome>, duv:<id>, sub:<id> (possível ajudante)
# arestas: ensina (docente–disciplina), sobre (dúvida–disciplina), ajuda (assinante–disciplina)
G = Grafo()
def montar_grafo_base():
    for d in DISC.values():
        G.add_no("disc:" + d["codigo"], "disciplina", d["nome"])
        for nome in d["docentes"]:
            G.add_no("doc:" + nome, "docente", nome)
            G.add_aresta("doc:" + nome, "disc:" + d["codigo"], "ensina")

def possiveis_ajudantes(duvida_id):
    """BFS a partir da dúvida. Assinante na mesma disciplina = distância 2;
    em disciplina do mesmo docente = distância 4 (só conta se ele aceitou 'relacionadas')."""
    dist = G.bfs(f"duv:{duvida_id}", {"sobre", "ensina", "ajuda"}, 4)
    return [(n, d) for n, d in dist.items()
            if n.startswith("sub:") and (d == 2 or (d == 4 and G.nos[n].get("rel")))]

# ---------------- banco ----------------
class Linha(dict):
    """Linha de resultado que aceita row["coluna"] e row[0] (igual ao sqlite3.Row)."""
    def __init__(self, cols, vals): super().__init__(zip(cols, vals)); self._v = tuple(vals)
    def __getitem__(self, k): return self._v[k] if isinstance(k, int) else super().__getitem__(k)

def _fabrica(cur):
    cols = [d.name for d in cur.description] if cur.description else []
    return lambda vals: Linha(cols, vals)

class Conexao:
    """Mesma interface para SQLite e PostgreSQL: execute / insert / script, com commit e fechamento no 'with'."""
    def __init__(self):
        if PG:
            import psycopg
            self.c = psycopg.connect(DATABASE_URL, row_factory=_fabrica, connect_timeout=10)
        else:
            self.c = sqlite3.connect(DB, timeout=15); self.c.row_factory = sqlite3.Row
    def execute(self, sql, params=()):
        return self.c.execute(sql.replace("?", "%s") if PG else sql, params)
    def insert(self, sql, params=()):
        """INSERT em tabela com coluna id; devolve o id criado."""
        if PG: return self.c.execute(sql.replace("?", "%s") + " RETURNING id", params).fetchone()["id"]
        return self.c.execute(sql, params).lastrowid
    def script(self, texto):
        if PG:
            for st in texto.replace("INTEGER PRIMARY KEY", "SERIAL PRIMARY KEY").split(";"):
                if st.strip(): self.c.execute(st)
        else: self.c.executescript(texto)
    def __enter__(self): return self
    def __exit__(self, t, v, tb):
        try: self.c.rollback() if t else self.c.commit()
        finally: self.c.close()

def db(): return Conexao()

def init_db():
    with db() as c:
        c.script("""
        CREATE TABLE IF NOT EXISTS contatos(email TEXT PRIMARY KEY, token TEXT, apelido TEXT);
        CREATE TABLE IF NOT EXISTS duvidas(id INTEGER PRIMARY KEY, disciplina TEXT, texto TEXT, criado TEXT, ajudantes INTEGER DEFAULT 0, notif_email TEXT, token_apagar TEXT);
        CREATE TABLE IF NOT EXISTS respostas(id INTEGER PRIMARY KEY, duvida_id INTEGER, texto TEXT, criado TEXT, apelido TEXT);
        CREATE TABLE IF NOT EXISTS assinaturas(id INTEGER PRIMARY KEY, email TEXT, disciplina TEXT, relacionadas INTEGER, UNIQUE(email, disciplina));
        CREATE TABLE IF NOT EXISTS emails_log(id INTEGER PRIMARY KEY, quando TEXT, destino TEXT, assunto TEXT, ok INTEGER, erro TEXT);
        CREATE TABLE IF NOT EXISTS avaliacoes_prof(id INTEGER PRIMARY KEY, docente TEXT, nota INTEGER, comentario TEXT, criado TEXT);""")

def migrar():
    if PG: return   # o esquema já nasce completo no PostgreSQL
    with db() as c:
        cols = [r["name"] for r in c.execute("PRAGMA table_info(duvidas)")]
        if "token_apagar" not in cols:
            c.execute("ALTER TABLE duvidas ADD COLUMN token_apagar TEXT")

def carregar_grafo_dinamico():
    with db() as c:
        for d in c.execute("SELECT id, disciplina FROM duvidas"):
            G.add_no(f"duv:{d['id']}", "duvida"); G.add_aresta(f"duv:{d['id']}", "disc:" + d["disciplina"], "sobre")
        for s in c.execute("SELECT * FROM assinaturas"):
            adicionar_assinante(s["id"], s["disciplina"], s["relacionadas"])

def adicionar_assinante(sid, disc, rel):
    G.add_no(f"sub:{sid}", "assinante"); G.nos[f"sub:{sid}"]["rel"] = bool(rel)
    G.add_aresta(f"sub:{sid}", "disc:" + disc, "ajuda")

EMAIL_OK = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
def contato(c, email, apelido=None):
    """Cria/atualiza o contato (e-mail + token de cancelamento). O e-mail nunca é exibido publicamente."""
    email = email.strip().lower()
    r = c.execute("SELECT token FROM contatos WHERE email=?", (email,)).fetchone()
    token = r["token"] if r else secrets.token_urlsafe(16)
    if r:
        if apelido: c.execute("UPDATE contatos SET apelido=? WHERE email=?", (apelido, email))
    else:
        c.execute("INSERT INTO contatos VALUES(?,?,?)", (email, token, apelido or ""))
    return token

def assinar_disc(c, email, discs, rel=False):
    for d in discs:
        if not c.execute("SELECT 1 FROM assinaturas WHERE email=? AND disciplina=?", (email, d)).fetchone():
            sid = c.insert("INSERT INTO assinaturas(email,disciplina,relacionadas) VALUES(?,?,?)", (email, d, int(bool(rel))))
            adicionar_assinante(sid, d, rel)

agora = lambda: datetime.now().strftime("%d/%m/%Y %H:%M")

# ---------------- e-mail ----------------
def despachar(dest, assunto, corpo, descadastro=None, tentativas=2, html=None):
    """Envia e registra o resultado em emails_log. Devolve (ok, erro)."""
    ok, erro = False, ""
    for t in range(tentativas):
        try:
            emailer.enviar(dest, assunto, corpo, descadastro, html); ok, erro = True, ""; break
        except emailer.EmailErro as e:
            erro = str(e)
            if "recusad" in erro or "configurado" in erro: break
            if t + 1 < tentativas: time.sleep(2)
    try:
        with db() as c:
            c.execute("INSERT INTO emails_log(quando,destino,assunto,ok,erro) VALUES(?,?,?,?,?)", (agora(), dest, assunto, int(ok), erro))
    except Exception:
        pass
    if not ok: print(f"[e-mail] FALHA para {dest}: {erro}")
    return ok, erro

def msg_email(ok, erro):
    """Texto seguro para mostrar ao usuário (detalhes técnicos ficam só no servidor)."""
    if ok: return ""
    return ("O servidor ainda não está configurado para enviar e-mails." if not emailer.configurado()
            else "Não foi possível enviar o e-mail agora. Confira o endereço ou tente novamente.")

def enviar_modelo(email, modelo, sincrono=False, **dados):
    """Monta o e-mail a partir de um modelo de mensagens.py (texto + HTML), com link de cancelamento.
    sincrono=True devolve (ok, erro); senão envia em segundo plano."""
    with db() as c:
        t = c.execute("SELECT token FROM contatos WHERE email=?", (email,)).fetchone()
    url = f"{BASE_URL}/cancelar/{t['token']}" if t else None
    m = modelo(url_cancelar=url, **dados)
    args = (email, m["assunto"], m["texto"], url)
    if sincrono:
        return despachar(*args, tentativas=1, html=m["html"])
    if NUVEM: return despachar(*args, tentativas=1, html=m["html"])
    threading.Thread(target=despachar, args=args, kwargs={"html": m["html"]}, daemon=True).start()

def notificar(duvida_id, disc, texto):
    ids = [int(n[4:]) for n, _ in possiveis_ajudantes(duvida_id)]
    if not ids:
        return 0
    with db() as c:
        linhas = c.execute(f"SELECT DISTINCT a.email, k.token FROM assinaturas a JOIN contatos k ON k.email=a.email WHERE a.id IN ({','.join('?'*len(ids))})", ids).fetchall()
    por_email = {l["email"]: l["token"] for l in linhas}    # 1 e-mail por pessoa
    def worker():
        for email, token in por_email.items():
            url = f"{BASE_URL}/cancelar/{token}"
            m = mensagens.nova_duvida(disc, DISC[disc]["nome"], texto, f"{BASE_URL}/#mural", url)
            despachar(email, m["assunto"], m["texto"], url, html=m["html"])
    worker() if NUVEM else threading.Thread(target=worker, daemon=True).start()
    return len(por_email)

def sincronizar_grafo():
    """Com banco compartilhado (vários processos/instâncias), reconstrói dúvidas e ajudantes a partir do banco."""
    for n in [n for n in G.nos if n.startswith(("duv:", "sub:"))]:
        for v in list(G.adj.get(n, {})): G.adj[v].pop(n, None)
        G.adj.pop(n, None); G.nos.pop(n, None)
    carregar_grafo_dinamico()

@app.before_request
def _sync():
    if PG and request.path.startswith("/api/"): sincronizar_grafo()

@app.get("/api/db")
def info_db():
    return jsonify({"tipo": "PostgreSQL" if PG else "SQLite", "persistente": PG or not NUVEM})

# ---------------- rotas ----------------
@app.get("/")
def index():
    return render_template("index.html")

def notas_prof(c):
    r = c.execute("SELECT docente, AVG(nota) m, COUNT(*) n FROM avaliacoes_prof GROUP BY docente").fetchall()
    return {x["docente"]: {"media": round(float(x["m"]), 1), "n": x["n"]} for x in r}

@app.get("/api/disciplinas")
def disciplinas():
    with db() as c:
        notas = notas_prof(c)
    return jsonify([{**d, "notas": {p: notas.get(p, {"media": None, "n": 0}) for p in d["docentes"]},
                     "ajudantes": len(G.vizinhos("disc:" + k, {"ajuda"})),
                     "duvidas": len(G.vizinhos("disc:" + k, {"sobre"}))} for k, d in DISC.items()])

@app.get("/api/avaliacoes")
def avaliacoes():
    """Avaliações de UM professor: /api/avaliacoes?docente=Nome"""
    with db() as c:
        r = c.execute("SELECT nota, comentario, criado FROM avaliacoes_prof WHERE docente=? ORDER BY id DESC LIMIT 50",
                      (request.args.get("docente", ""),)).fetchall()
    return jsonify([dict(x) for x in r])

@app.get("/api/email/status")
def email_status():
    return jsonify({"configurado": emailer.configurado()})

@app.get("/api/grafo")
def grafo():
    """Subgrafo ativo (disciplinas com dúvidas ou ajudantes, seus docentes, dúvidas e ajudantes anônimos)."""
    with db() as c:
        textos = {f"duv:{r['id']}": r["texto"] for r in c.execute("SELECT id, texto FROM duvidas ORDER BY id DESC LIMIT 200")}
    ativas = {n for n in G.nos if n.startswith("disc:") and G.vizinhos(n, {"sobre", "ajuda"})}
    nos = set(ativas)
    for d in ativas:
        nos.update(v for v in G.vizinhos(d, {"ensina", "ajuda"}) if v.startswith(("doc:", "sub:")))
        nos.update(v for v in G.vizinhos(d, {"sobre"}) if v in textos)
    def nome(n):
        if n.startswith("duv:"): return textos[n]
        if n.startswith("sub:"): return "Ajudante (anônimo)"
        return G.nos[n]["nome"]
    arestas = [{"a": a, "b": b, "tipo": t} for a in nos for b, t in G.adj[a].items() if b in nos and a < b]
    return jsonify({"nos": [{"id": n, "tipo": G.nos[n]["tipo"], "nome": nome(n)} for n in nos], "arestas": arestas})

@app.get("/api/stats")
def stats():
    with db() as c:
        n = lambda t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        return jsonify({"disciplinas": len(DISC), "turmas": sum(len(d["turmas"]) for d in DISC.values()),
                        "duvidas": n("duvidas"), "avaliacoes": n("avaliacoes_prof")})

@app.post("/api/avaliacoes")
def avaliar():
    """Avalia um PROFESSOR (anônimo). O e-mail, se vier, só ativa avisos e não fica ligado à nota."""
    j = request.get_json(silent=True, force=True) or {}
    doc, cod = j.get("docente"), j.get("disciplina")
    try: nota = int(j.get("nota", 0))
    except (TypeError, ValueError): nota = 0
    if doc not in TODOS_DOC or not 1 <= nota <= 5:
        return jsonify({"erro": "Escolha de 1 a 5 estrelas."}), 400
    email = (j.get("email") or "").strip().lower()
    if email and not EMAIL_OK.fullmatch(email):
        return jsonify({"erro": "E-mail inválido."}), 400
    discs = [cod] if cod in DISC else [k for k, d in DISC.items() if doc in d["docentes"]]
    with db() as c:
        c.execute("INSERT INTO avaliacoes_prof(docente,nota,comentario,criado) VALUES(?,?,?,?)",
                  (doc, nota, (j.get("comentario") or "").strip()[:500], agora()))
        if email:
            contato(c, email); assinar_disc(c, email, discs)
    ok, erro = (enviar_modelo(email, mensagens.avisos_ativados, True, disciplinas=[(d, DISC[d]["nome"]) for d in discs], url_mural=f"{BASE_URL}/#mural") if email else (None, ""))
    return jsonify({"ok": True, "notificacoes": bool(email), "email_enviado": ok, "email_aviso": msg_email(ok, erro) if email else ""})

@app.get("/api/duvidas")
def listar_duvidas():
    cod = request.args.get("disciplina")
    with db() as c:
        q = "SELECT id,disciplina,texto,criado,ajudantes FROM duvidas" + (" WHERE disciplina=?" if cod else "") + " ORDER BY id DESC LIMIT 200"
        out = []
        for d in c.execute(q, (cod,) if cod else ()).fetchall():
            rs = c.execute("SELECT texto, criado FROM respostas WHERE duvida_id=? ORDER BY id", (d["id"],)).fetchall()
            out.append({**dict(d), "nome_disciplina": DISC[d["disciplina"]]["nome"], "respostas": [dict(r) for r in rs]})
    return jsonify(out)

@app.post("/api/duvidas")
def criar_duvida():
    j = request.get_json(silent=True, force=True) or {}
    cod, texto = j.get("disciplina"), (j.get("texto") or "").strip()[:1000]
    email = (j.get("email") or "").strip().lower()
    if cod not in DISC or len(texto) < 5:
        return jsonify({"erro": "Escolha a disciplina e descreva sua dúvida."}), 400
    if email and not EMAIL_OK.fullmatch(email):
        return jsonify({"erro": "E-mail inválido."}), 400
    with db() as c:   # e-mail do autor fica só no servidor, nunca é exibido
        if email: contato(c, email)
        token_apagar = secrets.token_urlsafe(16)   # só quem publicou recebe; permite apagar a dúvida
        did = c.insert("INSERT INTO duvidas(disciplina,texto,criado,notif_email,token_apagar) VALUES(?,?,?,?,?)",
                        (cod, texto, agora(), email or None, token_apagar))
    G.add_no(f"duv:{did}", "duvida"); G.add_aresta(f"duv:{did}", "disc:" + cod, "sobre")
    if email:   # em segundo plano: a dúvida aparece na hora, mesmo com SMTP lento ou fora do ar
        enviar_modelo(email, mensagens.duvida_publicada, cod=cod, nome=DISC[cod]["nome"], texto=texto,
                      url_mural=f"{BASE_URL}/#mural", url_apagar=f"{BASE_URL}/apagar/{token_apagar}")
    aviso = "" if (not email or emailer.configurado()) else msg_email(False, "")
    return jsonify({"id": did, "token_apagar": token_apagar, "avisados": notificar(did, cod, texto),
                    "autor_notificado": bool(email) and emailer.configurado(), "email_aviso": aviso})

def remover_duvida(c, did):
    """Apaga a dúvida, suas respostas e o nó dela no grafo."""
    c.execute("DELETE FROM respostas WHERE duvida_id=?", (did,))
    c.execute("DELETE FROM duvidas WHERE id=?", (did,))
    n = f"duv:{did}"
    for v in list(G.adj.get(n, {})): G.adj[v].pop(n, None)
    G.adj.pop(n, None); G.nos.pop(n, None)

@app.post("/api/duvidas/<int:did>/apagar")
def apagar_duvida(did):
    token = (request.get_json(silent=True, force=True) or {}).get("token") or ""
    with db() as c:
        r = c.execute("SELECT token_apagar FROM duvidas WHERE id=?", (did,)).fetchone()
        if not r or not r["token_apagar"] or not secrets.compare_digest(r["token_apagar"].encode(), str(token).encode()):
            return jsonify({"erro": "Você não pode apagar esta dúvida."}), 403
        remover_duvida(c, did)
    return jsonify({"ok": True})

PAG = "<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><body style='font-family:sans-serif;padding:40px;max-width:560px;margin:auto'>"
@app.route("/apagar/<token>", methods=["GET", "POST"])
def apagar_por_link(token):
    """Link enviado por e-mail ao autor: GET mostra confirmação, POST apaga (evita apagar por pré-visualização de link)."""
    with db() as c:
        r = c.execute("SELECT id, texto, disciplina FROM duvidas WHERE token_apagar=?", (token,)).fetchone()
        if not r:
            return PAG + "<h2>Dúvida não encontrada</h2><p>Ela já foi apagada ou o link é inválido.</p><a href='/'>Voltar</a>", 404
        if request.method == "POST":
            remover_duvida(c, r["id"])
            return PAG + "<h2>Dúvida apagada</h2><p>Ela foi removida do mural.</p><a href='/'>Voltar</a>"
    texto = r["texto"].replace("&", "&amp;").replace("<", "&lt;")
    return PAG + f"<h2>Apagar esta dúvida?</h2><p><b>{r['disciplina']}</b>: {texto}</p><form method=post><button style='padding:10px 18px;background:#b3261e;color:#fff;border:0;border-radius:8px'>Apagar definitivamente</button> <a href='/'>Cancelar</a></form>"

def autor_email(did):
    with db() as c:
        r = c.execute("SELECT notif_email, texto, disciplina FROM duvidas WHERE id=?", (did,)).fetchone()
    return r

@app.post("/api/duvidas/<int:did>/respostas")
def responder(did):
    j = request.get_json(silent=True, force=True) or {}
    texto = (j.get("texto") or "").strip()[:1000]
    if len(texto) < 2:
        return jsonify({"erro": "Escreva uma resposta."}), 400
    if not autor_email(did):
        return jsonify({"erro": "Esta dúvida não existe mais."}), 404
    with db() as c:
        c.execute("INSERT INTO respostas(duvida_id,texto,criado,apelido) VALUES(?,?,?,?)", (did, texto, agora(), ""))
    d = autor_email(did)
    if d and d["notif_email"]:
        enviar_modelo(d["notif_email"], mensagens.duvida_respondida, cod=d["disciplina"], nome=DISC[d["disciplina"]]["nome"],
                      texto=d["texto"], resposta=texto, url_mural=f"{BASE_URL}/#mural")
    return jsonify({"ok": True})

@app.post("/api/duvidas/<int:did>/ajudar")
def posso_ajudar(did):
    if not autor_email(did):
        return jsonify({"erro": "Esta dúvida não existe mais."}), 404
    with db() as c:
        c.execute("UPDATE duvidas SET ajudantes=ajudantes+1 WHERE id=?", (did,))
    d = autor_email(did)
    if d and d["notif_email"]:
        enviar_modelo(d["notif_email"], mensagens.alguem_ajuda, cod=d["disciplina"], nome=DISC[d["disciplina"]]["nome"],
                      texto=d["texto"], url_mural=f"{BASE_URL}/#mural")
    return jsonify({"ok": True})

@app.post("/api/assinaturas")
def assinar():
    j = request.get_json(silent=True, force=True) or {}
    email = (j.get("email") or "").strip().lower()
    discs = [d for d in j.get("disciplinas", []) if d in DISC]
    if not EMAIL_OK.fullmatch(email) or not discs:
        return jsonify({"erro": "Informe um e-mail válido e ao menos uma disciplina."}), 400
    with db() as c:
        contato(c, email); assinar_disc(c, email, discs, j.get("relacionadas"))
    ok, erro = enviar_modelo(email, mensagens.avisos_ativados, True, disciplinas=[(d, DISC[d]["nome"]) for d in discs], url_mural=f"{BASE_URL}/#mural")
    return jsonify({"ok": True, "email_enviado": ok, "email_aviso": msg_email(ok, erro)})

@app.get("/cancelar/<token>")
def cancelar(token):
    with db() as c:
        r = c.execute("SELECT email FROM contatos WHERE token=?", (token,)).fetchone()
        if r:
            e = r["email"]
            ids = [x["id"] for x in c.execute("SELECT id FROM assinaturas WHERE email=?", (e,))]
            c.execute("DELETE FROM assinaturas WHERE email=?", (e,)); c.execute("DELETE FROM contatos WHERE email=?", (e,))
            c.execute("UPDATE duvidas SET notif_email=NULL WHERE notif_email=?", (e,))
            for i in ids:
                n = f"sub:{i}"
                for v in list(G.adj.get(n, {})): G.adj[v].pop(n, None)
                G.adj.pop(n, None); G.nos.pop(n, None)
    return "<meta charset=utf-8><body style='font-family:sans-serif;padding:40px'><h2>Pronto</h2><p>Seu e-mail foi removido do meajudaifcte e você não receberá mais mensagens.</p><a href='/'>Voltar</a>"

init_db(); migrar(); carregar_turmas(); TODOS_DOC = {p for d in DISC.values() for p in d['docentes']}; montar_grafo_base(); carregar_grafo_dinamico()
if __name__ == "__main__":
    app.run(debug=os.environ.get("DEBUG", "1") == "1", port=5001)
