import logging
import random
import time
import math

# --- CONFIGURAÇÃO DO SCRIPT ---

# Quantas amostras pegar em cada nível para calcular a média.
# Um valor maior (ex: 5 ou 10) dará uma estimativa mais precisa, mas levará mais tempo.
SAMPLE_SIZE = 3 

# Atraso em segundos entre as chamadas de API simuladas para não sobrecarregar o servidor.
API_DELAY = 0.1 

# --- CONFIGURAÇÃO DOS LOGS ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# --- SIMULAÇÃO DA API COMPRAS.GOV.BR ---
# Em um cenário real, esta função faria requisições HTTP GET usando a biblioteca 'requests'.
# Para este script, ela apenas retorna dados de exemplo realistas.
def mock_api_call(endpoint, params=None):
    """
    Simula uma chamada para a API, retornando uma estrutura de dados
    com 'totalRegistros' e 'resultado'.
    """
    logging.debug(f"Chamando API (simulada): {endpoint} com params: {params}")
    time.sleep(API_DELAY) # Simula a latência da rede

    if endpoint == "/modulo-servico/1_consultarSecaoServico":
        total = 25 # Número fixo de seções
        return {
            "totalRegistros": total,
            "resultado": [{"codigoSecao": i} for i in range(1, total + 1)]
        }
    
    # Para os outros níveis, retornamos um número aleatório de resultados para simular a variabilidade
    if endpoint == "/modulo-servico/2_consultarDivisaoServico":
        total = random.randint(5, 50)
        return {"totalRegistros": total, "resultado": [{"codigoDivisao": i} for i in range(total)]}
    
    if endpoint == "/modulo-servico/3_consultarGrupoServico":
        total = random.randint(2, 20)
        return {"totalRegistros": total, "resultado": [{"codigoGrupo": i} for i in range(total)]}

    if endpoint == "/modulo-servico/4_consultarClasseServico":
        total = random.randint(1, 15)
        return {"totalRegistros": total, "resultado": [{"codigoClasse": i} for i in range(total)]}

    if endpoint == "/modulo-servico/5_consultarSubClasseServico":
        total = random.randint(1, 10)
        return {"totalRegistros": total, "resultado": [{"codigoSubclasse": i} for i in range(total)]}
        
    if endpoint == "/modulo-servico/6_consultarItemServico":
        total = random.randint(10, 200)
        # Nomes de serviço com comprimentos variados para um cálculo de média mais realista
        nomes_exemplo = ["SERVIÇO DE MANUTENÇÃO PREDIAL", "CONSULTORIA EM TI", "DESENVOLVIMENTO DE SOFTWARE SOB MEDIDA COM TESTES", "LIMPEZA E CONSERVAÇÃO DE ÁREAS COMUNS E JARDINAGEM"]
        return {
            "totalRegistros": total,
            "resultado": [{"codigoServico": i, "nomeServico": random.choice(nomes_exemplo) + " " + str(i)} for i in range(total)]
        }
    
    return {"totalRegistros": 0, "resultado": []}

def format_bytes(byte_count):
    """Formata um número de bytes para um formato legível (KB, MB, GB)."""
    if byte_count == 0:
        return "0B"
    size_name = ("B", "KB", "MB", "GB", "TB")
    i = int(math.floor(math.log(byte_count, 1024)))
    p = math.pow(1024, i)
    s = round(byte_count / p, 2)
    return f"{s} {size_name[i]}"

