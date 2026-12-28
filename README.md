# GymControl

Sistema de gestão para academias, desenvolvido do zero, do banco de dados à interface.

O GymControl centraliza o cadastro de alunos, professores, planos e pagamentos, com áreas separadas para administrador, professor e aluno, autenticação segura e regras de negócio para o controle financeiro da academia.

🔗 **Sistema no ar:** https://gymcontrol.up.railway.app/

## 📸 Telas do sistema

### Dashboard do administrador
![Dashboard do administrador](docs/dashboard-admin.jpeg)

### Controle de pagamentos
![Controle de pagamentos](docs/pagamentos-admin.jpeg)

### Área do aluno
![Área do aluno](docs/area-aluno.jpeg)

### Área do professor
![Área do professor](docs/area-professor.jpeg)

## Funcionalidades

### Administrador
- Cadastro, edição e exclusão de alunos, professores e planos
- Controle de pagamentos, com baixa, estorno e geração automática do próximo vencimento
- Dashboard com alunos ativos, vencimentos do dia, valores pendentes, atrasados e recebidos
- Relatórios financeiros e de alunos por plano
- Configurações da academia
- Geração de código de primeiro acesso para alunos e professores

### Professor
- Visualização somente dos próprios alunos
- Criação e exclusão dos treinos que ele mesmo montou

### Aluno
- Visualização do próprio plano e professor
- Histórico de pagamentos e situação de cada vencimento
- Treinos montados pelo professor

### Vita, assistente virtual
Assistente que responde perguntas consultando o banco de dados, separada por cargo. Quem decide o que cada um pode ver é o back-end, pelo usuário logado:
- **Admin:** pergunta quem está devendo e quanto já entrou
- **Aluno:** só sobre os próprios pagamentos, treino e professor
- **Professor:** só sobre os próprios alunos, sem acesso a dados financeiros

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

| Categoria | Tecnologias |
| --- | --- |
| Linguagens | Python, JavaScript, HTML5, CSS3, SQL |
| Front-end | JavaScript puro, sem framework, Fetch API |
| Back-end | FastAPI, Uvicorn |
| Banco de dados | MySQL |
| Bibliotecas | SQLAlchemy, MySQL Connector/Python, Pydantic, python-jose, Passlib com bcrypt, python-dotenv, requests |
| Ferramentas | Git, GitHub, VS Code, Railway, Brevo |

## Estrutura do projeto

```
app/                        Regras de autenticação, schemas e assistente Vita
frontend/                   Telas do administrador e login
frontend/css/               Estilos
frontend/js/                Scripts separados por página
frontend/pasta_aluno/       Área do aluno
frontend/pasta_professor/   Área do professor
docs/                       Prints do sistema
main.py                     Rotas da API
criar_admin.py              Script para criar o primeiro administrador
```

## Como rodar localmente

1. Clone o repositório:
```bash
git clone https://github.com/julianoberdet/vita-academia.git
cd vita-academia
```

2. Crie e ative um ambiente virtual:
```bash
python -m venv venv
venv\Scripts\activate
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

4. Crie um arquivo `.env` na raiz do projeto:
```env
DATABASE_URL=mysql+mysqlconnector://usuario:senha@localhost:3306/nome_do_banco
SECRET_KEY=sua_chave_secreta
```

5. Crie o primeiro administrador pelo terminal:
```bash
python criar_admin.py
```
O script pede nome, e-mail e senha. A senha é digitada sem aparecer na tela e salva somente com hash bcrypt. Esse é o único cadastro de admin do sistema, não existe cadastro público.

6. Inicie o servidor:
```bash
uvicorn main:app --reload
```

7. Acesse http://127.0.0.1:8000