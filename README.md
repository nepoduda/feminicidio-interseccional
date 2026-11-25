# Feminicídio Interseccional: Monitoramento de Segurança Pública

Pipeline de engenharia e análise de dados em nuvem, a custo zero, sobre violência contra a mulher no Brasil com recorte de raça/cor.

- **Disciplina:** Coud Computing
- **Tema 6:** Monitoramento de Segurança Pública e Feminicídio Interseccional
- **ODS:** 5 (Igualdade de Gênero) e 18 (Igualdade Étnico-Racial)
- **Integrantes:** _(Heverton Fortunato,Igor Ribeiro,Lácio Machado,Maria Eduarda Alexandria,Queiza Sâmylle)_
- **Dashboard online:** _(https://feminicidio-interseccional-uekwgqxyc7axrk3qgyhxhk.streamlit.app/)_

---

## 1. Visão geral

O projeto cruza **três fontes oficiais** para mostrar **onde**, **quando** e **contra quem** a violência contra a mulher se concentra:

| Fonte | Órgão | O que traz | Tem raça/cor? |
|---|---|---|---|
| **SINESP-VDE** | MJSP | Registros policiais de feminicídio e tentativa de feminicídio, por município e dia, 2024 e 2025 | Não |
| **SIM/DataSUS** | Ministério da Saúde | Óbitos femininos por agressão, 2024 e 2025 (preliminar) | **Sim** |
| **SSP-BA** | Secretaria da Segurança Pública da Bahia | Vítimas de estupro por município, 2025 (arquivo fornecido pela docente) | Não |

A interseccionalidade (gênero × raça/cor) vem do SIM, a única fonte com esse campo. O SINESP-VDE e a SSP-BA dão o retrato policial.

**Pergunta central:** quem são as mulheres mortas por agressão e onde esses crimes são registrados?

Resultados que o dashboard evidencia:

- No SIM, mulheres **pretas e pardas somam cerca de 69% (2024) e 68% (2025)** dos óbitos com raça/cor informada.
- O SINESP-VDE registra mais **tentativas** (3.862 em 2024 e 4.188 em 2025) do que **feminicídios** (1.501 e 1.578), e os dois cresceram de 2024 para 2025.
- Na Bahia, em 2025, a SSP-BA registra **4.422 vítimas de estupro**, contra 102 feminicídios e 255 tentativas.

---

## 2. Arquitetura

```mermaid
flowchart LR
    A1["SINESP-VDE<br/>BancoVDE 2024 e 2025<br/>(CSV)"] --> E
    A2["SIM/DataSUS<br/>Mortalidade Geral 2024<br/>e preliminar 2025 (CSV)"] --> E
    A3["SSP-BA<br/>Violência contra a mulher 2025<br/>(XLSX)"] --> E

    E["ETL em Python<br/>notebook bancovde.ipynb<br/>pandas: filtro, tipagem, agregação"] --> C["dados.tratados/<br/>fato_violencia.csv"]
    C --> L["etl/carga.py<br/>SQLAlchemy + psycopg2"]
    L --> DB[("Aiven for PostgreSQL<br/>plano gratuito<br/>tabela fato_violencia")]

    T["Terraform<br/>provider aiven/aiven"] -. provisiona .-> DB

    DB --> D["Dashboard Streamlit<br/>dashboard/app.py"]
    D --> U["Streamlit Community Cloud<br/>link público"]

    S1["Variável de ambiente<br/>AIVEN_PG_URI"] -. credencial local .-> L
    S2["Streamlit Secrets<br/>AIVEN_PG_URI"] -. credencial online .-> D
```

**Fluxo:** os arquivos públicos são tratados no notebook e viram um único CSV padronizado. O `carga.py` envia o CSV ao PostgreSQL da Aiven, provisionado e gerenciado pelo Terraform. O dashboard lê direto do banco.

**Camadas e ferramentas**

| Camada | Ferramenta |
|---|---|
| Ingestão e tratamento | Python, pandas (notebook) |
| Banco de dados | Aiven for PostgreSQL, plano gratuito (1 GB) |
| Infraestrutura como código | Terraform, provider `aiven/aiven` |
| Carga | Python, SQLAlchemy, psycopg2 |
| Visualização | Streamlit e Plotly |
| Hospedagem do dashboard | Streamlit Community Cloud |

**Limite de 1 GB:** o banco recebe apenas dados **agregados** (UF × ano × mês × tipo), com 2.448 linhas. Os arquivos brutos, que somam centenas de MB, ficam fora do banco e do repositório.

---

## 3. Estrutura do repositório

```
.
├── README.md
├── requirements.txt
├── .gitignore
├── .streamlit/
│   └── config.toml                 tema claro do dashboard
├── bancovde.ipynb                  ETL: leitura, filtro, tratamento e consolidação
├── dados.tratados/
│   ├── fato_violencia.csv          tabela final que vai para o banco
│   └── sim_agressao_mulheres_uf_raca.csv
├── VDE2024_2025/
│   └── feminicidio_vde_uf_mes.csv  VDE já tratado (UF × mês)
├── etl/
│   └── carga.py                    cria a tabela e carrega o CSV no PostgreSQL
├── dashboard/
│   └── app.py                      dashboard Streamlit
└── Terraform/
    ├── main.tf                     provider e serviço PostgreSQL
    ├── variables.tf                variáveis (token, projeto, nuvem)
    └── .terraform.lock.hcl         versão travada do provider
```

**Fora do Git** (listados no `.gitignore`): dados brutos (`dados.brutos/`, `BancoVDE*`, `Mortalidade_Geral*`, `.xlsx` da SSP-BA), segredos (`.env`, `secrets.toml`, `terraform.tfvars`) e o estado do Terraform (`*.tfstate`, `.terraform/`).

---

## 4. Pipeline de dados (ETL)

### 4.1 SIM/DataSUS: óbitos femininos por agressão

Entrada: `Mortalidade_Geral_2024.csv` e o arquivo preliminar de 2025 (separador `;`, codificação `latin-1`).

1. Leitura das colunas necessárias, **todas como texto**, para não quebrar com valores vazios.
2. Filtro: `SEXO = 2` (feminino), `TIPOBITO = 2` (óbito não fetal) e `CAUSABAS` na faixa **X85–Y09** (CID-10: agressões).
3. `RACACOR` convertida para texto (Branca, Preta, Amarela, Parda, Indígena). Vazio ou inválido vira `Não informada`.
4. UF obtida dos dois primeiros dígitos de `CODMUNOCOR` (município de **ocorrência**), mapeados para a sigla.
5. Ano e mês extraídos de `DTOBITO` (`ddmmaaaa`).
6. Agregação por UF, ano, mês e raça/cor.

Saída: 1.151 linhas.

### 4.2 SINESP-VDE: feminicídio e tentativa

Entrada: `BancoVDE 2024` e `BancoVDE 2025` (separador `;`, codificação `utf-8-sig`, datas `dd/mm/aaaa`).

1. Leitura com `utf-8-sig` (o arquivo tem BOM, e a primeira coluna `uf` vinha com o nome corrompido).
2. Filtro de `evento` em **Feminicídio** e **Tentativa de feminicídio**.
3. Soma de `total_vitima` por UF, evento, ano e mês.
4. **Grade completa** UF × evento × ano × mês, com zero onde não houve registro, para o gráfico mensal não "pular" meses.
5. Corte dos meses de 2025 posteriores ao último mês com dado (calculado antes da grade). Neste arquivo, o último mês é dezembro, então nada foi cortado.

Saída: 1.296 linhas (27 UFs × 2 eventos × 24 meses).

### 4.3 SSP-BA: estupro (Bahia, 2025)

Entrada: planilha "Violência contra a mulher, Bahia (quantidade de vítimas), jan a dez de 2025", uma linha por município.

1. Localização automática da linha de cabeçalho (a planilha tem brasão e título no topo).
2. Manutenção apenas das linhas cujo `ID` (código IBGE) é numérico, descartando totais e notas. **Conferência: 417 municípios**, que é o total da Bahia.
3. Soma da coluna `ESTUPRO` para o estado: **4.422 vítimas**.
4. Gravação de uma linha com `uf = BA`, `ano = 2025`, `mes = 0` (ano inteiro).

### 4.4 Consolidação e validação

As três saídas são padronizadas no mesmo formato e unidas em `fato_violencia.csv` (**2.448 linhas**: 1.151 + 1.296 + 1).

Verificações feitas antes da carga:

- UFs inválidas: nenhuma.
- Chaves duplicadas: nenhuma.
- Valores negativos: nenhum.
- Último mês de 2025 por fonte: SIM = agosto, VDE = dezembro.
- **Validação cruzada:** a SSP-BA traz, para a Bahia em 2025, **102 feminicídios e 255 tentativas**, e o SINESP-VDE traz **exatamente os mesmos totais**. Isso valida o tratamento e justifica incorporar da SSP-BA **apenas o estupro**, que o VDE não tem. Carregar também feminicídio e tentativa da SSP-BA contaria a Bahia duas vezes.

---

## 5. Modelo de dados

Tabela única no PostgreSQL, em formato fato:

```sql
CREATE TABLE IF NOT EXISTS fato_violencia (
    fonte            TEXT     NOT NULL,
    tipo_ocorrencia  TEXT     NOT NULL,
    uf               CHAR(2)  NOT NULL,
    ano              SMALLINT NOT NULL,
    mes              SMALLINT NOT NULL,
    raca_cor         TEXT     NOT NULL,
    qtd              INTEGER  NOT NULL,
    PRIMARY KEY (fonte, tipo_ocorrencia, uf, ano, mes, raca_cor)
);
```

A chave primária impede linhas duplicadas, e `NOT NULL` garante que não existam valores vazios.

### Dicionário de variáveis (tabela `fato_violencia`)

| Coluna | Tipo | Descrição | Valores |
|---|---|---|---|
| `fonte` | texto | Origem do dado | `SIM`, `SINESP-VDE`, `SSP-BA` |
| `tipo_ocorrencia` | texto | Indicador medido | `Óbito feminino por agressão (proxy)`, `Feminicídio`, `Tentativa de feminicídio`, `Estupro (SSP-BA)` |
| `uf` | char(2) | Sigla da unidade da federação | `AC` a `TO` |
| `ano` | inteiro | Ano do registro | `2024`, `2025` |
| `mes` | inteiro | Mês do registro. **`0` significa ano inteiro** (dado sem detalhe mensal) | `0` a `12` |
| `raca_cor` | texto | Raça/cor da vítima | `Branca`, `Preta`, `Parda`, `Amarela`, `Indígena`, `Não informada`, `Não disponível na fonte` |
| `qtd` | inteiro | Número de óbitos ou vítimas | `≥ 0` |

`Não informada` é o campo em branco do SIM (cerca de 1% dos casos). `Não disponível na fonte` indica que a fonte **não possui** esse campo (VDE e SSP-BA).

### Dicionário das variáveis de origem utilizadas

**SIM/DataSUS**

| Variável | Significado |
|---|---|
| `DTOBITO` | Data do óbito (`ddmmaaaa`) |
| `SEXO` | 1 = masculino, 2 = feminino |
| `RACACOR` | 1 = Branca, 2 = Preta, 3 = Amarela, 4 = Parda, 5 = Indígena |
| `TIPOBITO` | 1 = fetal, 2 = não fetal |
| `CODMUNOCOR` | Código IBGE do município de ocorrência (os 2 primeiros dígitos identificam a UF) |
| `CAUSABAS` | Causa básica do óbito (CID-10). Usada a faixa X85–Y09 |

**SINESP-VDE:** `uf`, `evento`, `data_referencia` (`dd/mm/aaaa`) e `total_vitima` (número de vítimas). As demais colunas (`municipio`, `agente`, `arma`, `faixa_etaria`, `feminino`, `masculino`, `nao_informado`, `total`, `total_peso`, `abrangencia`) não foram usadas.

**SSP-BA:** `ID` (código IBGE do município) e `ESTUPRO` (vítimas no ano). As colunas `FEMINICÍDIO` e `TENTATIVA DE FEMINICÍDIO` foram usadas apenas para a validação cruzada.

---

## 6. Infraestrutura como código (Terraform)

A pasta `Terraform/` descreve o serviço **Aiven for PostgreSQL** do plano gratuito:

```hcl
resource "aiven_pg" "postgres" {
  project                = var.project_name
  cloud_name             = var.cloud_name
  plan                   = "free-1gb"
  service_name           = "projetocloud-db"
  termination_protection = true
}

output "pg_service_uri" {
  value     = aiven_pg.postgres.service_uri
  sensitive = true
}
```

- **Sem chaves no código:** o token da Aiven entra por variável de ambiente (`TF_VAR_aiven_api_token`), nunca em arquivo.
- **`termination_protection = true`** protege o banco contra exclusão acidental.
- A saída `pg_service_uri` é marcada como `sensitive`.
- O `.terraform.lock.hcl` fica versionado para travar a versão do provider.

**Observação sobre a criação do serviço:** o plano gratuito é restrito a poucas regiões e limita a **um serviço PostgreSQL por conta**. Por isso o serviço existente foi incorporado ao Terraform com `terraform import`, e passou a ser descrito e gerenciado como código (um `plan` sem diferenças confirma isso).

---

## 7. Dashboard

Aplicação Streamlit (`dashboard/app.py`) que lê a tabela `fato_violencia` direto do PostgreSQL, com cache de 10 minutos.

**Filtros (barra lateral):** Crime, Ano, Região, UF, Raça/cor da vítima e Período comum às fontes (jan–ago). Por padrão, o país inteiro e os dois anos vêm selecionados.

**Cards:** total no recorte; UF com mais casos; percentual de mulheres negras (pretas + pardas) entre os óbitos do SIM com raça/cor informada.

**Gráficos**

1. Barra horizontal: vítimas por UF.
2. Mapa: concentração por UF (bolhas proporcionais; coordenadas aproximadas do centro de cada estado).
3. Barra vertical: óbitos por raça/cor (SIM), com pretas e pardas em destaque.
4. Linha: vítimas por mês, uma linha por ano.

**Comportamentos especiais**

- Para **Estupro**, que existe só para a Bahia em 2025, o painel troca o ranking por UF e o mapa por um **perfil da Bahia em 2025** (estupro, tentativa e feminicídio lado a lado), e o gráfico mensal é substituído por um aviso (o dado é anual).
- O filtro de raça/cor atua em todo o painel no indicador do SIM. Nos demais crimes, que não têm raça/cor, ele atua só no gráfico de raça/cor, e o painel avisa isso.

---

## 8. Decisões metodológicas e limitações

Estas são as divergências e escolhas do projeto. Elas devem ser lidas junto com qualquer número do dashboard.

1. **O "feminicídio" do SIM é um proxy.** O SIM não tem o campo "feminicídio". Foram usados os óbitos femininos por agressão (CID-10 X85–Y09), prática comum na literatura. Esse número é **maior** que o feminicídio tipificado do SINESP-VDE, e os dois **não devem ser comparados nem somados**.

2. **Raça/cor existe só no SIM.** O SINESP-VDE e a SSP-BA não trazem esse campo. Por isso a análise interseccional se apoia no proxy do SIM, e o gráfico de raça/cor sempre usa essa fonte, independente do crime escolhido.

3. **O SIM de 2025 é preliminar e vai até agosto**, enquanto o VDE cobre o ano inteiro. Por isso o filtro "período comum" (jan–ago) vem ativado por padrão e não se deve comparar o total de 2025 com o de 2024. Para comparar anos, use proporções (como o percentual de mulheres negras) ou os mesmos meses.

4. **As fontes medem coisas diferentes** (óbitos, ocorrências policiais) e **não são somadas.** O painel mostra um indicador por vez.

5. **Estupro cobre apenas a Bahia em 2025.** A base de estupro disponível é a da SSP-BA. Ela é anual (sem mês) e estadual. Por isso não há ranking entre UFs, mapa nem série mensal para esse crime. O SINESP-VDE, no recorte tratado, não traz estupro.

6. **Ligue 180 não foi incorporado.** A fonte tem registros de estupro, mas sem raça/cor, e mede **denúncias**, e não ocorrências nem óbitos. Entraria como mais um número por UF, sem contribuir para o cruzamento interseccional, e exigiria nova modelagem.

7. **O SIM não consta na lista de bases do tema 6 do guia** (que cita SINESP e MJSP). Ele foi acrescentado porque é base aberta governamental e é a única que traz raça/cor, sem a qual não existe recorte interseccional.

8. **Valores absolutos, não taxas.** O ranking por UF reflete também o tamanho da população. Uma comparação justa entre estados exigiria taxas por 100 mil mulheres, o que fica como evolução futura.

9. **Dados dos registros policiais dependem da forma de registro de cada estado**, e podem ser revistos pelos órgãos após a publicação.

10. **Infraestrutura gratuita:** o plano gratuito da Aiven tem 1 GB, desliga serviços sem uso e aceita só um PostgreSQL por conta. Antes de uma demonstração, confira se o serviço está em **Running**.

---

## 9. Como executar

### Pré-requisitos

- Python 3.12 ou superior
- Terraform
- Conta gratuita na Aiven (com um token pessoal) e conta no GitHub e no Streamlit Community Cloud

### 9.1 Instalar dependências

```bash
pip install -r requirements.txt
```

### 9.2 Provisionar o banco (Terraform)

Crie `Terraform/terraform.tfvars` (este arquivo **não é versionado**):

```hcl
project_name = "NOME_DO_PROJETO_NA_AIVEN"
cloud_name   = "NUVEM_ACEITA_PELO_PLANO_GRATUITO"
```

Depois, no PowerShell, a partir da pasta `Terraform`:

```powershell
$env:TF_VAR_aiven_api_token = "SEU_TOKEN"
terraform init
terraform plan
terraform apply
```

Se o serviço já existir na conta, importe-o em vez de criar:

```powershell
terraform import aiven_pg.postgres NOME_DO_PROJETO/projetocloud-db
```

### 9.3 Gerar os dados tratados (opcional)

Os CSVs tratados já estão versionados. Para refazer o ETL, coloque os arquivos brutos em `dados.brutos/` e execute o notebook `bancovde.ipynb`, ajustando os caminhos das células. O resultado é gravado em `dados.tratados/fato_violencia.csv`.

### 9.3 Carregar no banco

Guarde a URI do banco na sessão (a partir da raiz do projeto) e rode a carga:

```powershell
$env:AIVEN_PG_URI = terraform -chdir=Terraform output -raw pg_service_uri
python etl/carga.py
```

Resultado esperado: `Linhas no banco: 2448`. O script apaga as linhas existentes antes de carregar, então pode ser executado mais de uma vez sem duplicar.

### 9.4 Rodar o dashboard localmente

Na mesma janela do terminal (onde `AIVEN_PG_URI` está guardada):

```powershell
streamlit run dashboard/app.py
```

### 9.5 Publicar no Streamlit Community Cloud

1. Envie o repositório ao GitHub.
2. Em share.streamlit.io, clique em **Create app** e informe o repositório, o branch `main` e o arquivo `dashboard/app.py`.
3. Em **Advanced settings**, escolha Python 3.12 e, em **Secrets**, informe:
   ```toml
   AIVEN_PG_URI = "postgres://usuario:senha@host:porta/defaultdb?sslmode=require"
   ```
4. Clique em **Deploy**.

---

## 10. Inspecionar o banco (opcional, DBeaver)

O DBeaver não faz parte do pipeline, mas é útil para ver as tabelas e rodar consultas.

1. **Nova conexão** > PostgreSQL.
2. Preencha **Host**, **Port**, **Database** (`defaultdb`), **Username** e **Password** com os dados da aba **Overview** do serviço no console da Aiven.
3. Na aba **SSL**, ative o SSL em modo `require`.
4. **Test Connection** e, em seguida, execute:

```sql
SELECT fonte, tipo_ocorrencia, ano, SUM(qtd) AS total
FROM fato_violencia
GROUP BY fonte, tipo_ocorrencia, ano
ORDER BY fonte, tipo_ocorrencia, ano;
```

---

## 11. Segurança

- Nenhuma credencial é versionada: token e URI vivem em variáveis de ambiente ou nos Secrets do Streamlit.
- `.gitignore` bloqueia `.env`, `secrets.toml`, `terraform.tfvars`, `*.tfstate` e `.terraform/`. O estado do Terraform pode conter a URI do banco.
- O token da Aiven deve ter prazo curto e ser revogado após a entrega.

---

## 12. Fontes de dados

- **SINESP-VDE (Violência contra a Mulher):** Ministério da Justiça e Segurança Pública, dados abertos.
- **SIM, Sistema de Informações sobre Mortalidade:** Ministério da Saúde / DataSUS.
- **SSP-BA, Violência contra a mulher (quantidade de vítimas):** Secretaria da Segurança Pública da Bahia, fornecido pela docente.
