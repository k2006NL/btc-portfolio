SELECT labels.wallet, SUM(tx_outputs.satoshi) FROM labels 
JOIN tx_outputs ON labels.address = tx_outputs.address 
LEFT JOIN tx_inputs ON tx_outputs.txid = tx_inputs.prev_txid and tx_outputs.n = tx_inputs.prev_n 
WHERE tx_inputs.txid IS NULL 
GROUP BY labels.wallet
ORDER BY labels.wallet 