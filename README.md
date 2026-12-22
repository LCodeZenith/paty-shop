# 🐾 Paty Shop — Sistema de Gestão de Pet Shop

Sistema web full-stack desenvolvido para modernizar a operação do **Paty Shop** (pet shop de bairro localizado no Caju, Rio de Janeiro), substituindo controles manuais por uma plataforma centralizada com **agenda de Banho & Tosa**, **controle de estoque transacional com auditoria**, **cadastro de tutores/pets** e **autenticação segura**.

🔗 **Acesse a aplicação online:** [https://paty-shop.onrender.com](https://paty-shop.onrender.com)  
🧪 **Credenciais de demonstração:** `paty@patyshop.com.br` | Senha: `DemoPaty@2026`

> ⏳ **Nota sobre o primeiro acesso:** Como o projeto está hospedado no plano gratuito do Render, o servidor entra em hibernação após períodos de inatividade. O primeiro carregamento pode levar cerca de **30 a 50 segundos** para acordar a aplicação — depois disso, a navegação é instantânea.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL_%7C_TiDB_Cloud-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![Render](https://img.shields.io/badge/Deploy-Render-46E3B7?style=for-the-badge&logo=render&logoColor=black)

---

## 📸 Visão Geral do Sistema

![Painel Operacional do Paty Shop](docs/dashboard.png)

---

## 🎯 Problema de Negócio Resolvido

Pequenos pet shops de bairro costumam enfrentar três gargalos diários:
1. **Conflito de horários** no agendamento de banho e tosa feitos em papel ou mensagens soltas;
2. **Ruptura de estoque** de rações, antipulgas e itens de alto giro sem alertas prévios;
3. **Perda de histórico dos pets** (alergias, porte, observações de secador/shampoo).

O **Paty Shop** centraliza esses fluxos em uma interface responsiva, pronta para uso tanto no computador do balcão quanto no celular durante o atendimento.

---

## ✨ Funcionalidades Principais

- **Autenticação Segura:** Login com hash de senha (`Werkzeug`), controle de sessão com decorator `@login_required` e queries 100% parametrizadas (proteção contra SQL Injection).
- **Dashboard Operacional:** Indicadores do dia (atendimentos, receita prevista vs. concluída, alertas de reposição) e confirmação rápida de agendamentos via WhatsApp.
- **Agenda de Banho & Tosa:** Cadastro com **validação automática de conflito de horário**, filtros por data/status e atualização rápida de etapa (`Agendado` → `Em andamento` → `Concluído`).
- **Estoque Transacional:** Entradas e saídas protegidas por transação SQL (`SELECT ... FOR UPDATE`, `COMMIT`/`ROLLBACK`) que impede saldo negativo e grava trilha de auditoria em `movimentacoes_estoque`.
- **Clientes & Pets:** Relacionamento `1:N` (um tutor pode ter vários pets) com busca rápida por nome, telefone ou pet.
- **Health Check:** Endpoint `/api/health` validando conectividade com o banco em tempo real para monitoramento em produção.

---

## 🗄️ Modelagem Relacional

```mermaid
erDiagram
    CLIENTES ||--o{ PETS : possui
    PETS ||--o{ AGENDAMENTOS : participa
    SERVICOS ||--o{ AGENDAMENTOS : define
    USUARIOS ||--o{ AGENDAMENTOS : registra
    PRODUTOS ||--o{ MOVIMENTACOES_ESTOQUE : sofre
    USUARIOS ||--o{ MOVIMENTACOES_ESTOQUE : executa
```

---

## 📁 Estrutura do Projeto

```text
paty-shop/
├── app.py                  # Rotas, regras de negócio e autenticação
├── database.py             # Conexão segura com MySQL/TiDB (local e TLS/SSL na nuvem)
├── init_db.py              # Script automatizado para criar tabelas e dados iniciais
├── schema.sql              # DDL completa + seed de demonstração
├── requirements.txt        # Dependências travadas
├── Procfile                # Inicialização com Gunicorn
├── render.yaml             # Blueprint de deploy no Render
├── .env.example            # Modelo de variáveis de ambiente
├── docs/
│   └── dashboard.png       # Capturas de tela do sistema
├── static/
│   ├── css/style.css       # Animações sutis
│   └── js/main.js          # Menu mobile, máscara de telefone e modal de estoque
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── agenda.html
    ├── estoque.html
    ├── clientes.html
    └── servicos.html
```

---

## 🚀 Como Rodar Localmente

### Pré-requisitos
- Python 3.10+
- MySQL 8.0+ rodando localmente (ou uma instância gratuita no TiDB Cloud)

### Passo a passo

```bash
# 1. Clone o repositório
git clone https://github.com/SEU-USUARIO/paty-shop.git
cd paty-shop

# 2. Crie e ative o ambiente virtual
python -m venv venv
# Linux / macOS:
source venv/bin/activate
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure o arquivo .env
cp .env.example .env
# Edite o .env com as credenciais do seu banco MySQL/TiDB

# 5. Crie o banco, tabelas e dados de exemplo automaticamente
python init_db.py

# 6. Execute a aplicação
python app.py
```

Acesse `http://localhost:5000` no navegador.

---

## ☁️ Deploy em Produção (TiDB Cloud + Render)

1. **Banco de Dados (TiDB Cloud Starter):**
   - Crie uma conta gratuita em [tidbcloud.com](https://tidbcloud.com) e crie um cluster **Starter** (compatível com MySQL, sem necessidade de cartão de crédito).
   - Em **Connect**, gere a senha e copie `Host`, `Port` (`4000`), `User`, `Password` e `Database` (`test`).
   - Preencha essas credenciais no seu `.env` local com `DB_SSL=true` e rode `python init_db.py` uma única vez para criar as tabelas e popular os dados iniciais na nuvem.
2. **Servidor Web (Render):**
   - Suba o projeto para o GitHub (o `.gitignore` já protege o `.env` e o `venv/`).
   - No [render.com](https://render.com), crie um **Web Service** conectado ao repositório (ou importe via `render.yaml`) com Start Command `gunicorn app:app --bind 0.0.0.0:$PORT`.
   - Cadastre as variáveis de ambiente (`SECRET_KEY`, `DB_HOST`, `DB_PORT=4000`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=test`, `DB_SSL=true`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`).
   - Após o deploy ficar **Live**, acesse `/api/health` para confirmar `{"status": "ok", "database": "connected"}`.

---

## 🧠 Decisões Técnicas

- **SQL explícito com `PyMySQL`:** Escolhido propositalmente para demonstrar domínio direto de modelagem relacional, `JOIN`s, índices e transações explícitas (`FOR UPDATE`, `COMMIT`, `ROLLBACK`).
- **Banco gerenciado com TLS/SSL:** Conexão segura configurável por variável de ambiente (`DB_SSL=true`), permitindo alternar facilmente entre MySQL local e TiDB Cloud em produção.
- **Segurança por padrão:** Senhas armazenadas apenas com hash (`Werkzeug`), credenciais isoladas via `.env` e todas as queries SQL parametrizadas.
