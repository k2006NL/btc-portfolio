# Step 2: DB設計と取り込み
 
## 目的
ノードのデータを PostgreSQL に移し、横断的なデータ処理を可能にする。
 
**完成条件**: DB から計算した各ウォレットの残高が `getbalance` と一致する
→ 達成（miner のみ想定どおりの差あり。[残高の検証](#残高の検証)）
 
## 全体図
 
```mermaid
erDiagram
    blocks ||--|{ transactions : "block_hash"
    transactions ||--|{ tx_outputs : "txid"
    transactions ||--|{ tx_inputs : "txid"
    tx_outputs ||--o| tx_inputs : "prev_txid, prev_n"
    labels |o--o{ tx_outputs : "address"
```
 
線のラベルは、2つのテーブルをつなぐ列の名前。
入力は、過去の取引の出力を `(prev_txid, prev_n)` で指す。どの入力からも指されていない出力が UTXO である。
 
## テーブル設計
 
NULL 列の 〇 は NULL を許す、× は許さない。
 
### blocks
1行 = ブロック1つ
 
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| block_hash | text | × | PK | ブロックのハッシュ |
| height | integer | × | | ブロックの高さ |
| time | timestamptz | × | | ブロックの時刻 |
| prev_hash | text | 〇 | FK | 前のブロック（→ blocks.block_hash）。高さ0のとき NULL |
 
### transactions
1行 = 取引1つ
 
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| txid | text | × | PK | 取引ID |
| block_hash | text | × | FK | この取引を含むブロック（→ blocks.block_hash） |
| vsize | integer | × | | 取引のデータ量。手数料率の計算に使う |
 
### tx_outputs
1行 = 出力1つ
 
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| txid | text | × | PK, FK | この出力を含む取引（→ transactions.txid） |
| n | integer | × | PK | 何番目の出力か |
| satoshi | bigint | × | | 金額 |
| address | text | 〇 | | 宛先。アドレスの無い出力（※）のとき NULL |
 
※ アドレスの無い出力
- `OP_RETURN` を使った、データを記録するための出力。coinbase 取引に、マイニング報酬とは別に含まれる
- 高さ0のブロックの報酬。公開鍵に直接払う形式のため、ノードがアドレスを返さない
 
### tx_inputs
1行 = 入力1つ
 
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| txid | text | × | PK, FK | この入力を含む取引（→ transactions.txid） |
| n | integer | × | PK | 何番目の入力か |
| prev_txid | text | 〇 | FK | 使う出力を含む、過去の取引のID |
| prev_n | integer | 〇 | FK | 使う出力が、その取引の何番目か |
 
- `(prev_txid, prev_n)` は2列で1つの外部キー（→ tx_outputs の `(txid, n)`）
- `(prev_txid, prev_n)` に UNIQUE 制約を付ける
- coinbase は過去の出力を使わないため、どちらも NULL
 
### labels
1行 = アドレス1つ
 
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| address | text | × | PK | アドレス |
| wallet | text | × | | 持ち主のウォレット名 |
| role | text | × | | 持ち主の役割（user、exchange など） |
| is_suspicious | boolean | × | | 持ち主が不審者かどうか |
 
## 設計判断
 
| 決めたこと | 他の案 | 理由 |
|---|---|---|
| blocks の主キーはハッシュ | 高さ | フォークすると、同じ高さに複数のブロックができるから |
| 金額は bigint の satoshi | float、integer | float は丸め誤差が出る。integer は上限が約21億で、約21 BTC までしか入らない |
| tx_inputs に金額の列を入れない | 金額の列を入れる | 指している出力を見れば分かり、冗長だから |
| tx_inputs の `(prev_txid, prev_n)` を UNIQUE にする | 外部キーだけにする | 外部キーだけでは、同じ出力を2回使う行（二重支払い）が入ってしまうから |
| tx_outputs の address は外部キーとしない | 外部キーとする | labels に無い address への出力を、tx_outputs に追加できなくなるから |
| 1つの DB で扱うチェーンは1つ | chain 列を足す | 今回は regtest しか扱わないから |
 
## JSON と列の対応
 
`getblock <hash> 2` の結果を `block` とし、次のようにループで取り出す。
 
- `tx`: `block["tx"]` の1要素（取引）
- `vin`: `tx["vin"]` の1要素（入力）
- `vout`: `tx["vout"]` の1要素（出力）
 
### blocks
 
| 列 | JSONの場所 | 変換 |
|---|---|---|
| block_hash | `block["hash"]` | なし |
| height | `block["height"]` | なし |
| time | `block["time"]` | UNIX秒 → 日時 |
| prev_hash | `block.get("previousblockhash")` | 高さ0には無い → NULL |
 
### transactions
 
| 列 | JSONの場所 | 変換 |
|---|---|---|
| txid | `tx["txid"]` | なし |
| block_hash | `block["hash"]` | なし（親のブロックから） |
| vsize | `tx["vsize"]` | なし |
 
### tx_outputs
 
| 列 | JSONの場所 | 変換 |
|---|---|---|
| txid | `tx["txid"]` | なし（親の取引から） |
| n | `vout["n"]` | なし |
| satoshi | `vout["value"]` | 1億倍して round（BTC → satoshi） |
| address | `vout["scriptPubKey"].get("address")` | 無いことがある → NULL |
 
### tx_inputs
 
| 列 | JSONの場所 | 変換 |
|---|---|---|
| txid | `tx["txid"]` | なし（親の取引から） |
| n | JSON に無い | `tx["vin"]` の何番目か（0始まり） |
| prev_txid | `vin.get("txid")` | coinbase には無い → NULL |
| prev_n | `vin.get("vout")` | coinbase には無い → NULL |
 
## 取り込みの方針
 
- **順番**: 外部キーで指される側を先に入れる。blocks → transactions → tx_outputs → tx_inputs
- **原子性**: 1ブロック分をすべて入れ終わってから commit する。途中で落ちても、半端なブロックは残らない
- **冪等性**: `ON CONFLICT DO NOTHING` で、すでに入っている行は飛ばす。tx_outputs と tx_inputs では `(txid, n)` を指定し、二重支払いなど他の制約違反は見逃さない
 
### 対象チェーンの確認
RPC にチェーンを指定する引数は無く、どのノードにつなぐかで決まる。
今回は自分の PC の regtest だけなので一意だが、実務では接続後に `getblockchaininfo` の `chain` を見て、意図したチェーンか確かめる必要がある。
 
## 取り込みの検証
 
| 確認 | 方法 | 結果 |
|---|---|---|
| 冪等性 | 2回続けて実行 | 件数は変わらず |
| 原子性 | 実行中に Ctrl+C で中断し、再実行 | 中断しない場合と同じ件数になった |
 
| blocks | transactions | tx_outputs | tx_inputs |
|--:|--:|--:|--:|
| 502 | 4,283 | 8,813 | 7,709 |
 
実行時間は初回 16.8 秒、2回目 8.6 秒。
2回目は追加する行が無いのに時間がかかっている。全ブロックを毎回読み直しているためで、差分取り込みで改善する。
 
## 残高の検証
 
### 求め方
1. labels で、ウォレット名から対象のアドレスを調べる
2. tx_outputs で、そのアドレス宛の出力を集める
3. tx_inputs を LEFT JOIN し、どの入力からも指されていない出力だけを残す
4. 残った出力の satoshi を合計する
 
`getbalance` は BTC で返るため、satoshi の整数に直してから比べる。
 
### 仮説
miner だけ DB の方が多くなる。
マイニング報酬は100ブロック待たないと使えず、直近100ブロック分は `getbalance` に含まれない。
よって差は、その報酬 925 BTC と手数料の合計になるはずである。
 
### 結果
- miner 以外の24ウォレット: 差は 0
- miner: DB の方が 925.02638179 BTC 多い
 
### 考察
- miner 以外が 1 satoshi も違わず一致したので、取り込み、ラベル、SQL のいずれも正しいと考えられる
- miner の差は、報酬 925 BTC と残り 0.02638179 BTC に分けられる。残りは直近100ブロックの手数料と考えられ、仮説と合う
- 全ウォレットの合計は 13,400 BTC で、高さ1〜501 の採掘報酬の総額と一致した。お釣りのアドレスを含め、ラベルの漏れが無いことも確認できた（高さ0の報酬は仕様上使えないため、含めていない）
 
## 残りの課題
- [ ] 差分取り込み: 前回の続きから始める
- [ ] インデックス: アドレス検索の速さを、付ける前後で比べる
- [ ] リオーグ対応: 巻き戻ったブロックを検出して入れ直す
 