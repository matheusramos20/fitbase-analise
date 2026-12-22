# Guia: dashboard do fitbase no Power BI

Este guia monta, passo a passo, um relatório no **Power BI Desktop** ligado ao PostgreSQL do projeto,
com o **usuário só de leitura** (`fit_leitura`). A ideia é você construir com as próprias mãos: cada passo
explica o que está fazendo e por quê, e no fim há números para conferir se deu tudo certo.

Tempo estimado: 1h30 a 2h na primeira vez.

---

## 0. Antes de começar

1. **Instale o Power BI Desktop** (gratuito, só para Windows): abra a **Microsoft Store**, procure
   "Power BI Desktop" e instale. Pela Store ele se atualiza sozinho.
2. **Suba o banco:** abra o Docker Desktop e, na pasta do projeto, rode `docker compose up -d`.
3. **Confira o usuário só de leitura:** `python -m src.criar_usuario_leitura` deve listar 8 views,
   entre elas `vw_bi_treinos`, `vw_bi_exercicios` e `vw_bi_series`.
4. **Tenha a senha à mão:** ela está no `.env`, na linha `DB_READ_PASSWORD` (abra no VS Code). Não cole a
   senha em nenhum arquivo do projeto.
5. No Power BI: **Arquivo → Opções e configurações → Opções**:
   - **Configurações regionais** (em "Arquivo atual"): *Português (Brasil)*, para vírgula decimal e meses em português.
   - **Carregamento de dados**: desmarque **Data/hora automática**. Vamos criar o nosso próprio calendário,
     e a opção automática cria tabelas de data escondidas para cada coluna de data.

---

## 1. Conectar ao PostgreSQL

1. **Página Inicial → Obter dados → Mais... → Banco de dados PostgreSQL → Conectar.**
2. Preencha:
   - **Servidor:** `localhost:5433` (a porta do Docker; a 5432 é do PostgreSQL do Windows)
   - **Banco de dados:** `fitbase`
   - **Modo de Conectividade de dados:** **Importar**
3. Credenciais: aba **Banco de dados**, usuário `fit_leitura`, senha do `.env`.
4. **Se aparecer um aviso de que não foi possível usar uma conexão criptografada**, aceite conectar sem
   criptografia. O PostgreSQL do Docker não tem SSL configurado, e aqui o tráfego não sai do seu computador.
   Na nuvem (Neon, Supabase) isso muda: lá a conexão **tem** que ser criptografada.
5. No **Navegador**, marque só as três views de BI: `vw_bi_treinos`, `vw_bi_exercicios`, `vw_bi_series`.
   Clique em **Transformar Dados** (não em Carregar) para conferir os tipos primeiro.

> **Importar × DirectQuery.** *Importar* copia os dados para dentro do arquivo do Power BI: os gráficos ficam
> rápidos e as fórmulas DAX funcionam sem limitação, mas os dados só mudam quando você clica em **Atualizar**.
> *DirectQuery* consulta o banco a cada clique: dado sempre atual, porém mais lento e com restrições no DAX.
> Com 2 mil linhas, Importar é a escolha óbvia. DirectQuery faz sentido com bases enormes ou que mudam o
> tempo todo.

---

## 2. Conferir os tipos no Power Query

O Power Query é a etapa de "preparar os dados" (o T do ETL) dentro do Power BI. Para cada consulta, confira
o ícone ao lado do nome da coluna:

| Consulta | Coluna | Tipo esperado |
|---|---|---|
| vw_bi_treinos | `data` | **Data** (não Data/Hora) |
| vw_bi_treinos | `treino_id`, `duracao_min` | Número inteiro |
| vw_bi_series | `peso_kg`, `volume`, `e1rm` | Número decimal |
| vw_bi_series | os ids, `numero_serie`, `repeticoes` | Número inteiro |

Se algum estiver errado, clique no ícone e troque. Depois: **Fechar e Aplicar**.

> Por que não limpar os dados aqui? Porque a limpeza já foi feita antes, na carga e nas views do banco.
> Regra boa: transformar o mais perto possível da origem. O Power Query fica só com ajustes de tipo.

