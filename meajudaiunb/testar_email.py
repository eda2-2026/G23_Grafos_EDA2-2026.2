
import sys, emailer
c = emailer.configuracao()
print(f"Servidor: {c['host'] or '(não definido)'}:{c['porta']}  segurança: {c['seg']}  usuário: {c['user'] or '(vazio)'}  remetente: {c['de'] or '(vazio)'}")
if len(sys.argv) < 2:
    sys.exit("Informe o destino: python testar_email.py seu@email.com")
try:
    emailer.enviar(sys.argv[1], "[meajudaifcte] Teste de e-mail", "Se você recebeu esta mensagem, o envio de e-mails está funcionando.\n")
    print("OK: e-mail enviado para", sys.argv[1], "(se não aparecer, olhe a caixa de spam).")
except emailer.EmailErro as e:
    sys.exit(f"FALHOU: {e}")
