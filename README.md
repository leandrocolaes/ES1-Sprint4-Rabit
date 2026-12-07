# Rabit — Sistema de Habit Tracker Gamificado

Aplicação desktop/web local (**100% offline**) desenvolvida para a disciplina de **Engenharia de Software 1** (UFSCar — Prof. André Takeshi Endo).

O **Rabit** ajuda usuários a desenvolverem hábitos saudáveis e organizarem suas rotinas por meio de gamificação: ao concluir tarefas e compromissos, o usuário ganha moedas locais que podem ser trocadas por recompensas personalizadas na Loja. A economia local é protegida por um perfil separado de **Administrador** (autenticado por PIN com hash + salt), evitando trapaças e reforçando a disciplina.

## Equipe

- **Marcos Vinícius da Silva** — 845053
- **Griselda Karen Sillerico Justo** — 820744
- **Rafael Candido da Cruz** — 846980
- **Maria Viviane Lima de Espindola** — 844898
- **Leandro Junio dos Santos Colaes** — 844915

---

## Funcionalidades implementadas

### Aba Tarefas
- **U.01 — Visualizar e ordenar tarefas:** listagem de tarefas com nome, descrição, data/hora de fim (`dd/mm/aaaa HH:mm`), recompensa em moedas, repetição (`Nenhuma`, `Diária`, `Semanal`, `Mensal`), prioridade (`Alta`, `Média`, `Baixa`) e data de criação. Ordenação inicial por **Prioridade**, com alternância para **Prazo** e **Data de criação**.
- **U.02 — Criar tarefa:** modal flutuante com validação de nome obrigatório, prazo não anterior ao momento atual, valores padrão automáticos (`Baixa`, `0` moedas, `Nenhuma`), registro de timestamp de criação, preservação dos campos em caso de erro e bloqueio no modo Administrador.
- **U.03 — Completar tarefa:** conclusão em **transação atômica no SQLite** — credita a recompensa na carteira, remove a tarefa da lista ativa, grava `RegistroConclusao` (indicando se foi concluída no prazo) e registra `TransacaoMoeda` (`GANHO`), atualizando o Dashboard automaticamente.

### Aba Loja
- **U.05 — Acessar a Loja:** exibição dos itens de recompensa ordenados por data de criação (emoji, nome, descrição, custo e quantidade já comprada) junto ao saldo atual de moedas.
- **U.06 — Comprar item:** compra de `X` unidades em **transação atômica** (valida perfil Usuário, quantidade `>= 1` e saldo suficiente; debita carteira, incrementa `quantidade_comprada`, registra `Compra` e `TransacaoMoeda` de `GASTO`), exibindo recibo comemorativo e efeito sonoro.

### Aba Dashboard, Perfis e Economia
- **U.07 — Acessar o Dashboard:** painel interativo com tarefas completadas (dia/semana/mês), tarefas fora do prazo no mês, sequência de dias consecutivos (*streak*), moedas ganhas e gastas por período, metas, filtro por categoria, detalhamento lateral e ranking dos itens mais comprados.
- **U.08 — Criar PIN e pergunta de segurança:** configuração inicial com validação de PIN de 5 dígitos, pergunta (até 50 caracteres) e resposta em palavra única (até 10 caracteres), armazenados exclusivamente como **hash com salt** (RNF-6).
- **Alternância de Perfis (Usuário ↔ Administrador):** permissões polimórficas via `Perfil` (`Usuario` e `Administrador`) controladas por `SessaoPerfil`.
- **A.03 — Alterar saldo de moedas:** permite ao perfil Administrador definir um valor inteiro `>= 0` para o saldo da carteira.

---

## Arquitetura e estrutura do projeto

O código segue separação em camadas (**MVC + DAO + SQLite**, RNF-9):

