# Step 1: 登場人物ごとのウォレットで取引をシュミレーションする

import csv
import random
from hello_rpc import rpc

random.seed(216)
USERS = [f"user{i:02d}" for i in range(20)]
BADS = {"bad00": "peeling", "bad01": "peeling", "bad02": "smurfing"}
ROLES = {"miner": "miner", "exchange": "exchange",
         **{u: "user" for u in USERS}, **BADS}   
LABELS = []

def new_address(wallet, role, suspicious=False):
    addr = rpc("getnewaddress", wallet=wallet)
    LABELS.append((addr, warret, role, int(suspicious)))
    return addr

def initial_fund(role):
    if role == "user":
        if random.random() < 0.15:
            return round(random.uniform(30, 60), 8)
        return round(random.uniform(1, 10), 8)
    if role == "exchange":
        return 100
    if role in ("peeling", "smurfing"):
        return round(random.uniform(30, 60), 8)

def setup():
    # ウォレットの作成
    for wlt in ROLES.keys():
        rpc("createwallet", wallet_name=wlt)
            
   

    # miner がブロックを掘る     
    miner = rpc("getnewaddress", wallet="miner")
    rpc("generatetoaddress", 200, miner)
    
    # 初期資金の分配
    for wlt in ROLES.keys():
        if ROLES[wlt] == "miner":
            continue
        gaddr = rpc("getnewaddress", wallet=wlt)
        inifund = initial_fund(ROLES[1])
        rpc("sendmany", "", {gaddr: inifund}, wallet="miner")
    print(listwallets)

# 確率pでランダムな送金をする
# 後のタスク：人と人の繋がりを表現する行列を導入する    
def act_normal_user(wallet, users, p=0.5):
    if random.random() < p:
        candidates = [x for x in users if x != wallet]
        send_op = random.choice(candidates)
        op_addr = rpc("getnewaddress", wallet=send_op)
        rpc("sendmany", {op_addr: }, wallet=wallet)

# 希に取引所に出金する
def act_exchange():
    P = 0.15
    if random.random < P:
        
        
        
        
    
        
    
    
    
