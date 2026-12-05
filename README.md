# MEAJUDAIFCTE
![Descrição da imagem](https://raw.githubusercontent.com/eda2-2026/G23_Grafos_EDA2-2026.2/refs/heads/main/assets/unb.png)



## Aluno

| Matrícula | Aluno |
|-----------|-------|
| 221007715 | Fernanda Santos |


## Sobre o Projeto

O **MEAJUDAIFCTE** é uma plataforma desenvolvida com o objetivo de conectar estudantes da Universidade de Brasília (UnB) que possuem dúvidas em disciplinas específicas a colegas que dominam determinados conteúdos.

A aplicação utiliza conceitos de **Teoria dos Grafos** para representar e explorar as relações entre disciplinas, professores, dúvidas e estudantes ajudantes, facilitando a identificação de possíveis conexões entre quem precisa de ajuda e quem pode oferecê-la.

O projeto busca incentivar a colaboração acadêmica, o compartilhamento de conhecimento e a construção de uma rede de apoio entre os estudantes da instituição.

## Acesso à Plataforma

**Site hospedado:**

[https://ajudaii.vercel.app/#mural]



## Tecnologias e Execução

### Como executar o projeto localmente

1. Clone o repositório.
2. Instale as dependências necessárias.
3. Execute a aplicação.

```bash
pip install -r requirements.txt
python app.py
```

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



## Vídeo Demonstrativo

## Vídeo demonstrativo
<p align="center">

<a href="https://youtu.be/QOoVn4xzPQg">
  <img 
    src="https://img.youtube.com/vi/QOoVn4xzPQg/maxresdefault.jpg"
    width="700"
    alt="Demonstração do projeto"
  >
</a>

<br>

---

**Projeto desenvolvido para a disciplina de Estrutura de Dados 2 (EDA2) – Universidade de Brasília (UnB).**
