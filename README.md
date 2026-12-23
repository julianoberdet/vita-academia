# GymControl

Sistema de gestão para academias, desenvolvido do zero, do banco de dados à interface.

O GymControl centraliza o cadastro de alunos, professores, planos e pagamentos, com áreas separadas para administrador, professor e aluno, autenticação segura e regras de negócio para o controle financeiro da academia.

## Funcionalidades

### Administrador
- Cadastro, edição e exclusão de alunos, professores e planos
- Controle de pagamentos, com baixa, estorno e geração automática do próximo vencimento
- Dashboard com alunos ativos, vencimentos do dia, valores pendentes, atrasados e recebidos
- Relatórios financeiros e de alunos por plano
- Configurações da academia
- Geração de código de primeiro acesso para alunos e professores
- Vita, assistente virtual que responde perguntas consultando o banco de dados

### Professor
- Visualização somente dos próprios alunos
- Criação e exclusão dos treinos que ele mesmo montou

### Aluno
- Visualização do próprio plano e professor
- Histórico de pagamentos e situação de cada vencimento
- Treinos montados pelo professor

## Segurança

- Cadastro manual, feito pela recepção, sem cadastro público
- Primeiro acesso por código temporário enviado a partir do e-mail cadastrado
- Senhas e códigos salvos somente com hash bcrypt
- Código de primeiro acesso válido por 3 dias
- Código de recuperação de senha válido por 10 minutos
- Bloqueio do código após 5 tentativas erradas
- Trava contra pedidos repetidos de recuperação de senha
- Token JWT em cookie HttpOnly, inacessível ao JavaScript
- Sessão com expiração de 30 minutos
- Logout com remoção do cookie no servidor
- Permissões conferidas no banco de dados a cada requisição
- Cada perfil recebe somente os dados necessários para a sua tela
- Respostas padronizadas no login e na recuperação de senha, sem expor e-mails cadastrados

## Regras de negócio

- Baixa de pagamento gera automaticamente o próximo vencimento conforme a duração do plano
- Estorno remove o vencimento gerado, sem cobrança duplicada
- Pagamento pago não pode ser excluído, somente estornado
- Plano com alunos vinculados não pode ser excluído
- E-mail já vinculado a outro login é barrado no cadastro
- Excluir aluno ou professor também remove o login dele
- Professor só acessa os alunos e treinos dele
- Aluno só acessa os próprios dados

## Stack

### Linguagens
- Python
- JavaScript
- HTML5
- CSS3
- SQL

### Front-end
- JavaScript puro, sem framework
- Fetch API

### Back-end
- FastAPI
- Uvicorn

### Banco de dados
- MySQL

### Bibliotecas
- SQLAlchemy
- MySQL Connector/Python
- Pydantic
- python-jose
- Passlib com bcrypt
- python-dotenv

### Ferramentas
- Git e GitHub
- VS Code

## Estrutura do projeto

    app/            Regras de autenticação, schemas e assistente Vita
    frontend/       Telas do administrador e login
    frontend/css/   Estilos
    frontend/js/    Scripts separados por página
    frontend/pasta_aluno/      Área do aluno
    frontend/pasta_professor/  Área do professor
    main.py         Rotas da API

## Como rodar localmente

1. Clone o repositório
2. Crie e ative um ambiente virtual
3. Instale as dependências:

    pip install -r requirements.txt

4. Crie um arquivo .env na raiz do projeto:

    DATABASE_URL=mysql+mysqlconnector://usuario:senha@localhost:3306/nome_do_banco
    SECRET_KEY=sua_chave_secreta

5. Inicie o servidor:

    uvicorn main:app --reload

6. Acesse http://127.0.0.1:8000

