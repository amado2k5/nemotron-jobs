# Blockchain Privacy Software â Research Report (2025â2026)

**Scope and method.** This is a factual, neutral survey of blockchain privacy software as of 2025â2026. It covers privacy coins and protocols, privacy layers on transparent chains, wallet-level tooling, the underlying zero-knowledge cryptography, and the regulatory environment. It is research, not financial advice, and does not endorse any tool for evading lawful controls. One point was checked against the Wikipedia REST summary API (Tornado Cash); otherwise the content relies on domain knowledge. Where a date or legal status is uncertain, it is flagged rather than asserted.

---

## 1. Privacy Coins and Native Protocols

These are layer-1 blockchains (or native tokens) where privacy is a core feature of the chain itself, not an add-on.

### Monero (XMR)
**Chain:** Monero (own proof-of-work chain, RandomX). **Privacy model:** Privacy by default. Every transaction hides sender (ring signatures / RingCT), recipient (stealth addresses), and amount (confidential transactions; range proofs via Bulletproofs, upgraded to Bulletproofs+). View keys allow selective disclosure (audit without spending). **Maturity:** Mature; live since 2014; the most widely used privacy coin by transaction volume and exchange listings historically. An upgrade to full-chain membership proofs (FCMP++) is in progress to replace ring signatures with stronger, constant-size anonymity sets. **Trust assumptions:** Purely cryptographic; no trusted setup for Bulletproofs; security rests on ring signature / discrete-log assumptions and on users not reusing addresses or linking off-chain identity. **Regulatory pressure:** Most delisted privacy coin; removed from many centralized exchanges (Binance, OKX, Kraken UK, Bittrex, etc.) across jurisdictions.

### Zcash (ZEC)
**Chain:** Zcash (own proof-of-work chain, Equihash; Bitcoin fork lineage). **Privacy model:** Optional privacy. Users choose between transparent "t-addresses" (Bitcoin-like, public) and shielded "z-addresses." Shielded transactions use zk-SNARKs (Groth16 for the Sapling pool; the Orchard pool, activated 2022, uses Halo 2, which removes the per-circuit trusted setup). Unified Addresses combine transparent and shielded receivers in one address. **Maturity:** Mature; live since 2016. Shielded adoption is a minority of transaction value; most exchange inflows/outflows remain transparent. **Trust assumptions:** Sapling depends on the original multi-party ceremony parameters (toxic waste); Orchard/Halo 2 removes that specific setup but still relies on zk-SNARK soundness and correct implementation. Optional (non-default) privacy weakens the anonymity set.

### Dash (DASH)
**Chain:** Dash (proof of work, X11; masternode layer). **Privacy model:** Optional mixing via PrivateSend (a CoinJoin-style scheme run through masternodes). Not cryptographic anonymity: masternodes see inputs/outputs in a mixing round (they cannot steal funds, but a logging or colluding masternode set could deanonymize). Not default. **Maturity:** Mature; privacy is a smaller part of Dash's current positioning (payments / Dash Platform). **Trust assumptions:** Trust in masternode operator behavior during mixing; weaker anonymity set than Monero/Zcash shielded pools.

### Secret Network (SCRT)
**Chain:** Secret Network (Cosmos SDK / Tendermint proof of stake; IBC-connected). **Privacy model:** "Secret contracts"âsmart contracts whose inputs, outputs, and state are encrypted; validators compute over encrypted data and decrypt only via a threshold of validators. Historically relied on trusted execution environments (Intel SGX) for the decryption/key handling; the project has been moving toward a software threshold-encryption / MPC key-management model to reduce TEE dependence. **Maturity:** Live; niche developer ecosystem; used for private tokens, private DeFi, and NFTs with private metadata. **Trust assumptions:** Trust in the validator set meeting the decryption threshold, correct key ceremony, and (historically) TEE hardware integrity; not a trustless anonymity set in the Monero sense.

### Aleo
**Chain:** Aleo (own layer-1; initially Proof of Sufficient Work, transitioning to proof of stake). **Privacy model:** Private by default using zk-SNARKs. Programs are written in the Leo language, compiled to snarkVM, and execution produces a proof; on-chain state is stored as encrypted commitments/records rather than clear balances. Users hold viewing keys for selective disclosure. **Maturity:** Mainnet launched 2024; early-stage, smaller ecosystem. **Trust assumptions:** zk-SNARK soundness and (per proving system) a setup/parameter assumption; correctness of the record model and prover incentives.

### Railgun
**Chain:** Multi-chain privacy protocol (Ethereum mainnet, Arbitrum, Polygon, BNB Chain, others) rather than its own coin. **Privacy model:** zk-SNARK shielded pool. Users deposit assets into a private pool, transact between shielded notes, and withdraw to a fresh address with a zero-knowledge proof; relayers submit transactions to preserve sender IP/address unlinkability. Includes a user-generated "Proof of Innocence" showing funds did not originate from a designated list of illicit deposits. **Maturity:** Live and operational; moderate total value locked relative to mixers; used by individuals and some DAO treasuries. **Trust assumptions:** zk-SNARK cryptography, relayer availability, and the integrity of the Proof-of-Innocence list management.

