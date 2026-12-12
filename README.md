# Which blockchains do financial institutions use for tokenized deposits?

[J.P. Morgan](https://www.jpmorgan.com/kinexys/jpm-coin) issues JPM Coin to institutional clients on public Ethereum and Base, while [HSBC](https://www.business.hsbc.com/en-gb/products/tokenised-deposit-service) runs its Tokenised Deposit Service on a private HSBC blockchain. [Rayls Sovereign](https://docs.rayls.com/docs/rayls-node-use-cases-tokenised-deposit?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave) gives an institution a private EVM ledger for its own deposit tokens and documents a way to use those deposits as backing for a separate stablecoin on the Rayls Public Chain.

By CGTDave · Sources and public receipts checked December 4, 2026

![Tokenized deposits can live on public or private ledgers. The chain and the issuer answer different questions.](visuals/00-cover.png)

## Start with the bank that owes the money

A tokenized deposit represents a commercial bank deposit on a programmable ledger. It remains a liability of the issuing bank. A [speech published by the BIS in June 2026](https://www.bis.org/speeches/20260622-new-forms-money-and-transmission-monetary-policy) distinguishes that claim from a stablecoin, whose value depends on the issuer's reserves, legal structure and redemption promise.

That distinction helps when comparing platforms. The chain tells you where to look for a record. The product terms tell you who owes what to whom. A bank can control who uses a deposit token even when the chain is public.

## Where institutions use them

**Ethereum and Base: J.P. Morgan's JPM Coin.** [J.P. Morgan announced Base availability for institutional clients in November 2025](https://www.jpmorgan.com/payments/newsroom/jpm-coin-usd-deposit-token-institutional-clients) and [announced Ethereum in October 2026](https://www.jpmorgan.com/payments/newsroom/jpm-coin-live-on-ethereum). The [product FAQ](https://www.jpmorgan.com/kinexys/jpm-coin) describes access for vetted counterparties. Here public infrastructure and restricted use of the deposit token coexist.

**HSBC's private blockchain: Tokenised Deposit Service.** [HSBC describes](https://www.business.hsbc.com/en-gb/products/tokenised-deposit-service) conversion between deposits and tokens and wallet transfers within its network. The bank runs the private ledger used for the service. That makes the operating model different from issuing a restricted token on a public chain.

**Hyperledger Besu: Brazil's Drex pilot.** [Banco Central do Brasil's technical note](https://www.bcb.gov.br/content/estabilidadefinanceira/real_digital_docs/drex_referencias_basicas_nov2023.pdf#page=7) identifies Besu as the pilot platform and describes simulated wholesale transactions. [Rayls reports its work on privacy in the pilot](https://www.rayls.com/case-studies/banco-central-do-brasil?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave). I treat Drex as a pilot example, separate from the two bank services above.

## Where Rayls Sovereign fits

In the [Rayls Sovereign model](https://docs.rayls.com/docs/a-warm-introduction-rayls-sovereign?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave), the institution operates its own EVM ledger and keeps its internal contract state there. In the [deposit-backed stablecoin pattern](https://docs.rayls.com/docs/rayls-node-use-cases-tokenised-deposit?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave), the institution can lock a registered deposit token on Sovereign and issue a separate stablecoin on the Rayls Public Chain against it. The documented return path releases the underlying deposit tokens on Sovereign.

This is a product design described by Rayls. An institution evaluating a specific issuance still needs the issuer terms, eligible holders, where the returned token goes and whether a bank-account credit is a separate step. Those questions also help distinguish the documented Sovereign route from the public bridge examined below.

## What I checked on Polygon and Rayls

[Rayls publishes the contract addresses](https://docs.rayls.com/docs/get-brl1p?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave#token-addresses) for BRL1 on Polygon, BRL1.p on Rayls, and the Polygon bridge vault that holds BRL1. BRL1.p represents bridged BRL1, a stablecoin. I picked one completed transfer in each direction and matched the source and destination receipts using the LayerZero message ID, or GUID.

**November 16, 2026: 20 BRL1 locked, 20 BRL1.p minted.** [Polygon's receipt](https://polygonscan.com/tx/0x18c78f474271776b3f11721cd716b5ca0ada2247a179a694ab56f7f3db2a5eb2#eventlog) shows 20 BRL1 moving from the wallet into the documented bridge vault. [Rayls' receipt](https://explorer.rayls.com/tx/0x2424d9d1efad2fd3c48ab8e793998643fdc6084430457dc6f5113501c8a33a3b?tab=logs) records 20 BRL1.p moving from the zero address to the recipient, the [ERC-20 marker used for minting](https://eips.ethereum.org/EIPS/eip-20). Both bridge events share the [same message ID](https://layerzeroscan.com/tx/0x2424d9d1efad2fd3c48ab8e793998643fdc6084430457dc6f5113501c8a33a3b).

**November 23, 2026: 302.908512 BRL1.p burned, 302.908512 BRL1 released.** [Rayls' receipt](https://explorer.rayls.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17?tab=logs) records BRL1.p going to the zero address. [Polygon's receipt](https://polygonscan.com/tx/0x6b42ba5dda37d852b6aba81d25ec85f802cd3c7f6691118923fddfde23dcbacb#eventlog) shows the bridge vault transferring exactly 302.908512 BRL1 to the receiving address. That is a [different LayerZero message](https://layerzeroscan.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17). The two samples are not one round trip.

![Two independent mainnet messages. Polygon locked 20 BRL1 and Rayls minted 20 BRL1.p on November 16. Rayls burned 302.908512 BRL1.p and Polygon released 302.908512 BRL1 on November 23.](visuals/01-receipt-pairs.png)

The message ID has a specific job. [LayerZero's packet code](https://github.com/LayerZero-Labs/LayerZero-v2/blob/9c741e7f9790639537b1710a203bcdfd73b0b9ac/packages/layerzero-v2/evm/protocol/contracts/messagelib/libs/PacketV1Codec.sol) puts the nonce and route in the part used to derive the ID; the recipient and amount are in the message payload. I reconstructed both IDs from the packet headers, then checked the payload and the actual token logs separately. For the return, the raw token amount on both chains was **302908512000000000000** in the smallest units, using [18 decimals on each token](https://docs.rayls.com/docs/get-brl1p?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave#token-addresses).

There's a useful check here for anyone reading an explorer. The [Rayls return receipt](https://explorer.rayls.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17?tab=logs) also has USDr movements with an event called Transfer. Filter by the contract that emitted the event as well as the event name. The evidence package tests this by substituting a USDr log from that receipt for the BRL1.p log and rejecting the substitution.

These public records show a stablecoin bridge returning BRL1 on Polygon. They do not show the separate Sovereign deposit route, a fiat account credit or the bridge's aggregate backing across time. They also aren't [Enygma Public](https://www.rayls.com/blog/rayls-enygma-public-testnet-pilot?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave) records. Enygma Public is a testnet pilot with payment details designed to be shielded from the public, not from the auditor.

## What to ask before choosing a chain

For a deposit product, ask the bank to identify the deposit issuer, eligibility, and what the customer can receive at the end of a transfer or redemption. For a bridge, ask which asset is locked, what is issued on the destination chain, and which event demonstrates the recipient received it. Then check the issuer's terms and the chain records against those answers.

The November 23 Polygon receipt gives a precise endpoint: **302.908512 BRL1 reached a wallet**. For a bank-deposit claim, look for evidence from the bank as well as a transaction record.

## Sources and evidence

- [BIS-hosted speech: New forms of money](https://www.bis.org/speeches/20260622-new-forms-money-and-transmission-monetary-policy); [ERC-20 event standard](https://eips.ethereum.org/EIPS/eip-20).
- [J.P. Morgan: JPM Coin](https://www.jpmorgan.com/kinexys/jpm-coin); [HSBC: Tokenised Deposit Service](https://www.business.hsbc.com/en-gb/products/tokenised-deposit-service); [Banco Central do Brasil: Drex technical note](https://www.bcb.gov.br/content/estabilidadefinanceira/real_digital_docs/drex_referencias_basicas_nov2023.pdf#page=7).
- [Rayls: Sovereign deposit design](https://docs.rayls.com/docs/rayls-node-use-cases-tokenised-deposit?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave); [Rayls: BRL1 and BRL1.p contract addresses](https://docs.rayls.com/docs/get-brl1p?utm_source=github&utm_medium=community&utm_campaign=the_rail&utm_content=cgtdave#token-addresses).
- [November 16 message with both receipts](https://layerzeroscan.com/tx/0x2424d9d1efad2fd3c48ab8e793998643fdc6084430457dc6f5113501c8a33a3b); [November 23 message with both receipts](https://layerzeroscan.com/tx/0x88d28068bca62ff4a5d82513612edd79a7a182a45948cd7042ff99944894aa17).
- [Saved explorer fields](evidence/bridge_observations.json), [pinned packet sources](evidence/source_pins.json) and [step-by-step verification](REPRODUCE.md).
