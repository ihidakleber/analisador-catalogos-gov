import requests
import sqlite3
import logging
import time
from tqdm import tqdm

# --- CONFIGURAÇÃO ---
API_BASE_URL = "https://dadosabertos.compras.gov.br"
DB_NAME = 'services.db'
API_DELAY = 0.2
MAX_RETRIES = 3

# --- CONFIGURAÇÃO DOS LOGS ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler("sync.log"),
        logging.StreamHandler()
    ]
)

def setup_database():
    """Cria o esquema do banco de dados com a coluna de data de atualização."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    logging.info("Configurando o banco de dados com a coluna 'data_atualizacao'...")
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Adicionando a coluna data_atualizacao em todas as tabelas de hierarquia
    cursor.execute('''CREATE TABLE IF NOT EXISTS secoes (id INTEGER PRIMARY KEY, nome TEXT, data_atualizacao TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS divisoes (id INTEGER PRIMARY KEY, nome TEXT, secao_id INTEGER, data_atualizacao TEXT, FOREIGN KEY (secao_id) REFERENCES secoes (id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS grupos (id INTEGER PRIMARY KEY, nome TEXT, divisao_id INTEGER, data_atualizacao TEXT, FOREIGN KEY (divisao_id) REFERENCES divisoes (id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS classes (id INTEGER PRIMARY KEY, nome TEXT, grupo_id INTEGER, data_atualizacao TEXT, FOREIGN KEY (grupo_id) REFERENCES grupos (id))''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS subclasses (id INTEGER PRIMARY KEY, nome TEXT, classe_id INTEGER, data_atualizacao TEXT, FOREIGN KEY (classe_id) REFERENCES classes (id))''')
    
    cursor.execute('''DROP TABLE IF EXISTS servicos''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS servicos (
        id INTEGER PRIMARY KEY,
        nome TEXT,
        secao_id INTEGER,
        divisao_id INTEGER,
        grupo_id INTEGER,
        classe_id INTEGER,
        subclasse_id INTEGER,
        data_atualizacao TEXT,
        FOREIGN KEY (secao_id) REFERENCES secoes (id),
        FOREIGN KEY (divisao_id) REFERENCES divisoes (id),
        FOREIGN KEY (grupo_id) REFERENCES grupos (id),
        FOREIGN KEY (classe_id) REFERENCES classes (id),
        FOREIGN KEY (subclasse_id) REFERENCES subclasses (id)
    )''')
    
    conn.commit()
    conn.close()
    logging.info("Banco de dados configurado com sucesso.")

def api_get(endpoint, params=None):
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
            attempt += 1
            logging.warning(f"Erro ao chamar API ({url}): {e}. Tentativa {attempt}/{MAX_RETRIES}.")
            time.sleep(attempt * 2)
    logging.error(f"Falha ao obter dados de {url} após {MAX_RETRIES} tentativas.")
    return None

def fetch_all_pages(endpoint, params=None):
    if params is None: params = {}
    current_page = 1
    all_results = []
    while True:
        params['pagina'] = current_page
        data = api_get(endpoint, params)
        if data and data.get('resultado'):
            all_results.extend(data['resultado'])
            if data.get('paginasRestantes', 0) == 0: break
            current_page += 1
        else: break
    return all_results

def main():
    """Função principal que orquestra a sincronização completa, multinível e com data de atualização."""
    setup_database()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    logging.info("INICIANDO PROCESSO DE SINCRONIZAÇÃO DEFINITIVO (COM DATA DE ATUALIZAÇÃO)")
    
    with tqdm(unit=" serviço", desc="Sincronizando") as pbar:
        try:
            secoes = fetch_all_pages("/modulo-servico/1_consultarSecaoServico")
            for secao in secoes:
                cursor.execute("INSERT OR IGNORE INTO secoes (id, nome, data_atualizacao) VALUES (?, ?, ?)", 
                               (secao['codigoSecao'], secao['nomeSecao'], secao['dataHoraAtualizacao']))
                pbar.set_description(f"Seção: {secao['nomeSecao'][:30]}...")
                
                divisoes = fetch_all_pages("/modulo-servico/2_consultarDivisaoServico", {'codigoSecao': secao['codigoSecao'], 'statusDivisao': True})
                for divisao in divisoes:
                    cursor.execute("INSERT OR IGNORE INTO divisoes (id, nome, secao_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                                   (divisao['codigoDivisao'], divisao['nomeDivisao'], secao['codigoSecao'], divisao['dataHoraAtualizacao']))
                    
                    grupos = fetch_all_pages("/modulo-servico/3_consultarGrupoServico", {'codigoDivisao': divisao['codigoDivisao'], 'statusGrupo': True})
                    for grupo in grupos:
                        cursor.execute("INSERT OR IGNORE INTO grupos (id, nome, divisao_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                                       (grupo['codigoGrupo'], grupo['nomeGrupo'], divisao['codigoDivisao'], grupo['dataHoraAtualizacao']))
                        
                        classes = fetch_all_pages("/modulo-servico/4_consultarClasseServico", {'codigoGrupo': grupo['codigoGrupo'], 'statusGrupo': True})
                        for classe in classes:
                            cursor.execute("INSERT OR IGNORE INTO classes (id, nome, grupo_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                                           (classe['codigoClasse'], classe['nomeClasse'], grupo['codigoGrupo'], classe['dataHoraAtualizacao']))
                            
                            subclasses = fetch_all_pages("/modulo-servico/5_consultarSubClasseServico", {'codigoClasse': classe['codigoClasse'], 'statusSubclasse': True})
                            for subclasse in subclasses:
                                cursor.execute("INSERT OR IGNORE INTO subclasses (id, nome, classe_id, data_atualizacao) VALUES (?, ?, ?, ?)", 
                                               (subclasse['codigoSubclasse'], subclasse['nomeSubclasse'], classe['codigoClasse'], subclasse['dataHoraAtualizacao']))
                                
                                servicos_sub = fetch_all_pages("/modulo-servico/6_consultarItemServico", {'codigoSubclasse': subclasse['codigoSubclasse'], 'statusServico': True})
                                for servico in servicos_sub:
                                    cursor.execute("INSERT OR IGNORE INTO servicos (id, nome, secao_id, divisao_id, grupo_id, classe_id, subclasse_id, data_atualizacao) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", 
                                                   (servico['codigoServico'], servico['nomeServico'], secao['codigoSecao'], divisao['codigoDivisao'], grupo['codigoGrupo'], classe['codigoClasse'], subclasse['codigoSubclasse'], servico['dataHoraAtualizacao']))
                                    pbar.update(1)

                            servicos_cla = fetch_all_pages("/modulo-servico/6_consultarItemServico", {'codigoClasse': classe['codigoClasse'], 'statusServico': True})
                            for servico in servicos_cla:
                                if not servico.get('codigoSubclasse'):
                                    cursor.execute("INSERT OR IGNORE INTO servicos (id, nome, secao_id, divisao_id, grupo_id, classe_id, data_atualizacao) VALUES (?, ?, ?, ?, ?, ?, ?)", 
                                                   (servico['codigoServico'], servico['nomeServico'], secao['codigoSecao'], divisao['codigoDivisao'], grupo['codigoGrupo'], classe['codigoClasse'], servico['dataHoraAtualizacao']))
                                    pbar.update(1)

                        servicos_gru = fetch_all_pages("/modulo-servico/6_consultarItemServico", {'codigoGrupo': grupo['codigoGrupo'], 'statusServico': True})
                        for servico in servicos_gru:
                            if not servico.get('codigoClasse') and not servico.get('codigoSubclasse'):
                                cursor.execute("INSERT OR IGNORE INTO servicos (id, nome, secao_id, divisao_id, grupo_id, data_atualizacao) VALUES (?, ?, ?, ?, ?, ?)", 
                                               (servico['codigoServico'], servico['nomeServico'], secao['codigoSecao'], divisao['codigoDivisao'], grupo['codigoGrupo'], servico['dataHoraAtualizacao']))
                                pbar.update(1)
            conn.commit()
        except Exception as e:
            logging.error(f"Ocorreu um erro fatal durante a sincronização: {e}")
        finally:
            conn.commit()
            conn.close()
            logging.info("PROCESSO DE SINCRONIZAÇÃO CONCLUÍDO!")

if __name__ == "__main__":
    main()