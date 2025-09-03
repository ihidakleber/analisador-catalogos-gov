import sqlite3
import os

DB_NAME = 'services.db'

def main():
    print(f"Verificando o status do banco de dados: '{DB_NAME}'")
    
    if not os.path.exists(DB_NAME):
        print("\nERRO: O arquivo do banco de dados não foi encontrado.")
        print("Por favor, execute o script 'sync_data.py' para criá-lo.")
        return

    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
    except sqlite3.Error as e:
        print(f"\nERRO: Não foi possível conectar ao banco de dados: {e}")
        return

    tables = ['secoes', 'divisoes', 'grupos', 'classes', 'subclasses', 'servicos']
    
    print("\n--- CONTAGEM DE REGISTROS POR TABELA ---")
    all_empty = True
    for table in tables:
        try:
            count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"- Tabela '{table}': {count:,} registros")
            if count > 0:
                all_empty = False
        except sqlite3.OperationalError:
            print(f"- Tabela '{table}': Não encontrada ou com erro.")
    
    conn.close()
    
    print("\n--- DIAGNÓSTICO ---")
    if all_empty:
        print("Todas as tabelas estão vazias. O script de sincronização ('sync_data.py') precisa ser executado.")
    else:
        print("O banco de dados contém dados. Se a visualização ainda estiver vazia, pode ser um problema de cache do navegador.")
    print("Verificação concluída.")

if __name__ == "__main__":
    main()