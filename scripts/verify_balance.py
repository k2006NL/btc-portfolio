import psycopg
from dotenv import load_dotenv
import os
from hello_rpc import rpc

load_dotenv()
PG_DSN = os.environ["PG_DSN"]
with psycopg.connect(PG_DSN) as conn:
    with conn.cursor() as cur:
        sql_scp = open("sql/balance.sql").read()
        cur.execute(sql_scp)
        money_lists = cur.fetchall()

for wallet, satoshi in money_lists:
    real_money = rpc("getbalance", wallet=wallet)
    real_satoshi = round(real_money * 100000000)
    dif_satoshi = satoshi - real_satoshi
    print(f"{wallet:<10}{satoshi:>16}{real_satoshi:>16}{dif_satoshi:>14}")
    
        
        