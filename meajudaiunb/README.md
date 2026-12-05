# MEAJUDAIUNB · meajudaifcte

<p align="center"><img src="static/icone.svg" width="96" alt="Ícone do meajudaifcte"></p>

## Aluno

| Matrícula | Aluno |
|-----------|-------|
| 221007715 | Fernanda Santos |


## Sobre o Projeto

O **MEAJUDAIUNB** é uma plataforma desenvolvida com o objetivo de conectar estudantes da Universidade de Brasília (UnB) que possuem dúvidas em disciplinas específicas a colegas que dominam determinados conteúdos.

A aplicação utiliza conceitos de **Teoria dos Grafos** para representar e explorar as relações entre disciplinas, professores, dúvidas e estudantes ajudantes, facilitando a identificação de possíveis conexões entre quem precisa de ajuda e quem pode oferecê-la.

O projeto busca incentivar a colaboração acadêmica, o compartilhamento de conhecimento e a construção de uma rede de apoio entre os estudantes da instituição.

## Acesso à Plataforma

**Site hospedado no Vercel:**

[INSIRA AQUI O LINK DO SITE HOSPEDADO]



## Tecnologias e Execução

### Como executar o projeto localmente

1. Clone o repositório.
2. Instale as dependências necessárias.
3. Execute a aplicação.

```bash
pip install -r requirements.txt
python app.py   # abre em http://localhost:5001
```

Copie `.env.example` para `.env` e ajuste `BASE_URL=http://localhost:5001` (usado nos links dos e-mails).

> **Vercel:** o disco é somente leitura, então sem `DATABASE_URL` os dados se perdem a cada reinício. Veja a seção *Banco de dados*.


## Banco de dados

O projeto usa **dois bancos com o mesmo código**, escolhidos pela variável `DATABASE_URL`:

| Situação | Banco | Dados persistem? |
|----------|-------|------------------|
| `DATABASE_URL` vazia | SQLite (`data/meajudaifcte.db`) | Sim, no seu computador |
| `DATABASE_URL=postgresql://...` | PostgreSQL | Sim, em qualquer hospedagem (Vercel, Render...) |

Para publicar na Vercel, crie um banco gratuito em [Neon](https://neon.tech) ou [Supabase](https://supabase.com), copie a *connection string* e cadastre-a como variável de ambiente `DATABASE_URL` no painel da Vercel. As tabelas são criadas sozinhas na primeira execução.

Tabelas: `contatos`, `duvidas`, `respostas`, `assinaturas`, `avaliacoes_prof` e `emails_log`. O rodapé do site mostra qual banco está em uso.

## Modelagem com Grafos

A estrutura da aplicação utiliza um grafo para representar as relações entre os principais elementos do sistema.

### Nós (Vértices)

O grafo é composto pelos seguintes tipos de nós:

- **Disciplina:** representa as disciplinas ofertadas pela universidade.
- **Professor:** representa os docentes responsáveis pelas disciplinas.
- **Dúvida:** representa as dúvidas cadastradas pelos estudantes.
- **Ajudante:** representa os estudantes que podem auxiliar outros colegas, identificados por um número ou ID.

### Arestas

As conexões entre os nós são representadas pelas seguintes arestas:

| Aresta | Relação | Descrição |
|--------|---------|-----------|
| ensina | Professor – Disciplina | Conecta os professores às disciplinas que ministram, com base nas turmas. |
| sobre | Dúvida – Disciplina | Relaciona uma dúvida à disciplina correspondente. |
| ajuda | Ajudante – Disciplina | Conecta um estudante ajudante às disciplinas em que pode oferecer suporte. |

Essa modelagem permite visualizar as relações acadêmicas e identificar conexões relevantes para o processo de aprendizagem colaborativa.

## Imagens do Projeto

<!-- Adicione aqui as imagens da interface da aplicação -->

## Vídeo Demonstrativo

<!-- Adicione aqui o vídeo demonstrativo do projeto -->

---

**Projeto desenvolvido para a disciplina de Estrutura de Dados 2 (EDA2) – Universidade de Brasília (UnB).**