```text
ES1-Sprint4-Rabit/
├── app.py                   # Factory Flask e registro de rotas HTML e APIs JSON
├── seed.py                  # Popula banco com dados de exemplo e histórico de demonstração
├── requirements.txt         # Dependências Python (Flask)
├── models/                  # Entidades de domínio, enums, exceções, hash e SessaoPerfil
│   ├── entidades.py         # Tarefa, Administrador, Compra, TransacaoMoeda, RegistroConclusao, Meta
│   ├── usuario.py           # Perfil (abstrata) e Usuario
│   ├── carteira.py          # Carteira (crédito, débito e definição de saldo)
│   ├── item.py              # Item da loja
│   ├── recibo_compra.py     # DTO ReciboCompra
│   ├── dashboard.py         # Serviço de agregação de estatísticas do Dashboard
│   ├── sessao_perfil.py     # Controle do perfil ativo (Usuário / Administrador)
│   ├── servico_hash.py      # Geração e verificação de hash com salt (PBKDF2)
│   ├── validador_credenciais.py
│   ├── enums.py             # Prioridade, Repeticao, CriterioOrganizacao, Periodo, Categoria, etc.
│   └── exceptions.py        # Exceções de domínio e persistência
├── dao/                     # Camada de persistência SQLite (BaseDAO e DAOs por entidade)
├── controllers/             # Regras de negócio (Tarefa, Loja, Dashboard, Perfil, PIN, Economia)
├── views/                   # Camada de visualização (RabitView, DashboardView, PerfilView)
├── database/                # Schema SQL, seed inicial e gerenciamento de conexão SQLite
├── templates/               # Templates Jinja2 (base, tarefas, loja, dashboard, erro)
├── static/                  # CSS, JavaScript do Dashboard, logo e sons
└── tests/                   # Testes unitários e de integração (unittest)
```

---

## Como instalar e executar

### 1. Pré-requisitos
- Python **3.10+** (testado em Python 3.14)

### 2. Configurar ambiente virtual e instalar dependências

```bash
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

### 3. (Opcional) Popular o banco com dados de demonstração

```bash
python seed.py            # ~16 semanas de histórico + PIN de demonstração: 12345
python seed.py --vazio    # apenas dados iniciais, SEM PIN (simula primeiro acesso - U.08)
python seed.py --quebra   # cenário de demonstração com quebra de rotina nos últimos 3 dias
```

*(Caso não execute `seed.py`, o `app.py` inicializa automaticamente o schema SQLite e os dados base na primeira execução.)*

### 4. Iniciar a aplicação

```bash
python app.py
```

Acesse no navegador:
- **Tarefas:** `http://127.0.0.1:5000/tarefas`
- **Loja:** `http://127.0.0.1:5000/loja`
- **Dashboard:** `http://127.0.0.1:5000/dashboard`

---

## Principais rotas

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/tarefas` | Lista tarefas ordenadas (`?ordenar_por=PRIORIDADE\|PRAZO\|DATA_CRIACAO`) |
| `POST` | `/tarefas/criar` | Cria nova tarefa (U.02) |
| `POST` | `/tarefas/<id>/completar` | Conclui tarefa de forma atômica e credita moedas (U.03) |
| `GET` | `/loja` | Exibe itens da loja e saldo atual (U.05) |
| `POST` | `/loja/comprar` | Compra `X` unidades de um item de forma atômica (U.06) |
| `GET` | `/dashboard` | Renderiza o painel de estatísticas (U.07) |
| `GET` | `/api/dashboard`, `/api/detalhe` | Dados JSON e detalhamento do Dashboard |
| `GET` / `POST` | `/api/perfil`, `/api/perfil/administrador`, `/api/perfil/usuario` | Consulta e alternância de perfil |
| `POST` | `/api/pin` | Criação de PIN e pergunta de segurança (U.08) |
| `POST` | `/api/economia/saldo` | Redefinição de saldo pelo Administrador (A.03) |

---

## Como rodar os testes automatizados

Com o ambiente virtual ativado, execute toda a suíte:

```bash
python -m unittest discover -s tests -v
```

Ou execute um módulo específico:

```bash
python -m unittest tests/test_tarefas.py -v
python -m unittest tests/test_loja.py -v
python -m unittest tests/test_integracao_dashboard.py -v
```

Os testes utilizam bancos SQLite temporários e cobrem regras de negócio, validações, permissões de perfil, atomicidade/rollback e rotas Flask (25 testes no total).
