from flask import Flask, render_template, request, jsonify
import sqlite3
import requests # Para fazer chamadas à API de preços
import time
import statistics # Para cálculos de média, mediana, desvio padrão

app = Flask(__name__)

# --- CONFIGURAÇÕES E FUNÇÕES AUXILIARES ---
API_BASE_URL = "https://dadosabertos.compras.gov.br"
API_DELAY = 0.1
MAX_RETRIES = 3

def get_db_connection():
    """Cria uma conexão com o nosso banco de dados local."""
    conn = sqlite3.connect('services.db')
    conn.row_factory = sqlite3.Row
    return conn

def api_get_prices(endpoint, params=None):
    """Função robusta para fazer chamadas à API de Preços do Governo."""
    if params is None: params = {}
    url = f"{API_BASE_URL}{endpoint}"
    attempt = 0
    while attempt < MAX_RETRIES:
        try:
            time.sleep(API_DELAY)
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            # Em caso de erro, não queremos que a aplicação quebre, apenas retornamos None
            print(f"Erro ao chamar API de preços ({url}): {e}")
            attempt += 1
    return None

def fetch_all_price_pages(endpoint, params=None):
    """Busca todos os preços de um item, lidando com a paginação."""
    if params is None: params = {}
    current_page = 1
    all_results = []
    while True:
        params['pagina'] = current_page
        data = api_get_prices(endpoint, params)
        if data and data.get('resultado'):
            all_results.extend(data['resultado'])
            if data.get('paginasRestantes', 0) == 0: break
            current_page += 1
        else: break
    return all_results

# --- ROTAS DA APLICAÇÃO ---

@app.route('/')
def index():
    """Renderiza a página principal de busca/análise."""
    return render_template('index.html')

# ROTA DE BUSCA ATUALIZADA (BUSCA POR CÓDIGO OU NOME)
@app.route('/search')
def search():
    """Busca serviços no nosso banco local por código (ID) ou por nome."""
    query = request.args.get('query', '').strip()
    if not query or len(query) < 2:
        return jsonify([])

    conn = get_db_connection()
    
    if query.isdigit():
        # Se a busca for puramente numérica, procura pelo código/ID
        results = conn.execute('SELECT id, nome FROM servicos WHERE id = ?', (int(query),)).fetchall()
    else:
        # Senão, procura pelo nome
        search_term = f"%{query}%"
        results = conn.execute('SELECT id, nome FROM servicos WHERE nome LIKE ? ORDER BY nome LIMIT 50', (search_term,)).fetchall()
        
    conn.close()
    
    services = [{'id': row['id'], 'nome': row['nome']} for row in results]
    return jsonify(services)

# NOVO ENDPOINT DE ANÁLISE DE PREÇOS
@app.route('/api/price_stats/<int:service_id>')
def get_price_stats(service_id):
    # Log para separar as requisições no terminal
    print("\n" + "="*60)
    print(f"INICIANDO ANÁLISE DE PREÇOS PARA O SERVIÇO ID: {service_id}")
    print("="*60)

    all_purchases = fetch_all_price_pages("/modulo-pesquisa-preco/3_consultarServico", {'codigoItemCatalogo': service_id})
    
    if not all_purchases:
        print("[LOG] ERRO: Nenhum dado de preço encontrado na API do governo.")
        return jsonify({"error": "Nenhum dado de preço encontrado para este item."}), 404

    prices = [p['precoUnitario'] for p in all_purchases if p.get('precoUnitario') and p['precoUnitario'] > 0]

    if not prices:
        print("[LOG] ERRO: Nenhum preço válido (maior que zero) encontrado nos dados.")
        return jsonify({"error": "Nenhum preço válido encontrado para os cálculos."}), 404

    # Calcula estatísticas
    mean_val = statistics.mean(prices)
    median_val = statistics.median(prices)
    stdev_val = statistics.stdev(prices) if len(prices) > 1 else 0

    # Define os limites
    limit_inf = mean_val - stdev_val
    limit_sup = mean_val + stdev_val

    # --- LOGS DOS CÁLCULOS PRINCIPAIS ---
    print("\n[LOG] ESTATÍSTICAS CALCULADAS:")
    print(f"  - Total de Preços Válidos: {len(prices)}")
    print(f"  - Média (μ):              {mean_val:,.2f}")
    print(f"  - Desvio Padrão (σ):      {stdev_val:,.2f}")
    print(f"  - LIMITE INFERIOR (μ-σ):  {limit_inf:,.2f}")
    print(f"  - LIMITE SUPERIOR (μ+σ):  {limit_sup:,.2f}\n")


    # Classifica cada compra e prepara os detalhes
    details = []
    print("[LOG] INICIANDO CLASSIFICAÇÃO DE CADA COMPRA:")
    print("-" * 60)
    for p in all_purchases:
        price = p.get('precoUnitario')
        if not price or price <= 0: continue

        # Lógica de classificação
        if price > limit_sup:
            status = 'outlier_alto'
        elif price < limit_inf:
            status = 'outlier_baixo'
        else:
            status = 'dentro'
        
        # --- LOG DETALHADO DA DECISÃO PARA CADA ITEM ---
        print(f"  - Preço: {price:12,.2f} | Status Atribuído: {status}")
        
        details.append({
            "idCompra": p.get('idCompra'),
            "esfera": p.get('esfera'),
            "nomeOrgao": p.get('nomeOrgao'),
            "precoUnitario": price,
            "status": status
        })
    print("-" * 60)
    print("[LOG] Classificação concluída. Enviando dados para o frontend.")
    print("="*60 + "\n")

    # Prepara a resposta final
    stats = {
        "mean": f"R$ {mean_val:,.2f}",
        "median": f"R$ {median_val:,.2f}",
        "stdev": f"R$ {stdev_val:,.2f}",
        "limit_inf": f"R$ {limit_inf:,.2f}",
        "limit_sup": f"R$ {limit_sup:,.2f}",
        "count": len(prices)
    }

    return jsonify({"stats": stats, "details": details})

