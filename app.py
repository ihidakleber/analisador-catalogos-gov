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
    """
    Endpoint de API que retorna os filhos de um nó específico da hierarquia.
    Esta função alimenta a árvore de navegação da página /visualize.
    """
    # Log para separar as requisições no terminal
    print("\n" + "="*60)
    print("ROTA /api/children FOI CHAMADA")
    print("="*60)

    node_type = request.args.get('type')
    node_id = request.args.get('id')
    print(f"[LOG Backend] Recebido pedido para node_type='{node_type}', node_id='{node_id}'")

    conn = get_db_connection()
    children = []
    
    query_map = {
        'root': ('secoes', 'secao'), 'secao': ('divisoes', 'divisao'),
        'divisao': ('grupos', 'grupo'), 'grupo': ('classes', 'classe'),
        'classe': ('subclasses', 'subclasse'), 'subclasse': ('servicos', 'servico')
    }

    if node_type in query_map:
        table, child_type = query_map[node_type]
        parent_col = f"{node_type}_id"
        
        sql = f"SELECT id, nome FROM {table}"
        params = ()
        if node_type != 'root':
            sql += f" WHERE {parent_col} = ?"
            params = (node_id,)
        
        print(f"[LOG Backend] Executando SQL: \"{sql}\" com parâmetros: {params}")
        results = conn.execute(sql, params).fetchall()
        print(f"[LOG Backend] Consulta ao banco de dados retornou {len(results)} resultados.")

        for row in results:
            has_children = (child_type != 'servico')
            children.append({
                'id': row['id'], 'nome': row['nome'], 'type': child_type,
                'has_children': has_children 
            })

    conn.close()
    print(f"[LOG Backend] Enviando {len(children)} filhos para o frontend.")
    print("="*60 + "\n")
    return jsonify(children)


@app.route('/inspect')
def inspect_page():
    """Renderiza a página da ferramenta de inspeção."""
    return render_template('inspect.html')

@app.route('/api/inspect')
def inspect_api_item():
    """
    Recebe um tipo e ID, chama a API externa e retorna o resultado.
    Exemplo: /api/inspect?type=grupo&id=541
    """
    item_type = request.args.get('type')
    item_id = request.args.get('id')

    if not item_type or not item_id:
        return jsonify({"error": "Tipo e ID são obrigatórios."}), 400

    # Mapeia o tipo do item para o endpoint e o nome do parâmetro da API
    endpoint_map = {
        'secao': ('/modulo-servico/1_consultarSecaoServico', 'codigoSecao'),
        'divisao': ('/modulo-servico/2_consultarDivisaoServico', 'codigoDivisao'),
        'grupo': ('/modulo-servico/3_consultarGrupoServico', 'codigoGrupo'),
        'classe': ('/modulo-servico/4_consultarClasseServico', 'codigoClasse'),
        'subclasse': ('/modulo-servico/5_consultarSubClasseServico', 'codigoSubclasse'),
        'servico': ('/modulo-servico/6_consultarItemServico', 'codigoServico')
    }

    if item_type not in endpoint_map:
        return jsonify({"error": "Tipo de item inválido."}), 400

    endpoint, param_name = endpoint_map[item_type]
    params = {param_name: item_id}
    
    # Para todos os tipos, exceto secao, pedimos os itens ativos
    if item_type != 'secao':
        status_param = f"status{item_type.capitalize()}"
        if item_type == 'servico': status_param = "statusServico" # Exceção para serviço
        params[status_param] = True

    data = api_get_prices(endpoint, params) # Reutilizando nossa função de chamada de API
    
    if data and data.get('resultado'):
        # Retorna o primeiro item encontrado, que é o que queremos
        return jsonify(data['resultado'][0])
    else:
        return jsonify({"error": f"Nenhum item do tipo '{item_type}' encontrado com o ID '{item_id}'."}), 404

