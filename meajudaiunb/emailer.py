"""Envio de e-mail via SMTP (Gmail, Brevo, Resend, Outlook, servidor próprio...).
Configuração: variáveis de ambiente ou arquivo .env na raiz do projeto (veja .env.example)."""
import os, smtplib, socket, ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, formataddr

BASE = os.path.dirname(os.path.abspath(__file__))

def carregar_env():
    """Lê o arquivo .env (CHAVE=valor). Variáveis já definidas no sistema têm prioridade."""
    caminho = os.path.join(BASE, ".env")
    if not os.path.exists(caminho):
        return
    for linha in open(caminho, encoding="utf-8"):
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        k, v = linha.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

carregar_env()

class EmailErro(Exception):
    pass

def configuracao():
    porta = int(os.environ.get("SMTP_PORT", "587") or 587)
    seg = os.environ.get("SMTP_SECURITY", "").lower() or ("ssl" if porta == 465 else "starttls" if porta in (587, 25) else "none")
    user = os.environ.get("SMTP_USER", "")
    return {"host": os.environ.get("SMTP_HOST", "").strip(), "porta": porta, "seg": seg, "user": user,
            "senha": os.environ.get("SMTP_PASS", "").replace(" ", "") if "gmail" in os.environ.get("SMTP_HOST", "") else os.environ.get("SMTP_PASS", ""),
            "de": os.environ.get("SMTP_FROM", "").strip() or user, "nome": os.environ.get("SMTP_FROM_NAME", "meajudaifcte")}

def configurado():
    c = configuracao()
    return bool(c["host"] and c["de"])

def enviar(destino, assunto, corpo, descadastro=None, html=None):
    """Envia um e-mail de texto. Levanta EmailErro com mensagem clara se falhar."""
    c = configuracao()
    if not c["host"]:
        raise EmailErro("SMTP não configurado (defina SMTP_HOST, SMTP_USER, SMTP_PASS — veja README).")
    if not c["de"]:
        raise EmailErro("Remetente não definido (SMTP_FROM ou SMTP_USER).")
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = formataddr((c["nome"], c["de"])), destino, assunto
    m["Date"], m["Message-ID"] = formatdate(localtime=True), make_msgid(domain=c["de"].split("@")[-1])
    if descadastro:
        m["List-Unsubscribe"] = f"<{descadastro}>"
    m.set_content(corpo)
    if html:
        m.add_alternative(html, subtype="html")   # clientes sem HTML mostram o texto simples
    try:
        if c["seg"] == "ssl":
            s = smtplib.SMTP_SSL(c["host"], c["porta"], timeout=20, context=ssl.create_default_context())
        else:
            s = smtplib.SMTP(c["host"], c["porta"], timeout=20)
        with s:
            s.ehlo()
            if c["seg"] == "starttls":
                s.starttls(context=ssl.create_default_context()); s.ehlo()
            if c["user"]:
                s.login(c["user"], c["senha"])
            s.send_message(m)
    except smtplib.SMTPAuthenticationError:
        raise EmailErro("Usuário ou senha SMTP recusados. No Gmail use uma 'senha de app' (não a senha normal).")
    except smtplib.SMTPRecipientsRefused:
        raise EmailErro("O servidor recusou o endereço de destino.")
    except smtplib.SMTPSenderRefused:
        raise EmailErro("O servidor recusou o remetente. O SMTP_FROM deve ser o mesmo e-mail autorizado no provedor.")
    except (socket.gaierror, ConnectionError, socket.timeout, TimeoutError, ssl.SSLError, OSError) as e:
        raise EmailErro(f"Não foi possível conectar em {c['host']}:{c['porta']} ({e}). Confira host, porta e SMTP_SECURITY.")
    except smtplib.SMTPException as e:
        raise EmailErro(f"Erro SMTP: {e}")
