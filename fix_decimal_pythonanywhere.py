import sqlite3
import os

print("Iniciando correção do banco de dados (InvalidOperation nas Prospecções)...")

db_path = 'db.sqlite3'

if not os.path.exists(db_path):
    print("Erro: db.sqlite3 não encontrado. Certifique-se de estar na pasta do CRM_Comercial.")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # 1. Atualizar campos vazios com zero para tratar InvalidOperation e conversões incorretas de migrações
    cursor.execute("UPDATE app_prospeccao SET valor_medio_viagem = 0 WHERE valor_medio_viagem = '' OR valor_medio_viagem IS NULL")
    v_med_affected = cursor.rowcount
    
    cursor.execute("UPDATE app_prospeccao SET valor_total = 0 WHERE valor_total = '' OR valor_total IS NULL")
    v_tot_affected = cursor.rowcount
    
    # Prevenção: Inteiros vazios que poderiam gerar ValueError depois
    cursor.execute("UPDATE app_prospeccao SET viagens_aproximadas = 0 WHERE viagens_aproximadas = '' OR viagens_aproximadas IS NULL")
    cursor.execute("UPDATE app_prospeccao SET duracao_meses = 0 WHERE duracao_meses = '' OR duracao_meses IS NULL")
    
    # 2. Prevenção de Overflow (Valores que ultrapassam max_digits=12)
    # valor_total = max 9.999.999.999,99
    cursor.execute("UPDATE app_prospeccao SET valor_total = 9999999999.99 WHERE valor_total > 9999999999.99")
    overflow_total = cursor.rowcount
    
    # valor_medio_viagem = max 99.999.999,99
    cursor.execute("UPDATE app_prospeccao SET valor_medio_viagem = 99999999.99 WHERE valor_medio_viagem > 99999999.99")
    overflow_medio = cursor.rowcount
    
    conn.commit()
    
    print(f"Sucesso! Registros corrigidos na base de dados.")
    print(f" -> Strings vazias convertidas para 0: {v_med_affected} (médio) e {v_tot_affected} (total)")
    print(f" -> Valores com Overflow reduzidos ao limite: {overflow_medio} (médio) e {overflow_total} (total)")
    print("\nVocê pode tentar acessar a página /prospeccao/ novamente.")

except Exception as e:
    print(f"Erro durante a correção: {e}")
finally:
    conn.close()