### Penumbra
**Chain:** Penumbra (Cosmos SDK / Tendermint proof of stake; IBC-connected). **Privacy model:** Private by default. Shielded staking, a shielded AMM (ZSwap using batch auctions to front-run-resistant private swaps), and shielded transfers all use zk-SNARKs (Halo 2âbased, no per-deployment trusted setup). Balances and positions are encrypted; public actions (e.g., governance) are opt-in transparent. **Maturity:** Mainnet-era (2024â2025); emerging. **Trust assumptions:** zk-SNARK soundness (Halo 2 is transparent setup), Cosmos validator set for liveness, and correct implementation of the shielded pool.

---

## 2. Privacy Layers for Transparent Chains (Ethereum, Bitcoin, Solana)

Transparent chains (Bitcoin, Ethereum, Solana) publish all amounts and addresses, so privacy requires a separate protocol or wallet technique.

### Railgun (Ethereum/EVM)
As above: a zk-SNARK shielded pool with relayers and Proof of Innocence. Best characterized as the most widely deployed *active* non-custodial privacy layer on Ethereum post-2022.

### Tornado Cash (Ethereum/EVM)
Non-custodial coin mixer using zk-SNARKs: a user deposits ETH/ERC-20 into a fixed-denomination pool and later withdraws to a fresh address by proving knowledge of a deposit note without revealing which one. Relayers can pay gas for the withdrawal. Deployed 2019; immutable contracts with no admin key. **Status:** OFAC designated Tornado Cash addresses as SDNs in August 2022. Developers were prosecuted (Alexey Pertsev convicted in the Netherlands in May 2024 and sentenced to roughly 64 months; U.S. co-founder Roman Storm indicted and prosecuted; a third developer at large). In 2025 a U.S. federal court held that OFAC exceeded its authority because the immutable Tornado Cash smart contracts are not "property" owned by a foreign national; the protocol's SDN designation was vacated (widely reported as occurring around March 2025). OFAC has not re-designated the protocol as of this writing, but the developer prosecutions stand and other mixers remain sanctioned. Note: a vacated designation is not a legal safe haven for using mixers to launder funds.

### Aztec (Ethereum L2)
Aztec is an Ethereum layer-2 focused on private transactions using zk-SNARKs (UltraPLONK) and the Noir domain-specific language for zk programs. Earlier product "Aztec Connect" (a private bridge to Ethereum DeFi) was wound down as Aztec shifted to a general-purpose privacy L2. Shielded assets and private smart contracts are settled on the L2 with periodic proofs posted to Ethereum. **Maturity:** Live L2; early adoption; developer tooling (Noir) is the most visible output. **Trust assumptions:** zk-SNARKs (UltraPLONK uses a universal/updatable setup), L2 sequencer liveness (decentralizing over time), and Ethereum finality for settlement.

### Penumbra (interchain)
Covered above; reachable to Ethereum/Bitcoin only indirectly via IBC bridges and wrapped assets, so it is better classified as a native chain than an Ethereum layer.

### Silent Swap
Niche/early-stage cross-chain private swap mechanism, discussed mainly around Moneroâtransparent-chain atomic swaps. Limited public documentation, small user base, and no dominant implementation; treat as experimental and verify current status before use.

### Cyclone / Sinbad successors
- **Sinbad.io:** Bitcoin mixer designated by OFAC in November 2023 over a North Korea (Lazarus) nexus; infrastructure seized/shut down.
- **Cyclone Protocol:** A Tornado-Cash-style, multi-chain mixer that saw limited adoption and wound down amid broader mixer pressure.
- **Successors:** After Sinbad's takedown, mixers such as YoMix (Bitcoin) and various coinjoin services filled part of the gap; new mixers continue to appear in a cat-and-mouse dynamic with sanctions and enforcement. Most are higher-risk, lower-liquidity, and frequently short-lived.

---

## 3. Wallet-Level Privacy

These are client applications, not chains. They matter because on transparent chains (Bitcoin especially) the wallet is the primary privacy boundary.

### Wasabi Wallet
Bitcoin desktop wallet (zkSNACKs). Built-in CoinJoin using the ZeroLink/WabiSabi architecture: multiple users combine inputs into one transaction with equal-output denominations, breaking the common-input-ownership heuristic. Tor integration, coin control, and label-based UTXO management. **Status:** The Wasabi software remains open-source and usable, but zkSNACKs announced in 2024 that it was ceasing/winding down the centralized Wasabi CoinJoin coordinator amid regulatory pressure. The WabiSabi protocol specification is public, so community coordinators could in principle run, but default coordinated mixing is effectively discontinued. **Best use:** Bitcoin self-custody with coin control; coordinated CoinJoin no longer reliably available by default.

