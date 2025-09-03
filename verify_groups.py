import sqlite3
import re

# Lista de grupos extraída do seu HTML para verificação.
# Formato: (codigo, "nome")
GROUPS_TO_VERIFY = [
    (852, "Serviços de investigação e segurança"),
    (172, "Serviços de pesquisa,análise e desenvolvimento em tecnologiada informação e comunicação (tic)"),
    (643, "Serviços de transporte rodoviário"),
    (859, "Outros serviços de suporte"),
    (851, "Serviços de agências de empregos e fornecimento de pessoal"),
    (174, "Serviços de projetos em tecnologia da informação e comunica-ção (tic)"),
    (171, "Serviços de análise da dados e indicadores de tic"),
    (861, "Serviços relativos à agricultura, caça, reflorestamento e pesca"),
    (853, "Serviços de limpeza"),
    (891, "Serviços de reprodução, publicação e impressão"),
    (545, "Tipos especiais de serviços de construção"),
    (141, "Serviços de telefonia fixa comutada (stfc), telecomunica-ções móveis (smp) e telecomunicações satelitais"),
    (872, "Serviços de reparo de outros bens"),
    (722, "Serviços imobiliários comissionados ou por contrato"),
    (163, "Serviços de hospedagem em tecnologia da informação e comunicacão (tic)"),
    (831, "Serviços de consultoria e de gerência/gestão"),
    (652, "Serviços de transporte fluvial/interior"),
    (838, "Serviços fotográficos e serviços de revelação/processamento de fotografias"),
    (839, "Outros serviços de negócios, técnicos e profissionais"),
    (862, "Serviços relativos a mineração"),
    (164, "Serviços de integração de sistemas em tecnologia da informa-ção e comunicação (tic)"),
    (923, "Serviços de educação superior"),
    (676, "Serviços de suporte para transporte aquático"),
    (822, "Serviços de contabilidade,auditoria financeira e guarda livros(contador)"),
    (131, "Serviços de computação em nuvem"),
    (821, "Serviços legais/jurídicos"),
    (142, "Serviços de comunicação de dados"),
    (835, "Serviços científicos e outros serviços técnicos"),
    (963, "Serviços relacionados com atores e outros artistas"),
    (844, "Serviços de agências de notícias"),
    (679, "Serviços auxiliares e outros serviços de transporte auxiliar"),
    (547, "Serviço de acabamento e finalização dos edifícios"),
    (881, "Serviços de manufatura em insumos físicos que sao propriedade de outros(exceto maquinaria e equipamento)"),
    (166, "Serviços de manutenção e instalação de equipamentos de tic"),
    (873, "Serviços de instalação(à exceção da construção)"),
    (931, "Serviços de saúde humana"),
    (871, "Serviços de manutenção e reparo de produtos fabricados de metal,maquinaria e equipamentos"),
    (929, "Outros serviços de educação e treinamento"),
    (661, "Serviços de transporte aéreo de passageiros"),
    (921, "Serviços de educação primária/básico"),
    (168, "Serviços auxiliares de tecnologia da informação e comunicação (tic)"),
    (672, "Serviços de armazenagem"),
    (841, "Serviços de telecomunicações e de distribuição de programas"),
    (932, "Serviços de veterinária"),
    (162, "Serviços de gerenciamento em tecnologia da informação e comunicação (tic)"),
    (836, "Serviços de publicidade"),
    (691, "Serviços de distribuição de eletricidade e distribuição de gás através de tubulação"),
    (713, "Serviços de seguros e de pensões(exceto serviço de reseguro)exceto serviços de seguridade social compulsória"),
    (165, "Servicos para a infraestrutura de tecnologia da informaçãoe comunicação (tic), nao classificados em outros tópicos"),
    (173, "Serviços de consultoria em tecnologia da informação ecomunicação (tic)"),
    (893, "Serviços de manufatura de fundidos,carimbos,moldes,em metal ou similar"),
    (712, "Serviços bancário de investimento"),
    (732, "Serviços de leasing ou aluguel relacionados a outros bens"),
    (711, "Serviços de intermediação financeira,exceto serviço bancáriode investimento,serviços de seguros e de pensões"),
    (911, "Serviços administrativos do governo"),
    (731, "Serviços de leasing ou aluguel veículos a motor, ferroviárioembarcações, aeronaves, de equipamento de transporte, s/oper"),
    (692, "Serviços de distribuição de água através de tubulação"),
    (979, "Outros serviços diversos/miscelânea"),
    (161, "Serviços especializados de instalação, transição, configura-ção / customização de software"),
    (894, "Serviços de reciclagem,comissionados ou contratados"),
    (949, "Outros serviços de proteção ambiental n.c.p"),
    (678, "Serviços de agência de viagens, operadoras de turismo e guiaturístico"),
    (833, "Serviços de engenharia"),
    (182, "Serviços de licenciamento e contratos de transferência de tecnologia"),
    (181, "Servicos de arrendamento mercantil, financeiro e operacional"),
    (541, "Serviços gerais de construção dos edifícios"),
    (111, "Serviços de desenvolvimento e manutenção de software"),
    (612, "Serviços do comércio por atacado prestado por comissão ou por contrato"),
    (542, "Serviços gerais de construção para obras de engenharia civil"),
    (546, "Serviços de instalação"),
    (882, "Serviços de manufaturar executados em metais em produtos de metal,maquinaria e equipamentos,possuída por outras"),
    (837, "Serviços de pesquisa de mercado e de opinião pública(enquete)"),
    (964, "Serviços de preservação e relacionados com museus"),
]