---

## 3. Criar a tabela de calendário (DAX)

Toda análise por tempo no Power BI depende de uma **tabela de datas** contínua (todo dia, sem buracos). É
ela que permite comparar com o mês anterior, por exemplo.

**Modelagem → Nova tabela**, e cole:

```dax
Calendario =
VAR Inicio = MIN ( vw_bi_treinos[data] )
VAR Fim = MAX ( vw_bi_treinos[data] )
RETURN
    ADDCOLUMNS (
        CALENDAR ( DATE ( YEAR ( Inicio ), MONTH ( Inicio ), 1 ), EOMONTH ( Fim, 0 ) ),
        "Ano", YEAR ( [Date] ),
        "Mês nº", YEAR ( [Date] ) * 100 + MONTH ( [Date] ),
        "Mês", FORMAT ( [Date], "mmm/yy", "pt-BR" ),
        "Dia da semana nº", WEEKDAY ( [Date], 2 ),
        "Dia da semana", FORMAT ( [Date], "ddd", "pt-BR" )
    )
```

Depois:

1. Selecione a tabela **Calendario → Ferramentas de tabela → Marcar como tabela de datas**, coluna `Date`.
2. Clique na coluna **Mês → Classificar por coluna → Mês nº**. Sem isso, os meses saem em ordem
   alfabética (abr, ago, dez...).
3. Faça o mesmo com **Dia da semana**, classificando por **Dia da semana nº**.

> O calendário começa no dia 1 do primeiro mês e termina no último dia do último mês, para que as
> comparações "mês contra mês" sempre peguem meses completos.

---

## 4. Relacionamentos: o modelo estrela

Vá para a **Exibição de modelo** (o ícone com três tabelas ligadas, à esquerda) e crie os relacionamentos
arrastando uma coluna sobre a outra:

| De (lado 1) | Para (lado muitos) | Cardinalidade | Direção do filtro |
|---|---|---|---|
| `Calendario[Date]` | `vw_bi_treinos[data]` | 1 : muitos | Única |
| `vw_bi_treinos[treino_id]` | `vw_bi_series[treino_id]` | 1 : muitos | Única |
| `vw_bi_exercicios[exercicio_id]` | `vw_bi_series[exercicio_id]` | 1 : muitos | Única |

O Power BI pode ter criado algum sozinho: confira, e apague o que não estiver na tabela.

```
Calendario ──1:N──► vw_bi_treinos ──1:N──► vw_bi_series ◄──N:1── vw_bi_exercicios
```

> **Por que estrela?** `vw_bi_series` é a **fato**: cada linha é um evento que se mede (uma série, com peso,
> repetições, volume). As outras são **dimensões**: o contexto pelo qual você filtra (quando, qual exercício,
> qual grupo). O filtro "anda" do lado 1 para o lado muitos: escolher um mês filtra os treinos daquele mês,
> que filtram as séries daqueles treinos. Escolher um exercício filtra as séries, mas **não** os treinos, e
> é por isso que a duração média não muda quando você filtra por exercício (duração de um exercício não
> existe nos dados).

Esconda das listas os campos que só servem para ligar tabelas (botão direito → **Ocultar na exibição de
relatório**): os ids em `vw_bi_series` e `Mês nº` / `Dia da semana nº` no calendário.

---

## 5. Medidas (DAX)

Uma **medida** é uma fórmula que o Power BI calcula na hora, respeitando os filtros de cada gráfico. É
diferente de uma **coluna calculada**, que é calculada uma vez por linha e guardada. Regra prática: o que
você soma, conta ou tira média nos gráficos vira **medida**.

Crie uma tabela só para guardar as medidas (**Página Inicial → Inserir dados**, nome `_Medidas`, OK) e,
com ela selecionada, use **Nova medida** para cada fórmula abaixo:

