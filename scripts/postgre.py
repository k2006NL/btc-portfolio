import psycopg
from dotenv import load_dotenv
import os
from hello_rpc import rpc

load_dotenv()
PG_DSN = os.environ["PG_DSN"]

def height2block(conn, height: int):
    block_hash = rpc("getblockhash", height)
    block = rpc("getblock", block_hash, 2)
    
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO blocks (block_hash, height, time, prev_hash) VALUES (%s, %s, to_timestamp(%s), %s)
            ON CONFLICT DO NOTHING
            """, 
            (block["hash"], block["height"], block["time"], block.get("previousblockhash"))
        )
        
        for tx in block["tx"]:
            cur.execute(
                """
                INSERT INTO transactions (txid, block_hash, vsize) VALUES (%s, %s, %s)
                ON CONFLICT DO NOTHING
                """,
                (tx["txid"], block["hash"], tx["vsize"])
            )
            
            for vout in tx["vout"]:
                cur.execute(
                    """
                    INSERT INTO tx_outputs (txid, n, satoshi, address) VALUES (%s, %s, %s, %s)
                    ON CONFLICT (txid, n) DO NOTHING
                    """,
                    (tx["txid"], vout["n"], round(vout["value"] * 100000000), vout["scriptPubKey"].get("address"))
                )
                
            for i, vin in enumerate(tx["vin"]):
                cur.execute(
                    """
                    INSERT INTO tx_inputs (txid, n, prev_txid, prev_n) VALUES (%s, %s, %s, %s)
                    ON CONFLICT (txid, n) DO NOTHING
                    """,
                    (tx["txid"], i, vin.get("txid"), vin.get("vout"))
                )
        conn.commit()

def main():
    max_height = rpc("getblockcount")
    with psycopg.connect(PG_DSN) as conn:
        for i in range(max_height + 1):
            height2block(conn, i)
        
if __name__=="__main__":
    main()