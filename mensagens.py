
from html import escape

AZUL, VERDE, CLARO = "#003366", "#00963f", "#f1f5fa"

def _citacao_html(t):
    return escape(t).replace("\n", "<br>")

def _html(titulo, paragrafos, citacao=None, rotulo_citacao=None, botao=None, extras="", rodape=""):
    corpo = "".join(f'<p style="margin:0 0 14px;font-size:15px;line-height:1.55;color:#1a2433">{p}</p>' for p in paragrafos)
    cit = (f'<div style="margin:6px 0 18px;padding:12px 16px;background:{CLARO};border-left:4px solid {VERDE};border-radius:6px">'
           + (f'<div style="font-size:12px;font-weight:700;color:{AZUL};text-transform:uppercase;letter-spacing:.04em;margin-bottom:6px">{escape(rotulo_citacao)}</div>' if rotulo_citacao else "")
           + f'<div style="font-size:15px;line-height:1.5;color:#1a2433">{_citacao_html(citacao)}</div></div>') if citacao else ""
    btn = (f'<p style="margin:22px 0"><a href="{escape(botao[1])}" style="background:{VERDE};color:#ffffff;text-decoration:none;'
           f'font-weight:700;font-size:15px;padding:12px 24px;border-radius:8px;display:inline-block">{escape(botao[0])}</a></p>') if botao else ""
    return f"""<!doctype html><html lang="pt-BR"><body style="margin:0;padding:0;background:{CLARO};font-family:Arial,Helvetica,sans-serif">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{CLARO};padding:24px 12px"><tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #d5e0ee">
<tr><td style="background:{AZUL};padding:18px 24px;border-bottom:4px solid {VERDE}"><span style="color:#ffffff;font-size:20px;font-weight:700">meajudaifcte</span>
<span style="color:#b8cde6;font-size:12px;margin-left:10px">Ajuda entre estudantes da FCTE</span></td></tr>
<tr><td style="padding:26px 24px 8px"><h1 style="margin:0 0 16px;font-size:20px;color:{AZUL}">{escape(titulo)}</h1>{corpo}{cit}{btn}{extras}</td></tr>
<tr><td style="padding:16px 24px 22px;border-top:1px solid #e8eef6;font-size:12px;line-height:1.5;color:#5b6b80">{rodape}</td></tr>
</table></td></tr></table></body></html>"""

def _rodape(motivo, url_cancelar, rotulo_cancelar="Parar de receber e-mails do meajudaifcte"):
    txt = f"{motivo}" + (f"\n{rotulo_cancelar}: {url_cancelar}" if url_cancelar else "")
    html = escape(motivo) + (f'<br><a href="{escape(url_cancelar)}" style="color:{AZUL}">{escape(rotulo_cancelar)}</a>' if url_cancelar else "")
    return txt, html

def _montar(assunto, titulo, paragrafos, texto_extra="", citacao=None, rotulo=None, botao=None, extras_html="", motivo="", url_cancelar=None, rotulo_cancelar=None):
    rt, rh = _rodape(motivo, url_cancelar, *( [rotulo_cancelar] if rotulo_cancelar else [] ))
    txt = [titulo, "", *paragrafos]
    if citacao: txt += ["", (rotulo + ":" if rotulo else ""), "  " + citacao.replace("\n", "\n  ")]
    if botao: txt += ["", f"{botao[0]}: {botao[1]}"]
    if texto_extra: txt += ["", texto_extra]
    txt += ["", "--", "meajudaifcte · Ajuda entre estudantes da FCTE (UnB Gama)", rt]
    return {"assunto": assunto, "texto": "\n".join(l for l in txt if l is not None) + "\n",
            "html": _html(titulo, [escape(p) for p in paragrafos], citacao, rotulo, botao, extras_html, rh + "<br>meajudaifcte · UnB Gama")}

def nova_duvida(cod, nome, texto, url_mural, url_cancelar):
    return _montar(f"Nova dúvida em {nome} ({cod}) · meajudaifcte", "Alguém precisa de ajuda em " + nome,
        [f"Uma dúvida foi publicada em {cod} — {nome}. Você recebeu este aviso porque se cadastrou como possível ajudante.",
         "Quem perguntou continua anônimo: sua resposta aparece no mural, para todos."],
        citacao=texto, rotulo="Dúvida", botao=("Ver e responder no mural", url_mural),
        motivo="Você recebe este e-mail porque ativou avisos de pedidos de ajuda nesta disciplina.",
        url_cancelar=url_cancelar, rotulo_cancelar="Cancelar avisos")

