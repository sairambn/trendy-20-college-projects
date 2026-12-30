# ChainCert Verify — Project Report & Viva Handbook

## 1. Abstract
Fake academic certificates undermine employer trust and university credibility. **ChainCert Verify** implements a lightweight, tamper-evident credential ledger using SHA-256 cryptographic hashing, binary Merkle trees, and Proof-of-Work (PoW) block mining. Universities issue credentials anchored in hash-linked blocks, employers verify authenticity instantly via Certificate ID or QR pass, and any unauthorized database modification immediately breaks leaf hashes, Merkle roots, and block integrity checks.

## 2. Existing vs Proposed System
Manual transcript verification takes days or weeks and centralized databases can be silently altered by privileged insiders. ChainCert Verify guarantees cryptographic tamper-evidence with instant offline verification and zero gas fees.

## 3. Core Algorithms & Formulas
1. **SHA-256 Digest**: $h = \text{SHA256}(\text{CanonicalJSON}(C))$.
2. **Binary Merkle Root**: Pairs adjacent leaf hashes $h_{parent} = \text{SHA256}(h_L \| h_R)$ bottom-up (duplicating odd nodes).
3. **Proof-of-Work**: Finds nonce $n$ such that $\text{SHA256}(index \| ts \| prevHash \| merkleRoot \| n)$ begins with $d$ leading zeros.
4. **Full Chain Audit**: Verifies `prev_hash` linkage, every certificate leaf digest, Merkle root, block hash, and PoW difficulty.

## 4. Database Schema
- `blocks`: `block_index`, `timestamp`, `prev_hash`, `merkle_root`, `nonce`, `difficulty`, `block_hash`, `mine_ms`
- `certificates`: `cert_id`, `block_index`, `student_name`, `roll_number`, `degree`, `department`, `institution`, `cgpa`, `issue_date`, `cert_hash`, `revoked`
- `verify_logs`: `id`, `cert_id`, `result`, `checked_at`

## 5. Testing & Results
Verified via `tests/test_app.py`: Merkle avalanche effect, PoW difficulty enforcement, valid seeded chain, tamper detection (`TAMPERED`), restoration (`VERIFIED`), QR matrix generation, and live REST API tests.

## 6. References (IEEE)
1. S. Nakamoto, "Bitcoin: A Peer-to-Peer Electronic Cash System," 2008.
2. R. C. Merkle, "A Digital Signature Based on a Conventional Encryption Function," *CRYPTO '87*, 1987.
3. NIST FIPS 180-4, *Secure Hash Standard (SHS)*, 2015.

## 7. 15 Viva Questions & Answers
1. **What is the avalanche effect in SHA-256?** Flipping 1 bit in input drastically changes ~50% of output bits.
2. **Why use canonical JSON sorting?** Guarantees identical key ordering so hashes stay deterministic.
3. **What is a Merkle tree?** Binary hash tree summarizing all records in a block into a single root digest.
4. **Why duplicate the last node for odd leaf counts?** Ensures balanced pairwise hashing at every tree level.
5. **What is the Genesis block?** Block `#0` with `prev_hash` of 64 zeros anchoring the chain.
6. **What is Proof-of-Work?** Computationally demanding puzzle requiring a hash with `d` leading zeros, making history rewriting expensive.
7. **How does tamper detection work?** Recomputed leaf SHA-256 no longer matches stored `cert_hash` or block `merkle_root`.
8. **Why is PoW difficulty adjustable?** Demonstrates speed vs security trade-off (`2` vs `4` leading zeros).
9. **How is certificate revocation handled?** Via an explicit `revoked` status flag without deleting immutable history.
10. **Does this require cryptocurrency/gas?** No — it is a permissioned/academic consortium-style ledger with zero gas cost.
11. **What happens if a middle block is edited?** Every downstream block's `prev_hash` link breaks.
12. **What is SHA-256 output size?** 256 bits (64 hexadecimal characters).
13. **Is SQLite secure against DBA tampering alone?** No — that is why cryptographic hash chaining exposes silent DB edits immediately.
14. **How could universities deploy it across campuses?** Sync block headers across multi-university validator nodes using PBFT/Raft consensus.
15. **What is the verification time complexity?** $O(1)$ leaf lookup + $O(\log n)$ Merkle verification per block.