def main():
    """Função principal que executa a estimativa."""
    logging.info("Iniciando script de pré-análise de armazenamento.")
    logging.info(f"Serão coletadas {SAMPLE_SIZE} amostras em cada nível hierárquico.")
    
    # PASSO 1: Obter o total do primeiro nível (Seções)
    logging.info("PASSO 1: Buscando o número total de Seções...")
    secoes_resp = mock_api_call("/modulo-servico/1_consultarSecaoServico")
    total_secoes = secoes_resp.get("totalRegistros", 0)
    secoes_resultado = secoes_resp.get("resultado", [])
    if total_secoes == 0:
        logging.error("Nenhuma seção encontrada. Não é possível continuar a estimativa.")
        return
    logging.info(f"Total de Seções encontradas: {total_secoes}")

    # PASSO 2: Coletar amostras para calcular médias
    logging.info("PASSO 2: Coletando amostras para calcular médias de sub-itens...")
    
    averages = {
        'divisoes': [], 'grupos': [], 'classes': [], 'subclasses': [], 'itens': []
    }
    
    for i in range(SAMPLE_SIZE):
        logging.info(f"--- Coletando amostra {i + 1}/{SAMPLE_SIZE} ---")
        
        # Pega uma seção aleatória
        secao_amostra = random.choice(secoes_resultado)
        divisoes_resp = mock_api_call("/modulo-servico/2_consultarDivisaoServico", params={'codigoSecao': secao_amostra['codigoSecao']})
        averages['divisoes'].append(divisoes_resp['totalRegistros'])
        logging.info(f"  Amostra de Divisões: {divisoes_resp['totalRegistros']} (para uma Seção)")
        if not divisoes_resp['resultado']: continue # Pula se não houver sub-itens

        # Pega uma divisão aleatória
        divisao_amostra = random.choice(divisoes_resp['resultado'])
        grupos_resp = mock_api_call("/modulo-servico/3_consultarGrupoServico", params={'codigoDivisao': divisao_amostra['codigoDivisao']})
        averages['grupos'].append(grupos_resp['totalRegistros'])
        logging.info(f"  Amostra de Grupos: {grupos_resp['totalRegistros']} (para uma Divisão)")
        if not grupos_resp['resultado']: continue

        # E assim por diante...
        grupo_amostra = random.choice(grupos_resp['resultado'])
        classes_resp = mock_api_call("/modulo-servico/4_consultarClasseServico", params={'codigoGrupo': grupo_amostra['codigoGrupo']})
        averages['classes'].append(classes_resp['totalRegistros'])
        logging.info(f"  Amostra de Classes: {classes_resp['totalRegistros']} (para um Grupo)")
        if not classes_resp['resultado']: continue

        classe_amostra = random.choice(classes_resp['resultado'])
        subclasses_resp = mock_api_call("/modulo-servico/5_consultarSubClasseServico", params={'codigoClasse': classe_amostra['codigoClasse']})
        averages['subclasses'].append(subclasses_resp['totalRegistros'])
        logging.info(f"  Amostra de Subclasses: {subclasses_resp['totalRegistros']} (para uma Classe)")
        if not subclasses_resp['resultado']: continue

        subclasse_amostra = random.choice(subclasses_resp['resultado'])
        itens_resp = mock_api_call("/modulo-servico/6_consultarItemServico", params={'codigoSubclasse': subclasse_amostra['codigoSubclasse']})
        averages['itens'].append(itens_resp['totalRegistros'])
        logging.info(f"  Amostra de Itens: {itens_resp['totalRegistros']} (para uma Subclasse)")

    # Calculando as médias
    avg_divisoes = sum(averages['divisoes']) / len(averages['divisoes']) if averages['divisoes'] else 0
    avg_grupos = sum(averages['grupos']) / len(averages['grupos']) if averages['grupos'] else 0
    avg_classes = sum(averages['classes']) / len(averages['classes']) if averages['classes'] else 0
    avg_subclasses = sum(averages['subclasses']) / len(averages['subclasses']) if averages['subclasses'] else 0
    avg_itens = sum(averages['itens']) / len(averages['itens']) if averages['itens'] else 0

    # PASSO 3: Estimar tamanho médio de uma linha no banco
    logging.info("PASSO 3: Estimando o tamanho médio de um registro...")
    itens_resp = mock_api_call("/modulo-servico/6_consultarItemServico") # Pega uma página qualquer de itens
    nomes = [item['nomeServico'] for item in itens_resp['resultado']]
    avg_name_len = sum(len(n.encode('utf-8')) for n in nomes) / len(nomes) if nomes else 100
    
    # Tamanho = id (8 bytes) + code (8 bytes) + nome (tamanho médio)
    row_size_bytes = 8 + 8 + avg_name_len
    # Adiciona 20% de overhead para metadados e índices do SQLite
    row_size_with_overhead = row_size_bytes * 1.2
    
    logging.info(f"Tamanho médio do nome do serviço: {avg_name_len:.2f} bytes")
    logging.info(f"Tamanho médio por linha (com overhead): {row_size_with_overhead:.2f} bytes")

    # PASSO 4: Calcular estimativa final
    logging.info("PASSO 4: Calculando a estimativa final de armazenamento...")
    
    total_subclasses_estimado = total_secoes * avg_divisoes * avg_grupos * avg_classes * avg_subclasses
    total_itens_estimado = total_subclasses_estimado * avg_itens
    total_storage_estimado_bytes = total_itens_estimado * row_size_with_overhead
    
    # --- RELATÓRIO FINAL ---
    print("\n" + "="*50)
    logging.info("RELATÓRIO DE ESTIMATIVA DE ARMAZENAMENTO")
    print("="*50)
    logging.info(f"Parâmetros da Análise:")
    logging.info(f"  - Número de Amostras por Nível: {SAMPLE_SIZE}")
    logging.info(f"Resultados da Amostragem (Médias):")
    logging.info(f"  - Divisões por Seção: {avg_divisoes:.2f}")
    logging.info(f"  - Grupos por Divisão: {avg_grupos:.2f}")
    logging.info(f"  - Classes por Grupo: {avg_classes:.2f}")
    logging.info(f"  - Subclasses por Classe: {avg_subclasses:.2f}")
    logging.info(f"  - Itens por Subclasse: {avg_itens:.2f}")
    logging.info(f"Projeção Final:")
    logging.info(f"  - Total de Itens de Serviço Estimado: {int(total_itens_estimado):,}")
    logging.info(f"  - Tamanho Médio por Registro (c/ overhead): {row_size_with_overhead:.2f} bytes")
    logging.info("--------------------------------------------------")
    logging.info(f"  USO DE ARMAZENAMENTO TOTAL ESTIMADO: {format_bytes(total_storage_estimado_bytes)}")
    logging.info("--------------------------------------------------\n")

if __name__ == '__main__':
    main()