```dax
Treinos = DISTINCTCOUNT ( vw_bi_series[treino_id] )

Séries = COUNTROWS ( vw_bi_series )

Volume = SUM ( vw_bi_series[volume] )

Duração média (min) = AVERAGE ( vw_bi_treinos[duracao_min] )

Séries por treino = DIVIDE ( [Séries], [Treinos] )

Semanas no período =
DIVIDE ( DATEDIFF ( MIN ( vw_bi_treinos[data] ), MAX ( vw_bi_treinos[data] ), DAY ) + 1, 7 )

Treinos por semana = DIVIDE ( [Treinos], [Semanas no período] )

1RM estimado (kg) = MAX ( vw_bi_series[e1rm] )

Carga máxima (kg) = MAX ( vw_bi_series[peso_kg] )

Volume mês anterior =
CALCULATE ( [Volume], DATEADD ( Calendario[Date], -1, MONTH ) )

Variação vs mês anterior =
DIVIDE ( [Volume] - [Volume mês anterior], [Volume mês anterior] )
```

Formate cada medida em **Ferramentas de medida**: casas decimais (1 para Treinos por semana, Séries por
treino e Duração; 0 para Volume) e **Porcentagem** para a Variação.

Três ideias de DAX que valem a pena entender (e que caem em entrevista):

- **`DIVIDE` em vez de `/`**: devolve vazio em vez de erro quando o divisor é zero (um mês sem treino, por
  exemplo).
- **`CALCULATE`**: a função mais importante do DAX. Ela calcula uma medida **mudando o filtro**. Em
  `Volume mês anterior`, o filtro "fevereiro" vira "janeiro" antes de somar.
- **A média depende da tabela**: `Duração média` usa `vw_bi_treinos` (uma linha por treino). Se usasse uma
  coluna repetida em cada série, os treinos com mais séries pesariam mais e o resultado daria 69 min em vez
  de 66. Este erro aconteceu de verdade na preparação deste guia.

---

## 6. Páginas do relatório

### Página 1: Visão geral

- **Cartões** (visual "Cartão"): Treinos, Treinos por semana, Duração média (min), Séries por treino, Volume.
- **Gráfico de colunas**: eixo X `Calendario[Mês]`, eixo Y `Treinos`. Ative os **rótulos de dados**.
- **Gráfico de colunas empilhadas**: eixo X `Calendario[Mês]`, eixo Y `Volume`, legenda
  `vw_bi_exercicios[grupo_muscular]`.
- **Segmentação de dados** (o filtro na tela): `Calendario[Date]`, estilo "Entre". Teste arrastar o período:
  todos os visuais da página mudam juntos.

### Página 2: Progressão

- **Segmentação** `vw_bi_exercicios[grupo_muscular]` e outra `vw_bi_exercicios[exercicio]`. Na segunda, ative
  **Seleção única** nas configurações.
- **Gráfico de linhas**: eixo X `vw_bi_treinos[data]`, eixo Y `1RM estimado (kg)` e `Carga máxima (kg)`.
  Em **Análise** (a lupa no painel de formatação), adicione uma **Linha de tendência**.
- **Cartões**: 1RM estimado (kg), Carga máxima (kg), Treinos (vira "sessões" com o exercício filtrado).

### Página 3: Mapa de volume

- **Matriz**: linhas `vw_bi_exercicios[grupo_muscular]`, colunas `Calendario[Mês]`, valores `Volume`.
  Em **Formatação condicional → Cor da tela de fundo**, use uma escala de cores: vira um mapa de calor
  em que dá para ver de relance quais grupos você treinou mais em cada mês.
- **Gráfico de colunas** com `Calendario[Mês]` e `Variação vs mês anterior`, para ver em que meses o volume
  subiu ou caiu.

Dica de acabamento: use as mesmas cores por grupo do dashboard em Streamlit (estão em `dashboard/dados.py`,
`CORES_GRUPO`). Num gráfico com legenda por grupo: **Formatar → Colunas → Cores**.

---

## 7. Conferir os números

Um relatório só vale se os números baterem com a fonte. Sem filtros, o resultado deve ser:

