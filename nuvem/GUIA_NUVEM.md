# Guia: fitbase na nuvem (Neon + Streamlit Community Cloud)

Objetivo: um **link público** do dashboard, que qualquer pessoa (um recrutador, por exemplo) abre no
navegador sem instalar nada. Os dois serviços têm plano gratuito.

```mermaid
flowchart LR
    PC[Seu computador<br/>.env.nuvem<br/>usuário dono do banco] -->|criar_schema<br/>carregar_dados<br/>criar_usuario_leitura| N[(Neon<br/>PostgreSQL gerenciado)]
    N -->|usuário só de leitura<br/>SSL obrigatório| S[Streamlit Community Cloud<br/>dashboard/app.py]
    G[GitHub<br/>fitbase-analise] -->|código| S
    V[Visitante] -->|link público| S
```

**Divisão das credenciais (o ponto mais importante):**

| Onde | Usuário | O que pode fazer |
|---|---|---|
| `.env.nuvem`, só no seu computador | dono do banco (`neondb_owner`) | criar tabelas, carregar dados, criar usuários |
| Secrets do Streamlit Cloud | `fit_leitura` | só `SELECT` nas views |

O app público nunca recebe a senha que grava dados. Se a senha de leitura vazar, quem tiver ela só consegue ler
o que o dashboard já mostra.

Tempo estimado: 40 min a 1h.

---

## 1. Criar o banco no Neon