### Samourai Wallet
Bitcoin mobile wallet known for Whirlpool (CoinJoin), Ricochet (transaction hops), and Stealth Mode. **Status:** In April 2024 the founders (Keonne Rodriguez and William L. Hillion) were arrested and indicted in the U.S. on conspiracy (money laundering) and unlicensed money-transmitting charges; the Samourai website was seized by law enforcement and Whirlpool coordination was shut down. The wallet is effectively defunct/abandoned; defendants were contesting the charges (confirm the current docket/plea status independently). **Best use:** Historical reference; no longer a live service.

### Sparrow Wallet
Bitcoin desktop wallet (Craig Raw). Not a mixer, but a strong privacy-oriented self-custody tool: full coin control, UTXO labels/tags, PayJoin (BIP 78/79) support, Tor, PSBT workflows, hardware-wallet integration, and no KYC by design. **Status:** Active and mature; widely recommended for privacy-conscious Bitcoin users who manage their own UTXOs. **Best use:** Bitcoin self-custody with precise UTXO hygiene and optional PayJoin.

### Cake Wallet
Mobile/desktop wallet built around Monero (also supports Bitcoin, Litecoin, and others via integrated swap partners). Monero transactions inherit Monero's default privacy (ring signatures, stealth amounts, hidden addresses). Non-custodial; includes in-app exchange (third-party liquidity providers, which may require KYC for the swap leg). **Status:** Active. **Best use:** Simple Monero self-custody and occasional swaps; note that the *swap* leg, not the Monero wallet, is where KYC/identity typically enters.

---

## 4. Zero-Knowledge and Privacy Cryptography

| Technique | What it does | Trusted setup? | Proof size / speed | Typical users |
|---|---|---|---|---|
| zk-SNARKs | Succinct non-interactive argument; tiny proofs, fast on-chain verification | Usually yes (circuit-specific or universal SRS; "toxic waste" parameter risk) | Very small; fast verify | Zcash (Sapling), Tornado Cash, Railgun, Aztec (UltraPLONK), Aleo |
| zk-STARKs | Scalable transparent argument; no trusted setup; hash-based, post-quantum-friendly | No (transparent) | Larger proofs; prover-heavy, verify cost grows with computation | StarkNet scaling; some privacy prototypes |
| Bulletproofs / Bulletproofs+ | Short range proofs for confidential amounts; no trusted setup | No | Moderate size; slower verify than SNARKs | Monero (RingCT amounts), some Mimblewimble chains |
| Threshold encryption | Ciphertext decryptable only when a threshold of parties (e.g., validators) collaborates | Depends on key ceremony | N/A (a key-management primitive) | Encrypted mempools (Shutter-style), Secret Network key management, MEV mitigation |
| Stealth addresses | Sender derives a one-time destination address from recipient's public view key + ephemeral key; recipient scans with private spend key | No | N/A | Monero (dual-key); proposed for Ethereum (not widely adopted); recipient unlinkability only |

**How they combine:** A typical privacy stack layers theseâe.g., Monero = stealth addresses + ring signatures + Bulletproof range proofs; Zcash shielded = zk-SNARK + note commitment tree + viewing keys; Railgun/Tornado = zk-SNARK + deposit/withdrawal note tree + relayer; encrypted mempools = threshold encryption so transactions are visible only after inclusion (mitigating front-running and some linkability).

---

## 5. Regulatory Landscape (2025â2026 State of Play)

**Tornado Cash saga.** OFAC's August 2022 SDN designation of Tornado Cash was the watershed: it treated a set of immutable smart contracts as sanctionable property and led to developer arrests (Netherlands; U.S.). The 2025 federal ruling that OFAC exceeded its authorityâbecause immutable contracts are not "property" of a foreign nationalâvacated the protocol designation (reported ~March 2025). That is a meaningful precedent limiting how sanctions apply to code, but it did not legalize laundering, did not free convicted developers, and left other mixers (Sinbad, Samourai's Whirlpool) targeted.

**Delistings.** Centralized exchanges have delisted or delisted privacy coins (notably Monero, and to a lesser degree Zcash and Dash) across multiple jurisdictions, citing compliance cost and regulatory risk. The result is a liquidity fragmentation: privacy coins trade mostly on non-KYC or non-U.S. venues and via peer-to-peer/atomic-swap tools.

