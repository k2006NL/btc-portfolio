CREATE TABLE IF NOT EXISTS blocks (
    block_hash TEXT PRIMARY KEY,
    height INTEGER NOT NULL,
    time TIMESTAMPTZ NOT NULL,
    prev_hash TEXT REFERENCES blocks (block_hash)
);

CREATE TABLE IF NOT EXISTS transactions (
    txid TEXT PRIMARY KEY,
    block_hash TEXT NOT NULL REFERENCES blocks (block_hash),
    vsize INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS tx_outputs (
    txid TEXT REFERENCES transactions (txid),
    n INTEGER,
    satoshi BIGINT NOT NULL,
    address TEXT,
    PRIMARY KEY (txid, n)
);

CREATE TABLE IF NOT EXISTS tx_inputs (
    txid TEXT REFERENCES transactions (txid),
    n INTEGER,
    prev_txid TEXT,
    prev_n INTEGER,
    PRIMARY KEY (txid, n),
    FOREIGN KEY (prev_txid, prev_n) REFERENCES tx_outputs (txid, n),
    UNIQUE (prev_txid, prev_n)
);

CREATE TABLE IF NOT EXISTS labels (
    address TEXT PRIMARY KEY,
    wallet TEXT NOT NULL,
    role TEXT NOT NULL,
    is_suspicious BOOLEAN NOT NULL
);