1. Entre em [neon.com](https://neon.com) e crie a conta (dá para entrar com o GitHub).
2. Crie um projeto:
   - **Nome:** `fitbase`
   - **Versão do PostgreSQL:** 16 (a mesma do Docker, para não ter surpresa)
   - **Região:** uma nos **EUA** (ex.: AWS US East). Quem consulta o banco é o servidor do Streamlit, que
     fica nos EUA; o que importa é o banco estar perto dele, não de você.
3. O banco padrão se chama `neondb` e o usuário dono, `neondb_owner`. Pode manter.
4. Clique em **Connect** e copie os dados da conexão **direta** (sem `-pooler` no endereço). Os scripts de
   criação funcionam melhor sem o pooler, e o dashboard tem pouco acesso, então não precisa dele.

> **Por que Neon?** É PostgreSQL de verdade (o mesmo SQL e as mesmas views), gerenciado: backup, atualização
> e disponibilidade ficam com eles. No plano grátis, o banco **dorme depois de 5 minutos parado** e acorda na
> primeira consulta (leva um instante). Para um portfólio, não tem problema.

---

## 2. Criar o `.env.nuvem`

Na raiz do projeto, crie o arquivo `.env.nuvem` (o `.gitignore` já impede que ele vá para o Git):

```
DB_USER=neondb_owner
DB_PASSWORD=<senha do neondb_owner, copiada do Neon>
DB_HOST=<endereço, ex.: ep-xxxx-xxxx.us-east-1.aws.neon.tech>
DB_PORT=5432
DB_NAME=neondb
DB_SSLMODE=require

DB_READ_USER=fit_leitura
DB_READ_PASSWORD=<senha nova e forte, diferente da do .env local>
```

Para gerar a senha de leitura sem inventar uma:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(24))"
```

Cole a senha direto no arquivo. Não mande em chat, print nem commit.

> `DB_SSLMODE=require` liga a criptografia. O Neon recusa conexões sem SSL: os dados atravessam a internet,
> então precisam ir cifrados. No Docker local não precisa, porque nada sai do seu computador.

---

## 3. Montar o banco na nuvem

No terminal, na pasta do projeto e com o `.venv` ativado:

```powershell
$env:FITBASE_ENV = ".env.nuvem"
```

```powershell
python -m src.criar_schema
```

```powershell
python -m src.carregar_dados
```

```powershell
python -m src.criar_usuario_leitura
```

```powershell
Remove-Item Env:FITBASE_ENV
```

O que cada passo faz:

| Comando | Resultado esperado |
|---|---|
| `$env:FITBASE_ENV = ".env.nuvem"` | Nesta janela do terminal, os scripts passam a usar o `.env.nuvem` |
| `criar_schema` | `ok` para os 4 arquivos de `sql/schema/` e a linha "Banco: neondb em ep-...neon.tech" |
| `carregar_dados` | 54 exercícios, 146 treinos e 2.134 séries inseridos |
| `criar_usuario_leitura` | "Usuário fit_leitura criado: SELECT em 8 views" |
| `Remove-Item Env:FITBASE_ENV` | Volta a usar o `.env` local (Docker). **Não pule:** senão o próximo comando vai para a nuvem |

Confira sempre a linha "Banco: ... em ..." que o `criar_schema` imprime: é ela que diz em qual banco você está
mexendo. Se o banco já tiver dados, o script para e não apaga nada (só apaga com `--recriar`).

**Teste antes de publicar:** rode o dashboard no seu computador, mas lendo do Neon.

```powershell
$env:FITBASE_ENV = ".env.nuvem"; streamlit run dashboard/app.py
```

Se aparecerem os mesmos números do Docker (146 treinos, 3,9 por semana), o banco na nuvem está certo. Feche com
`Ctrl+C` e rode `Remove-Item Env:FITBASE_ENV`.

---

## 4. Publicar no Streamlit Community Cloud

Faça depois do merge desta branch na `main`, para o app usar o código final.

1. Entre em [share.streamlit.io](https://share.streamlit.io) com a sua conta do **GitHub** e autorize o acesso
   ao repositório.
2. **Create app → Deploy a public app from GitHub**:
   - **Repository:** `matheusramos20/fitbase-analise`
   - **Branch:** `main`
   - **Main file path:** `dashboard/app.py`
   - **App URL:** escolha um nome curto, por exemplo `fitbase-analise`
3. **Advanced settings**:
   - **Python version:** 3.13, a mesma do projeto (no mínimo 3.11, que o pandas 3 exige). Não dá para trocar
     depois sem apagar e recriar o app.
   - **Secrets:** cole o bloco abaixo, com os valores do seu `.env.nuvem`, **só a parte de leitura**:

```toml
DB_HOST = "ep-xxxx-xxxx.us-east-1.aws.neon.tech"
DB_PORT = "5432"
DB_NAME = "neondb"
DB_READ_USER = "fit_leitura"
DB_READ_PASSWORD = "<a senha de leitura>"
DB_SSLMODE = "require"
```

4. **Deploy.** A primeira instalação leva alguns minutos.

Por que funciona sem mudar o código:

- O Streamlit Cloud usa o `dashboard/requirements.txt` (a pasta do app tem prioridade sobre a raiz): só 7
  bibliotecas, sem scikit-learn nem Jupyter. A instalação fica mais rápida e o app, mais leve.
- Os secrets de nível raiz viram **variáveis de ambiente**, e o `src/db.py` lê variáveis de ambiente. O mesmo
  código roda no seu computador (com `.env`) e na nuvem (com secrets).
- `DB_USER` e `DB_PASSWORD` (o dono do banco) **não** estão nos secrets. O dashboard só usa `get_engine_leitura()`.

O app público também pode "dormir" depois de um tempo sem visitas. Quem abrir verá um botão para acordá-lo, e
ele volta em alguns segundos.

---

## 5. Depois do deploy

1. Abra o link e confira os números (146 treinos, 3,9 por semana, 66 min).
2. Coloque o link no topo do README e no seu LinkedIn/currículo.
3. Para atualizar os dados depois de novos treinos: exporte do app, rode `python -m src.converter_app` e então
   a carga com `$env:FITBASE_ENV = ".env.nuvem"`. O dashboard guarda as consultas por 10 minutos, então os
   dados novos aparecem em até 10 min.
4. Opcional: o Power BI também conecta no Neon (servidor `ep-...neon.tech`, banco `neondb`, usuário
   `fit_leitura`). Lá a conexão é criptografada, então o aviso de "conexão não criptografada" do guia do Power
   BI não aparece.

---

## 6. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `server does not support SSL` | `DB_SSLMODE=require` apontando para o Docker | Você está com `FITBASE_ENV` errado ou o `.env` local tem `DB_SSLMODE` |
| `SSL connection is required` / conexão recusada no Neon | Falta `DB_SSLMODE=require` | Adicione no `.env.nuvem` e nos secrets |
| `password authentication failed` | Senha copiada errada | Copie de novo no Neon (**Connect**) ou redefina a senha do `neondb_owner` |
| Senha do `fit_leitura` recusada ao criar | Senha fraca para a política do Neon | Gere com o comando do passo 2 |
| App mostra "Faltam variáveis em .env" | Secret faltando ou com nome errado | Confira os 6 nomes do bloco de secrets (Settings → Secrets do app) |
| `ModuleNotFoundError` no app | Biblioteca que não está no `dashboard/requirements.txt` | Adicione a biblioteca lá (não só no requirements da raiz) |
| Primeira abertura lenta | Banco e app acordando | Normal no plano gratuito |

---

## 7. Para explicar numa entrevista

- **"Como você publicou?"** Banco PostgreSQL gerenciado (Neon) e app no Streamlit Community Cloud, com deploy a
  partir do GitHub. A mesma base de código roda local (Docker) e na nuvem; só mudam as variáveis de ambiente
  (configuração fora do código, como recomenda o *12-factor app*).
- **"E a segurança?"** SSL obrigatório; o app público usa um usuário que só lê as views; a senha de escrita
  nunca sai do meu computador; segredos ficam fora do Git (`.env`, `.env.nuvem`, secrets do Streamlit).
- **"Por que não subir o Docker para a nuvem?"** Para um projeto deste tamanho, serviço gerenciado é mais
  simples e barato: não preciso cuidar de servidor, atualização nem backup. Docker continua sendo o ambiente
  de desenvolvimento.
- **"Quais as limitações?"** Plano gratuito: banco e app dormem quando ninguém usa (primeiro acesso mais
  lento), e os dados são atualizados à mão. O próximo passo seria agendar a carga (ex.: GitHub Actions).