| Medida | Valor esperado |
|---|---|
| Treinos | 146 |
| Séries | 2.134 |
| Volume | 911.383 |
| Duração média (min) | 66,3 |
| Séries por treino | 14,6 |
| Treinos por semana | 3,9 |
| Volume de Pernas | 516.634 (o maior grupo) |
| jan/26 | 23 treinos e volume 164.835 |
| fev/26 | 14 treinos, volume 87.215, variação de **−47,1%** contra janeiro |
| Agachamento Hack | 1RM estimado de 196,0 kg e carga máxima de 140 kg |

Sobre o Agachamento Hack: o dashboard em Streamlit mostra **183,6 kg** porque lá o "1RM atual" é a **média
das 3 últimas sessões** (para suavizar um dia muito bom). Aqui a medida é o **máximo** do período. As duas
estão certas; são perguntas diferentes. Se quiser a versão do Streamlit, é um bom desafio de DAX (dica:
`TOPN` com as 3 datas mais recentes e `AVERAGEX`).

Se algum número não bater, os suspeitos mais comuns são: relacionamento faltando ou na direção errada,
tipo de coluna errado no Power Query, ou a medida usando a tabela errada.

---

## 8. Salvar e mostrar no portfólio

1. Salve como `powerbi/fitbase.pbix`. O arquivo guarda os dados importados (os mesmos dos CSVs que já
   estão no repositório), mas **não guarda a senha**: as credenciais ficam no seu Windows.
2. Tire prints das 3 páginas e salve em `assets/` (ex.: `powerbi_visao_geral.png`).
3. Opcional: **Arquivo → Exportar → Exportar para PDF**, para quem não tem Power BI ver o relatório.
4. Publicar no Power BI Service (versão web) costuma exigir conta de trabalho ou escola, não Gmail. Para o
   portfólio, o `.pbix` mais os prints no README bastam.

Depois de uma carga nova (`python -m src.carregar_dados`), abra o `.pbix` e clique em **Atualizar**.

---

## 9. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| "Connection refused" / não conecta | Docker Desktop fechado | Abra o Docker e rode `docker compose up -d` |
| Senha recusada | Senha diferente da do `.env` | Rode `python -m src.criar_usuario_leitura` de novo (ele reaplica a senha do `.env`) |
| "permission denied for table" | Selecionou uma tabela, não uma view | Use só as `vw_bi_*`: o `fit_leitura` não enxerga as tabelas, de propósito |
| View nova não aparece | Usuário sem permissão na view nova | Rode `python -m src.criar_usuario_leitura` |
| Meses fora de ordem | Faltou "Classificar por coluna" | Passo 3, item 2 |
| Gráfico com um valor só para tudo | Relacionamento faltando | Passo 4 |
| Trocar a senha salva | Credencial guardada no Windows | **Arquivo → Opções e configurações → Configurações da fonte de dados → Editar Permissões** |

---

## 10. Para explicar numa entrevista

- **"Por que views de BI separadas?"** Para entregar um modelo estrela pronto (fato de séries, dimensões de
  treino e exercício) e manter a regra de negócio, como o 1RM de Epley, no banco, num lugar só. Streamlit e
  Power BI calculam o 1RM do mesmo jeito porque os dois leem a mesma view.
- **"Por que usuário só de leitura?"** Princípio do menor privilégio: o relatório só precisa ler, então não
  tem permissão de alterar nada, nem de ver as tabelas.
- **"Importar ou DirectQuery?"** Importar: base pequena, que muda pouco, e DAX completo.
- **"Medida ou coluna calculada?"** Medida para agregações que reagem a filtros; coluna para atributos de
  cada linha (como o mês no calendário).
- **"O que o CALCULATE faz?"** Calcula uma expressão num contexto de filtro modificado (ex.: mês anterior).
- **"Streamlit ou Power BI?"** Streamlit: flexível, em Python, bom para lógica própria (como a regra "pronto
  para subir?"). Power BI: rápido de montar, padrão em empresas, usuários de negócio exploram sozinhos.
  Saber os dois mostra que você escolhe a ferramenta pelo público.