@app.route('/api/add_item', methods=['POST'])
def add_item_to_db():
    """Recebe os dados de um item inspecionado e salva no banco de dados, incluindo a data de atualização."""
    data = request.json
    item_type = data.get('type')
    item_data = data.get('itemData')
    update_time = item_data.get('dataHoraAtualizacao') # Pega a data do payload

    if not item_type or not item_data or not update_time:
        return jsonify({"success": False, "message": "Dados incompletos."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Usamos INSERT OR REPLACE para inserir ou atualizar o registro se ele já existir
        if item_type == 'secao':
            cursor.execute("INSERT OR REPLACE INTO secoes (id, nome, data_atualizacao) VALUES (?, ?, ?)", 
                           (item_data['codigoSecao'], item_data['nomeSecao'], update_time))
        elif item_type == 'divisao':
            cursor.execute("INSERT OR REPLACE INTO divisoes (id, nome, secao_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                           (item_data['codigoDivisao'], item_data['nomeDivisao'], item_data['codigoSecao'], update_time))
        elif item_type == 'grupo':
            cursor.execute("INSERT OR REPLACE INTO grupos (id, nome, divisao_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                           (item_data['codigoGrupo'], item_data['nomeGrupo'], item_data['codigoDivisao'], update_time))
        elif item_type == 'classe':
             cursor.execute("INSERT OR REPLACE INTO classes (id, nome, grupo_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                           (item_data['codigoClasse'], item_data['nomeClasse'], item_data['codigoGrupo'], update_time))
        elif item_type == 'subclasse':
            cursor.execute("INSERT OR REPLACE INTO subclasses (id, nome, classe_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                           (item_data['codigoSubclasse'], item_data['nomeSubclasse'], item_data['codigoClasse'], update_time))
        elif item_type == 'servico':
             cursor.execute("INSERT OR REPLACE INTO servicos (id, nome, secao_id, divisao_id, grupo_id, classe_id, subclasse_id, data_atualizacao) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                           (item_data['codigoServico'], item_data['nomeServico'], item_data.get('codigoSecao'), item_data.get('codigoDivisao'), 
                            item_data.get('codigoGrupo'), item_data.get('codigoClasse'), item_data.get('codigoSubclasse'), update_time))
        else:
            return jsonify({"success": False, "message": "Tipo de item desconhecido."}), 400
        
        conn.commit()
        message = f"Item '{item_type.capitalize()}' com ID {list(item_data.values())[0]} foi salvo com sucesso!"
        return jsonify({"success": True, "message": message})

    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": f"Erro ao salvar no banco: {e}"}), 500
    finally:
        conn.close()

@app.route('/api/services_in_node')
def get_services_in_node():
    """
    Busca todos os serviços contidos dentro de um nó da hierarquia,
    com suporte para paginação e filtragem por nome.
    Ex: /api/services_in_node?type=grupo&id=541&page=1&filter=ponte
    """
    node_type = request.args.get('type')
    node_id = request.args.get('id')
    page = request.args.get('page', 1, type=int)
    search_filter = request.args.get('filter', '').strip()
    page_size = 50 # Quantos itens carregar por vez

    if not node_type or not node_id:
        return jsonify({"error": "Tipo e ID do nó são obrigatórios."}), 400

    conn = get_db_connection()
    
    # Monta a base da consulta SQL
    base_sql = "FROM servicos WHERE {col} = ?".format(col=f"{node_type}_id")
    params = [node_id]
    
    # Adiciona o filtro de texto se ele existir
    if search_filter:
        base_sql += " AND nome LIKE ?"
        params.append(f"%{search_filter}%")

    # Primeiro, executa uma consulta para contar o total de resultados (para a paginação)
    count_sql = f"SELECT COUNT(id) {base_sql}"
    total_services = conn.execute(count_sql, tuple(params)).fetchone()[0]
    total_pages = (total_services + page_size - 1) // page_size

    # Segundo, executa a consulta para buscar a página atual de serviços
    offset = (page - 1) * page_size
    services_sql = f"SELECT id, nome {base_sql} ORDER BY nome LIMIT ? OFFSET ?"
    params.extend([page_size, offset])
    
    results = conn.execute(services_sql, tuple(params)).fetchall()
    services = [{'id': row['id'], 'nome': row['nome']} for row in results]
    
    conn.close()

    return jsonify({
        "services": services,
        "pagination": {
            "currentPage": page,
            "totalPages": total_pages,
            "totalServices": total_services
        }
    })

if __name__ == '__main__':
    app.run(debug=True)