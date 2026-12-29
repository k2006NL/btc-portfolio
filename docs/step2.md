# Step 2: DB設計と取り込み
## 目的
ノードのデータを PostgreSQL に移し、横断的なデータ処理を可能にする。

**完成条件**: DB から計算した各ウォレットの残高が `getbalance` と一致する

## 全体図

```mermaid
erDiagram
    blocks ||--|{ transactions : "block_hash"
    transactions ||--|{ tx_outputs : "txid"
    transactions ||--|{ tx_inputs : "txid"
    tx_outputs ||--o| tx_inputs : "prev_txid, prev_n"
    labels |o--o{ tx_outputs : "address"
```

## テーブル設計

### blocks

| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
|block_hash|text|x|PK|ブロックのハッシュ|
|height|integer|x|x|ブロックの高さ|
|time|timestamptz|x|x|時刻|
|prev_hash|text|o|FK|前のブロック、一つ目のブロックのとき NULL|

### transactions
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
|txid|text|x|PK|取引ID|
|block_hash|text|x|FK|ブロックのハッシュ|
|vsize|integer|x|x|取引のデータ量|


### tx_outputs

| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| txid | text | × | PK, FK | この出力を含む取引 |
| n | integer | × | PK | 何番目の出力か |
| satoshi | bigint | × | x | 金額 |
| address | text | o | x | 宛先。 データを記録する出力のとき（※）NULL |

※データを記録する出力とは
coinbase の出力には、マイニング報酬とOP_RETURNを使ったアドレスの無い出力がある

### tx_inputs

| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
| txid | text | × | PK, FK | この入力を使う取引 |
| n | integer | × | PK | 何番目の入力か |
| prev_txid| text | o | FK | 取引ID。coinbase のとき過去の出力は使わないから NULL  |
| prev_n | int | o | FK | 何番目の出力か。coinbase のとき NULL |

### labels
| 列 | 型 | NULL | キー | 説明 |
|---|---|:-:|:-:|---|
|address| text | x | PK | アドレス |
|wallet|text|x|x|ウォレット名|
|role| text | x | x | 各人の役割 | 
|is_suspicious| boolean | x | x |犯罪者かどうか|

## 設計判断

| 対象 | 他の案 | 理由 |
|---|---|---|
| blocks の主キーはハッシュ | 高さ | フォークしたときに複数同じ高さを共有する |
| 金額は bigint の satoshi | float、integer | floatにしないのは丸め誤差を防ぐため。integerにしないのは、扱える桁数が足りないから |
| tx_inputs に金額の列を入れない | 金額の列を入れる | 冗長だから |
| tx_outputs の address は外部キーとしない | 外部キーとする | labels に無いaddressの出力があったときに、tx_outputsに行を追加できなくなるから | 

## 今のウォレットの残高を求めるには？
1. labels で wallet名から対象となるアドレスを調べる
2. tx_outputs でそのアドレス宛の出力を集める
3. tx_inputs で 2 で集めた出力のうち使われていない物を調べる
4. 2 のうち3で使われていなかったものを合計し、単位をsatoshiからBTCに変換

## 既知の計算が合わなそうなところ
miner だけ　`getbalance` より多く出る。理由は、100 ブロック掘るまでマイニング報酬が使えないからである