def duvida_publicada(cod, nome, texto, url_mural, url_apagar, url_cancelar):
    extras = (f'<p style="margin:0 0 14px;font-size:13px;color:#5b6b80">Mudou de ideia ou resolveu sozinho? '
              f'<a href="{escape(url_apagar)}" style="color:{AZUL}">Apagar esta dúvida</a>.</p>')
    return _montar(f"Sua dúvida em {nome} ({cod}) foi publicada · meajudaifcte", "Sua dúvida está no mural",
        [f"Publicamos sua dúvida de {cod} — {nome} de forma anônima. Ninguém vê seu nome nem seu e-mail.",
         "Avisaremos por aqui quando alguém responder ou se oferecer para ajudar."],
        texto_extra=f"Mudou de ideia ou resolveu sozinho? Apague a dúvida: {url_apagar}",
        citacao=texto, rotulo="Sua dúvida", botao=("Abrir o mural", url_mural), extras_html=extras,
        motivo="Você recebe este e-mail porque informou este endereço ao publicar uma dúvida.",
        url_cancelar=url_cancelar, rotulo_cancelar="Não quero mais receber e-mails")

def duvida_respondida(cod, nome, texto, resposta, url_mural, url_cancelar):
    m = _montar(f"Sua dúvida em {nome} recebeu uma resposta · meajudaifcte", "Respondaram a sua dúvida",
        [f"Alguém respondeu à sua dúvida de {cod} — {nome}."],
        citacao=resposta, rotulo="Resposta", botao=("Ver a conversa no mural", url_mural),
        motivo=f"Sua dúvida: “{texto[:140]}{'…' if len(texto) > 140 else ''}”\nVocê recebe este e-mail porque informou este endereço ao publicar a dúvida.",
        url_cancelar=url_cancelar, rotulo_cancelar="Não quero mais receber e-mails")
    return m

def alguem_ajuda(cod, nome, texto, url_mural, url_cancelar):
    return _montar(f"Alguém pode te ajudar em {nome} ({cod}) · meajudaifcte", "Um colega se ofereceu para ajudar",
        [f"Alguém indicou que consegue ajudar com a sua dúvida de {cod} — {nome}.",
         "Fique de olho no mural: a resposta aparece lá, na própria dúvida."],
        citacao=texto, rotulo="Sua dúvida", botao=("Acompanhar no mural", url_mural),
        motivo="Você recebe este e-mail porque informou este endereço ao publicar a dúvida.",
        url_cancelar=url_cancelar, rotulo_cancelar="Não quero mais receber e-mails")

def avisos_ativados(disciplinas, url_mural, url_cancelar):
    """disciplinas: lista de (codigo, nome)"""
    lista = "\n".join(f"  - {c} — {n}" for c, n in disciplinas)
    lista_html = "<ul style=\"margin:0 0 16px;padding-left:20px;font-size:15px;line-height:1.7;color:#1a2433\">" + "".join(
        f"<li><b>{escape(c)}</b> — {escape(n)}</li>" for c, n in disciplinas) + "</ul>"
    m = _montar("Avisos ativados · meajudaifcte", "Tudo certo: seus avisos estão ativos",
        ["Você vai receber um e-mail sempre que alguém publicar uma dúvida em:"],
        texto_extra=lista + "\n\nPara ajudar, é só responder a dúvida no mural. Quem perguntou continua anônimo.",
        botao=("Abrir o mural", url_mural), extras_html=lista_html,
        motivo="Você recebe este e-mail porque ativou avisos de pedidos de ajuda.", url_cancelar=url_cancelar, rotulo_cancelar="Cancelar avisos")
    # no texto simples, a lista vem antes do botão
    corte = f"Abrir o mural: {url_mural}\n\n"
    fim = "Quem perguntou continua anônimo.\n"
    m["texto"] = m["texto"].replace(corte, "", 1).replace(fim, fim + "\n" + corte.rstrip() + "\n", 1)
    # na versão HTML a lista fica logo depois do texto de introdução
    m["html"] = m["html"].replace(lista_html, "").replace("</p>" + "", "</p>" + lista_html, 1)
    return m
