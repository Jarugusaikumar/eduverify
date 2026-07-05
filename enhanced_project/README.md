# Blockchain Certificate Verification System
## Ethereum + Ganache + Django + MySQL
# EduVerify

EduVerify is a blockchain-based certificate verification system.  
It allows institutions to issue certificates securely and enables companies or individuals to verify them online.

---

## 🚀 Features
- Blockchain-powered certificate registry
- Secure certificate upload and verification
- Role-based dashboards (Authority, Company, Student)
- QR code generation for certificates
- Django backend with Solidity smart contracts

---

## 🛠️ Tech Stack
- **Backend:** Django, Python
- **Blockchain:** Solidity, Web3
- **Database:** SQL Server / SQLite
- **Frontend:** HTML, CSS, Bootstrap
- **Other:** QR code utilities

---

## 📂 Project Structure

---

## How Blockchain Works in This Project

```
University uploads certificate.pdf
         ↓
Django reads file bytes → SHA-256 hash (64-char hex)
  Example: a3f1c7d2e8b9...4f9  ← This IS the certificate's fingerprint
         ↓
Django sends hash to Ganache smart contract (storeCertificate)
         ↓
Ganache mines a block → returns:
  eth_tx_hash      = 0xabc123...  ← Ethereum transaction proof
  eth_block_number = 5            ← Block number on blockchain
         ↓
Both stored in MySQL database
         ↓
Company verifies → Django checks hash on Ganache (verifyCertificate)
  → Hash found on-chain = GENUINE certificate ✅
  → Hash not found      = FAKE / TAMPERED ❌
```

---

## Installation Steps

### Step 1 — Install Python packages
```bash
pip install Django mysqlclient Pillow web3 py-solc-x
```

### Step 2 — Install and Start Ganache
1. Download Ganache: https://trufflesuite.com/ganache/
2. Open Ganache → Click **Quickstart Ethereum**
3. Make sure it runs on **port 7545** (default)
4. You will see 10 accounts each with 100 ETH (test money)

### Step 3 — Deploy Smart Contract
```bash
python blockchain/deploy_contract.py
```
This will print:
```
Contract Address : 0xAbCd1234...
Deployer Account : 0xYourAccount0...
```

### Step 4 — Configure blockchain_utils.py
Open `blockchain/blockchain_utils.py` and set:
```python
CONTRACT_ADDRESS  = "0xAbCd1234..."   # from Step 3 output
OWNER_ADDRESS     = "0xYourAccount0..." # Account[0] from Ganache UI
OWNER_PRIVATE_KEY = "0xYourPrivKey..."  # click key icon in Ganache → Account[0]
```

### Step 5 — Create MySQL Database
Run in phpMyAdmin SQL tab:
```sql
CREATE DATABASE IF NOT EXISTS blockchain_cert_db;
```

### Step 6 — Migrate Database
```bash
python manage.py migrate
```

### Step 7 — Run Server
```bash
python manage.py runserver
```

Open: http://127.0.0.1:8000

---

## What You See After Upload

| Field | Example | Meaning |
|-------|---------|---------|
| Certificate File Hash | `a3f1c7d2...` | SHA-256 of the actual PDF/image file bytes |
| Ethereum TX Hash | `0xabc123...` | Proof it was stored on Ganache blockchain |
| Block Number | `5` | Which block on Ganache contains this transaction |

---

## Project Structure
```
blockchain_cert_project/
├── blockchain/
│   ├── CertificateRegistry.sol   ← Solidity smart contract
│   ├── blockchain_utils.py       ← Web3 bridge (Django ↔ Ganache)
│   └── deploy_contract.py        ← Run once to deploy contract
├── certificates/
│   ├── models.py                 ← Database models (with eth_tx_hash field)
│   ├── views.py                  ← Business logic + blockchain calls
│   ├── urls.py
│   └── templates/
├── manage.py
└── requirements.txt
```
