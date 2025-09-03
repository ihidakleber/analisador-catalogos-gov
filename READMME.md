# Analisador de Catálogo e Preços de Serviços do Compras.gov.br

Este projeto é uma aplicação web em Python/Flask para consultar e analisar o Catálogo de Serviços do portal Compras.gov.br.

A API de Dados Abertos oficial não possui uma funcionalidade para busca textual de serviços por descrição. Para habilitar essa consulta, esta aplicação sincroniza o catálogo para uma base de dados local (SQLite), permitindo buscas por nome e a subsequente análise de preços praticados.

## Funcionalidades

-   **Base de Dados Local:** Um script (`sync_data.py`) percorre a hierarquia da API do governo para popular um banco de dados relacional (SQLite) com o catálogo de serviços.
-   **Busca Unificada:** A interface principal permite a busca de serviços tanto pelo seu **nome** (busca textual) quanto pelo seu **código**.
-   **Análise Estatística de Preços:** Ao selecionar um serviço, a aplicação consulta a API de Preços e calcula:
    -   Preço Médio.
    -   Preço Mediano.
    -   Limites de Preço (baseado em Média ± 1 Desvio Padrão).
-   **Destaque de Outliers:** Na tabela de detalhes, as compras com preços fora dos limites calculados (outliers) são destacadas visualmente.
-   **Explorador de Catálogo:** Uma interface de duas colunas (Mestre-Detalhe) para navegar na hierarquia do catálogo. A seleção de um nó na árvore (esquerda) exibe os serviços contidos nele (direita), com paginação por scroll infinito.
-   **Ferramenta de Inspeção:** Uma página para consultar os dados de um item específico (serviço, grupo, etc.) via API e inseri-lo ou atualizá-lo no banco de dados local.

## Tecnologias Utilizadas

-   **Backend:** Python
-   **Framework Web:** Flask
-   **Banco de Dados:** SQLite
-   **Frontend:** HTML5, Tailwind CSS, JavaScript
-   **Bibliotecas Python:**
    -   `requests`: Para realizar as chamadas às APIs externas.
    -   `tqdm`: Para a barra de progresso durante a sincronização de dados.

## Instalação e Execução

**1. Clone o Repositório**
```bash
git clone https://github.com/ihidakleber/analisador-catalogos-gov
cd analisador-catalogos-gov
```

**2. Crie e Ative um Ambiente Virtual**
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

**3. Instale as Dependências**
```bash
pip install Flask requests tqdm
```

**4. Sincronize a Base de Dados**
Execute o script para baixar os dados do catálogo.
**Nota:** Este é um processo longo e pode levar muitas horas, dependendo da conexão e da disponibilidade da API.
```bash
python sync_data.py
```

**5. Inicie a Aplicação Web**
```bash
python app.py
```

**6. Acesse a Aplicação**
Abra seu navegador e acesse: `http://127.0.0.1:5000`

## Como Usar

-   **Análise de Preços (Página Inicial):** Utilize a barra de busca para encontrar um serviço por nome ou código. Clique em um item dos resultados para expandir o painel de análise.
-   **Explorador de Catálogo (`/visualize`):** Navegue pela árvore hierárquica na coluna da esquerda. Clique no texto de um item para carregar os serviços contidos nele na coluna da direita.
-   **Ferramenta de Inspeção (`/inspect`):** Digite o código e selecione o tipo de um item para buscar seus detalhes na API do governo e, opcionalmente, adicioná-lo ao banco de dados local.

## Fonte dos Dados

Os dados são obtidos do [Portal de Dados Abertos do Compras.gov.br](https://dadosabertos.compras.gov.br/swagger-ui/index.html).

---
Desenvolvido por **ihidakleber**.