def normalize_text(text):
    """Função para limpar e normalizar o texto para uma comparação mais justa."""
    text = text.lower()
    # Remove espaços extras, hífens e outros caracteres que podem variar
    text = re.sub(r'[\s\-/]+', '', text)
    # Remove acentos
    text = re.sub(r'[áàâã]', 'a', text)
    text = re.sub(r'[éê]', 'e', text)
    text = re.sub(r'[í]', 'i', text)
    text = re.sub(r'[óôõ]', 'o', text)
    text = re.sub(r'[úü]', 'u', text)
    text = re.sub(r'[ç]', 'c', text)
    return text

def main():
    print("Iniciando verificação de grupos no banco de dados 'services.db'...")
    
    try:
        conn = sqlite3.connect('services.db')
        cursor = conn.cursor()
    except sqlite3.Error as e:
        print(f"ERRO: Não foi possível conectar ao banco de dados: {e}")
        return

    found_count = 0
    missing_groups = []

    for code, name in GROUPS_TO_VERIFY:
        cursor.execute("SELECT nome FROM grupos WHERE id = ?", (code,))
        result = cursor.fetchone()
        
        if result:
            found_count += 1
            db_name = result[0]
            # Compara as versões normalizadas dos nomes para evitar falsos negativos
            if normalize_text(name) != normalize_text(db_name):
                print(f"  [ALERTA] Encontrado ID {code}, mas nome diverge:")
                print(f"    - Lista: {name}")
                print(f"    - Banco: {db_name}")
        else:
            missing_groups.append(f"{code} - {name}")

    conn.close()

    # --- Relatório Final ---
    print("\n" + "="*50)
    print("RELATÓRIO DE VERIFICAÇÃO")
    print("="*50)
    print(f"Total de grupos na sua lista: {len(GROUPS_TO_VERIFY)}")
    print(f"Grupos encontrados no banco (pelo código): {found_count}")
    print(f"Grupos FALTANDO no banco: {len(missing_groups)}")
    
    if missing_groups:
        print("\n--- LISTA DE GRUPOS NÃO ENCONTRADOS ---")
        for group in missing_groups:
            print(f" - {group}")
    
    if found_count == len(GROUPS_TO_VERIFY):
        print("\nÓTIMA NOTÍCIA: Todos os grupos da sua lista foram encontrados no banco de dados!")
    
    print("\nVerificação concluída.")

if __name__ == "__main__":
    main()