**Travel Rule.** FATF Recommendation 15 (the "Travel Rule") requires virtual-asset service providers to collect and transfer originator and beneficiary information for transfers above thresholds (no de minimis under FATF; $1,000 under the U.S. FinCEN proposal historically). Implementation is advancing via the EU's Transfer of Funds Regulation (crypto-asset TFR, part of the MiCA package) and national regimes. Shielded transactions cannot carry counterparty data on-chain, which is a principal reason exchanges drop privacy coins rather than build Travel Rule compliance for them.

**MiCA (EU).** The Markets in Crypto-Assets Regulation is phasing in (stablecoin rules applied mid-2024; full crypto-asset service provider regime through 2024â2025). MiCA does not explicitly ban privacy coins, but it imposes stringent CASP (crypto-asset service provider) authorization, governance, and traceability obligations. Several delistings of privacy assets in Europe have been attributed, in part, to MiCA/TFR compliance economics rather than a direct prohibition.

**2025â2026 summary.** The environment is mixed and shifting: (1) a court pushed back on sanctioning immutable mixer code; (2) developer prosecutions continue and other mixers remain sanctioned; (3) privacy coins remain largely delisted from major regulated exchanges; (4) Travel Rule/MiCA compliance is raising the cost of touching privacy assets through regulated intermediaries; (5) zero-knowledge technology is being adopted more for scalability and compliant identity (selective disclosure) than for anonymity per se. Expect continued cat-and-mouse between protocol privacy, enforcement, and exchange listing policy.

---

## 6. Comparison Table

| Tool | Chain | Privacy model | Status | Best use case |
|---|---|---|---|---|
| Monero | Monero (PoW) | Default privacy: rings + stealth + amounts hidden | Active; heavily delisted | Default-private payments |
| Zcash | Zcash (PoW) | Optional shielded zk-SNARKs (Sapling/Orchard) | Active; optional privacy | Selective disclosure / audits |
| Dash | Dash (PoW + masternodes) | Optional CoinJoin (PrivateSend) | Active; privacy de-emphasized | Light optional mixing |
| Secret Network | Cosmos (PoS, IBC) | Encrypted state contracts; threshold decryption (TEEâMPC transition) | Active; niche | Private smart contracts / private tokens |
| Aleo | Aleo (L1) | Private-by-default zk-SNARK smart contracts (Leo) | Active; early mainnet | Private programmable applications |
| Railgun | Ethereum + EVM L2s | zk-SNARK shielded pool + relayers + Proof of Innocence | Active | Ethereum/EVM asset privacy |
| Tornado Cash | Ethereum/EVM | zk-SNARK non-custodial mixer | Protocol designation vacated (2025 court ruling); developers prosecuted | Historical / censored-resistance reference; legal risk remains |
| Aztec | Ethereum L2 | zk-SNARK (UltraPLONK) private L2; Noir language | Active; early adoption | Private L2 transactions and contracts |
| Penumbra | Cosmos (PoS, IBC) | Default-private shielded pool, ZSwap AMM, private staking | Active; emerging | Interchain private DeFi and staking |
| Silent Swap | Cross-chain (Monero-adjacent) | Atomic-swap privacy | Experimental / limited | Niche cross-chain private swaps |
| Cyclone / Sinbad successors | Multi-chain / Bitcoin | Mixer or coinjoin-style | Mostly shut down or successor services (e.g., YoMix) | High-risk, short-lived mixing; avoid |
| Wasabi | Bitcoin | CoinJoin (ZeroLink/WabiSabi); coordinator discontinued 2024 | Software active; default coordinator ended | Bitcoin UTXO management; coin control |
| Samourai | Bitcoin | Whirlpool CoinJoin, Ricochet | Defunct (founders indicted 2024; service seized) | Reference only |
| Sparrow | Bitcoin | Coin control, PayJoin, Tor, labels | Active, mature | Privacy-conscious Bitcoin self-custody |
| Cake Wallet | Monero (+ others via swaps) | Monero default privacy; non-custodial | Active | Simple Monero self-custody |

---

## Bottom Line

Blockchain privacy is not a single product but a stack: native private chains (Monero, Zcash, Aleo, Penumbra, Secret), layer protocols on transparent chains (Railgun, Aztec, Tornado Cash), and wallet practices (Sparrow, Cake; Wasabi and Samourai are curtailed). The cryptography is mature (zk-SNARKs, STARKs, Bulletproofs, threshold encryption, stealth addresses), but the binding constraint in 2025â2026 is regulatory, not technical: privacy coins are widely delisted, mixer developers have been prosecuted, the Travel Rule and MiCA raise compliance costs for regulated intermediaries, and the Tornado Cash court rulingâwhile a meaningful limit on sanctioning immutable codeâdid not create a legal safe harbor. For users, the practical advice is neutral and process-oriented: assume transparent-chain activity is public unless you deliberately use a privacy tool, understand each tool's trust assumptions (trusted setup, relayer, validator threshold, coordinator), confirm the current legal status of any mixer before use, and treat this report as research, not financial or legal advice.