@app.route('/visualize')
def visualize():
    """A rota do visualizador de hierarquia permanece a mesma."""
    return render_template('visualize.html')

# A API de visualização também não muda
@app.route('/api/children')
def get_children():
    node_type = request.args.get('type')
    node_id = request.args.get('id')
    conn = get_db_connection()
    children = []
    
    query_map = {
        'root': ('secoes', 'secao'), 'secao': ('divisoes', 'divisao'),
        'divisao': ('grupos', 'grupo'), 'grupo': ('classes', 'classe'),
        'classe': ('subclasses', 'subclasse')
    }

    if node_type in query_map:
        table, child_type = query_map[node_type]
        parent_col = f"{node_type}_id"
        
        sql = f"SELECT id, nome FROM {table}"
        if node_type != 'root':
            sql += f" WHERE {parent_col} = ?"
        
        params = (node_id,) if node_type != 'root' else ()
        results = conn.execute(sql, params).fetchall()

        for row in results:
            children.append({'id': row['id'], 'nome': row['nome'], 'type': child_type, 'has_children': True})

    # NOVA LÓGICA: Após buscar os filhos "normais", busca também os serviços diretamente ligados
    parent_col_serv = f"{node_type}_id"
    # Apenas busca serviços se não for a raiz e se não for uma subclasse (que já é o último nível de categoria)
    if node_type != 'root':
        sql_serv = f"""
            SELECT id, nome FROM servicos 
            WHERE {parent_col_serv} = ? 
            AND COALESCE(classe_id, subclasse_id) IS NOT NULL -- Exemplo de filtro para evitar duplicatas, pode ser ajustado
        """
        # A lógica para evitar duplicatas pode ser complexa. Vamos simplificar:
        # Busca serviços cujo pai direto é o nó atual.
        next_level = { 'classe': 'subclasse_id', 'grupo': 'classe_id', 'divisao': 'grupo_id', 'secao': 'divisao_id' }
        
        sql_serv_final = f"SELECT id, nome FROM servicos WHERE {node_type}_id = ?"
        # Adiciona condição para garantir que não tem um filho na hierarquia normal
        if node_type in next_level:
            sql_serv_final += f" AND {next_level[node_type]} IS NULL"
            
        serv_results = conn.execute(sql_serv_final, (node_id,)).fetchall()
        for row in serv_results:
             children.append({'id': row['id'], 'nome': row['nome'], 'type': 'servico', 'has_children': False})

    # Tratamento especial para o último nível (subclasse)
    if node_type == 'subclasse':
        serv_results = conn.execute("SELECT id, nome FROM servicos WHERE subclasse_id = ?", (node_id,)).fetchall()
        for row in serv_results:
             children.append({'id': row['id'], 'nome': row['nome'], 'type': 'servico', 'has_children': False})

    conn.close()
    # Ordena para que as categorias venham antes dos serviços
    children.sort(key=lambda x: x['type'] == 'servico')
    return jsonify(children)

if __name__ == '__main__':
    app.run(debug=True)