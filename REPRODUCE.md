# Recheck the two BRL1 bridge messages

This package answers two questions: which messages connect the public transactions, and how many units moved at each end? It preserves selected fields from two successful transaction pairs, publicly visible on Polygon and Rayls. Both directions used the same observed wallet address; wallet ownership was not inferred. They are contrasting examples, not a random sample or a round trip of the same units.

## Quick offline check

1. Download or clone the repository. If you downloaded a ZIP, extract it before running the commands. Open a terminal in the directory containing README.md and verify.py.
2. Use Python 3.12. Confirm it with **python --version**. On Windows you can also use **py -3.12 --version**.
3. Run **python verify.py**. With the Windows launcher, run **py -3.12 verify.py** instead. No wallet, RPC key, connection or Python package installation is needed.

~~~text
PASS polygon_to_rayls: 20 units; GUID 0xb078e0d9d91652be4383d9aff2045812adda0096e86e27519ef5d99dd2740b1d
PASS rayls_to_polygon: 302.908512 units; GUID 0xc4934a062e9f0aec07850f541f10da8e4f8b948512ae127cac07624a770a1e2d
PASS 6 altered observations rejected; the included package hashes matched
~~~

The last line reports the actual number of files checked. Run **python verify.py --json** for exact integer amounts, each GUID, nonce, the packet amount and the difference in the displayed block timestamps. The timestamp differences describe only these samples and are not service performance estimates.

## Check the records directly in your browser

| Sample | Source contract logs | Destination contract logs | Router reference |
| --- | --- | --- | --- |
| November 16, 2026. Lock 20 BRL1; mint 20 BRL1.p. | [Polygon block 97,418,134](https://polygonscan.com/tx/0x18c78f474271776b3f11721cd716b5ca0ada2247a179a694ab56f7f3db2a5eb2#eventlog): look for Transfer 951, PacketSent 955, OFTSent 957. | [Rayls block 14,606,134](https://explorer.rayls.com/tx/0x2424d9d1efad2fd3c48ab8e793998643fdc6084430457dc6f5113501c8a33a3b?tab=logs): Transfer 0 and OFTReceived 1. | [LayerZero Scan](https://layerzeroscan.com/tx/0x2424d9d1efad2fd3c48ab8e793998643fdc6084430457dc6f5113501c8a33a3b), nonce 19. |
| November 23, 2026. Burn 302.908512 BRL1.p; release 302.908512 BRL1. | [Rayls block 15,054,315](https://explorer.rayls.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17?tab=logs): Transfer 0, PacketSent, OFTSent 6. | [Polygon block 97,819,763](https://polygonscan.com/tx/0x6b42ba5dda37d852b6aba81d25ec85f802cd3c7f6691118923fddfde23dcbacb#eventlog): Transfer 564 and OFTReceived 565. | [LayerZero Scan](https://layerzeroscan.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17), nonce 3. |

1. Open the [official token and vault address list](https://docs.rayls.com/docs/get-brl1p?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave#token-addresses). Note that Polygon BRL1 and Rayls BRL1.p are separate contracts, each with 18 decimals.
2. Open the source and destination receipt links above. Check the transaction hash, success status and block in each overview. In the Logs tab, find the records by event name and emitting contract. Index values in the table are displayed by the respective explorer; they are not used to match events across chains.
3. Compare the token movements. For November 16, the source is a wallet-to-vault Transfer and the destination is a zero-address-to-wallet Transfer. For November 23, the Rayls Transfer goes to the zero address and the Polygon Transfer comes from the documented vault. With 18 decimals, the raw amounts are respectively **20000000000000000000** and **302908512000000000000**.
4. In OFTSent and OFTReceived, compare the full GUID for each pair. Verify that LayerZero Scan shows the same two transaction hashes under that message. Check the destination token log's recipient as well as the amount, rather than treating the tracker status as a token balance.
5. Open PacketSent on the source explorer. Compare its encoded payload to the selected packet bytes under the matching sample in [bridge_observations.json](evidence/bridge_observations.json). PolygonScan shows addresses and integers in the decoded event view; the saved fields preserve them in that form. Rayls also shows hexadecimal event data, included where observed.

## What the script does

The [pinned LayerZero recipe](evidence/source_pins.json) supplies the packet, GUID and OFT message layouts. The verifier reads the version, nonce, source and destination EIDs, and the two adapter addresses out of the saved packet. EIDs are LayerZero routing identifiers. They are separate from EVM chain IDs.

It derives each GUID using Ethereum Keccak-256 on bytes 1–80 of the encoded packet (the nonce and route, excluding the version), checks the result against the packet and both OFT events, and compares it with the message explorer entry. It reads the recipient and shared amount separately. The packet uses six shared decimal places for these samples. The 18-decimal local amounts equal the shared integer multiplied by 10 to the power of 12. The verifier checks the local amounts against both Transfer and OFT records; it checks the selected original hex data where available.

The controls each alter a copy in memory: change a GUID, change the packet nonce, change the payload amount while retaining the GUID, use a different asset's Transfer from the same receipt, increase the Polygon amount by one base unit, or change its recipient. All six must be rejected. These are input checks for this verifier. They do not submit, alter or replay a network transaction.

## Limits

- The captured data are selected explorer fields, not full archival RPC replies. The offline check verifies the packet serialization, amount arithmetic, event association and file integrity. To check against chain-indexed records again, use the public receipt links.
- The two messages demonstrate the observed lock/mint and burn/release paths for BRL1.p. They do not measure reserve coverage, historical activity, bridge security, an actual Sovereign deposit issuance, or cash credited in a bank account.
- The included workflow is configured to run the offline check on Linux and Windows with Python 3.12. Its public result will be available on the repository's Actions tab after upload; the study does not assume that a hosted run has already passed.
