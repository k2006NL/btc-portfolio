# Step 1: 登場人物ごとのウォレットで取引をシュミレーションする

import csv
import random
import os
import argparse
from hello_rpc import rpc




random.seed(216)
USERS = [f"user{i:02d}" for i in range(20)]
BADS = {"bad00": "peeling", "bad01": "peeling", "bad02": "smurfing"}
ROLES = {"miner": "miner", "exchange": "exchange",
         **{u: "user" for u in USERS}, **BADS}   
LABELS = []
DEPOSITS = {u: 0 for u in [*USERS, *BADS]}

def new_address(wallet, role):
    addr = rpc("getnewaddress", wallet=wallet)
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
        rpc("createwallet", wlt)        

    # miner がブロックを掘る     
    miner = new_address("miner", "miner")
    rpc("generatetoaddress", 200, miner)
    
    # 初期資金の分配
    for wlt in ROLES.keys():
        if ROLES[wlt] == "miner":
            continue
        gaddr = new_address(wlt, ROLES[wlt])
        inifund = initial_fund(ROLES[wlt])
        rpc("sendmany", "", {gaddr: inifund}, wallet="miner")
    rpc("generatetoaddress", 1, miner)
    print(rpc("listwallets"))
    
    return miner

# 確率pでランダムな送金をする
# 後のタスク：人と人の繋がりを表現する行列を導入する    
def act_normal_user(wallet, users, p=0.5):
    if random.random() > p:
        return
    
    candidates = [x for x in users if x != wallet]
    send_op = random.choice(candidates)
    my = round(random.uniform(0.1, 1), 8)
    n_b = rpc("getbalance", wallet=wallet)
    if my > n_b - 0.001:
        return
    op_addr = new_address(wallet=send_op, role="user")
    rpc("sendmany", "", {op_addr: my}, wallet=wallet)
    

# 希に取引所に出金する
def act_exchange():
    P = 0.20                  # 何ターンくらいごとに出金処理するか 
    if random.random() > P:
        return
    k = random.randint(2, 6)
    payouts = {}
    for u in random.sample(USERS, k):
        addr = new_address(u, "user")
        payouts[addr] = round(random.uniform(0.05, 1.0), 8)
    n_b = rpc("getbalance", wallet="exchange")
    if sum(payouts.values()) > n_b - 0.001:
        return
    rpc("sendmany", "", payouts, wallet="exchange")
    
# ピーリング：少額を少しずつどこかに送る
def act_peeling(wallet):
    my = round(random.uniform(0.01, 0.1), 8)
    addr = new_address("exchange", "exchange")
    n_b = rpc("getbalance", wallet=wallet)
    if my > n_b - 0.001:
        return
    rpc("sendmany", "", {addr: my}, wallet=wallet)
    DEPOSITS[wallet] += round(my * 1e8)

# スマーフィング：細かく分けて自分の新しいアドレス群に送り、数ラウンド後に1カ所に集める
SMR_FRAG = False
s_addr_dict = {}
W_ROUND = 5
n_round = 0
def act_smurfing(wallet):
    global SMR_FRAG
    global s_addr_dict
    global n_round
    
    if not SMR_FRAG:
        k = random.randint(5, 10)
        balance = rpc("getbalance", wallet=wallet)
        
        for a in range(k):
            addr = new_address(wallet, "smurfing")
            if a == k-1:
                s_my = round(balance - sum(s_addr_dict.values()) - 0.001 , 8) 
            else:
                rg = balance * 0.05 / k
                s_my = round(max(balance / k + random.uniform(-rg, rg), 0), 8) 
            s_addr_dict[addr] = s_my
            
        rpc("sendmany", "", s_addr_dict, wallet=wallet)
        n_round = 0
        SMR_FRAG=True 
    if SMR_FRAG and n_round == W_ROUND:
        n_addr = new_address(wallet, "smurfing")
        balance = rpc("getbalance", wallet=wallet)
        rpc("sendtoaddress", n_addr, balance, "", "", True, wallet=wallet,) 
        
        
        # 初期化
        s_addr_dict = {}
        SMR_FRAG = False
        
    n_round += 1
def add_address():
    for wlt in ROLES.keys():
        if wlt in BADS.keys():
            is_suspicious = 1
        else:
            is_suspicious = 0
        g_lst = rpc("listaddressgroupings", wallet=wlt)
        for ad_lst in g_lst:
            
            for ad in ad_lst:
                LABELS.append((ad[0], wlt, ROLES[wlt], is_suspicious))
                            

def main(rounds):
    miner_addr = setup()
    for r in range(rounds):
        for u in USERS:
            act_normal_user(u, USERS)
        act_exchange()
        for b_w, b_r in BADS.items():
            if b_r == "peeling":
                act_peeling(b_w)
            elif b_r == "smurfing":
                act_smurfing(b_w)
        rpc("generatetoaddress", 1, miner_addr)
    add_address()
    os.makedirs("data", exist_ok=True)
    with open("data/labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "wallet", "role", "is_suspicious"])
        w.writerows(LABELS)
        
        
if __name__=="__main__":
    parser = argparse.ArgumentParser(description="分析用取引作成")
    parser.add_argument("--rounds", type=int, default = 300, help="繰り返し回数")
    args = parser.parse_args()
    main(args.rounds)
                       
    
    

        
        
        
        
        
    
        
    
    
    
