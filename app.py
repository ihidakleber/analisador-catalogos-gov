from flask import Flask, render_template, request, jsonify
import requests
import sqlite3
import time
import statistics

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect('services.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search')
def search():
    query = request.args.get('query', '')
    if not query or len(query) < 3: return jsonify([])
    conn = get_db_connection()
    search_term = f"%{query}%"
    results = conn.execute('SELECT id, nome FROM servicos WHERE nome LIKE ? ORDER BY nome LIMIT 100', (search_term,)).fetchall()
    conn.close()
    services = [{'code': row['id'], 'name': row['nome']} for row in results]
    return jsonify(services)

@app.route('/visualize')
def visualize():
    return render_template('visualize.html')

# ROTA DE API ATUALIZADA para lidar com a nova estrutura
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