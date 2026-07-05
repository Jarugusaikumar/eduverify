"""
blockchain_utils.py
=====================================================
Bridge between Django and Ganache (Ethereum blockchain).

CONFIGURE THESE 3 THINGS after deploying contract:
  1. CONTRACT_ADDRESS  → paste from deploy_contract.py output
  2. OWNER_ADDRESS     → Account[0] address from Ganache UI
  3. OWNER_PRIVATE_KEY → click key icon in Ganache → copy private key

WHAT HAPPENS WHEN A CERTIFICATE IS UPLOADED:
  1. Django reads the uploaded PDF/image file bytes
  2. Computes SHA-256 hash of those file bytes
  3. Sends that hash to Ganache via storeCertificate()
  4. Ganache mines a block → returns tx_hash + block_number
  5. tx_hash and file_hash stored in MySQL
  6. This tx_hash is your REAL Ethereum blockchain proof
=====================================================
"""

import hashlib
from web3 import Web3

GANACHE_URL       = "http://127.0.0.1:7545"
CONTRACT_ADDRESS  = "0x273715dB456ed2eFdF2c41de38780766A4CF75b5"    
OWNER_ADDRESS     = "0xe1d8F2D84A9d6a2514Fd371A88d2a70A499fc855"    
OWNER_PRIVATE_KEY = "0x34a3ca21a273da9f7066161f1cce500a39e1adb17b5def0818e016252b531697"          


CONTRACT_ABI = [
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "inputs": [
            {"internalType": "bytes32", "name": "_fileHash",  "type": "bytes32"},
            {"internalType": "string",  "name": "_studentId", "type": "string"},
            {"internalType": "string",  "name": "_course",    "type": "string"},
            {"internalType": "string",  "name": "_year",      "type": "string"},
            {"internalType": "string",  "name": "_issuedBy",  "type": "string"}
        ],
        "name": "storeCertificate",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "bytes32", "name": "_fileHash", "type": "bytes32"}
        ],
        "name": "verifyCertificate",
        "outputs": [
            {"internalType": "bool",    "name": "exists",    "type": "bool"},
            {"internalType": "string",  "name": "studentId", "type": "string"},
            {"internalType": "string",  "name": "course",    "type": "string"},
            {"internalType": "string",  "name": "year",      "type": "string"},
            {"internalType": "string",  "name": "issuedBy",  "type": "string"},
            {"internalType": "uint256", "name": "issuedAt",  "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "bytes32", "name": "_fileHash", "type": "bytes32"}
        ],
        "name": "revokeCertificate",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "owner",
        "outputs": [{"internalType": "address", "name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True,  "internalType": "bytes32", "name": "fileHash",  "type": "bytes32"},
            {"indexed": False, "internalType": "string",  "name": "studentId", "type": "string"},
            {"indexed": False, "internalType": "string",  "name": "course",    "type": "string"},
            {"indexed": False, "internalType": "string",  "name": "year",      "type": "string"},
            {"indexed": False, "internalType": "string",  "name": "issuedBy",  "type": "string"},
            {"indexed": False, "internalType": "uint256", "name": "issuedAt",  "type": "uint256"}
        ],
        "name": "CertificateStored",
        "type": "event"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "bytes32", "name": "fileHash", "type": "bytes32"}
        ],
        "name": "CertificateRevoked",
        "type": "event"
    }
]


def _get_w3():
    return Web3(Web3.HTTPProvider(GANACHE_URL))

def _get_contract(w3):
    return w3.eth.contract(
        address=Web3.to_checksum_address(CONTRACT_ADDRESS),
        abi=CONTRACT_ABI
    )

def is_ganache_running():
    """Returns True if Ganache is running and reachable."""
    try:
        return _get_w3().is_connected()
    except Exception:
        return False



def hash_certificate_file(file_obj) -> str:
    """
    Compute SHA-256 hash of the actual uploaded certificate file bytes.
    This is the REAL fingerprint of the document itself.
    Same file = same hash. Any change to file = completely different hash.
    """
    sha256 = hashlib.sha256()
    file_obj.seek(0)
    while chunk := file_obj.read(8192):
        sha256.update(chunk)
    file_obj.seek(0)
    return sha256.hexdigest()   # 64-char hex string

# =====================================================
# STORE ON BLOCKCHAIN
# =====================================================

def store_on_blockchain(file_hash_hex: str, student_id: str,
                        course: str, year: str, issued_by: str) -> dict:
    """
    Store a certificate's file hash permanently on the Ganache blockchain.

    Parameters:
      file_hash_hex : SHA-256 hex string of the certificate file
      student_id    : Student roll number
      course        : Course / degree name
      year          : Year of completion
      issued_by     : University / authority name

    Returns dict:
      success      : True/False
      tx_hash      : Ethereum transaction hash (0x...)
      block_number : Block number in Ganache
      file_hash    : The same file_hash_hex passed in
      error        : Error message if failed
    """
    try:
        w3 = _get_w3()

        if not w3.is_connected():
            return {
                'success': False,
                'error'  : 'Ganache is not running. Start Ganache on port 7545.'
            }

        contract = _get_contract(w3)

        # Convert hex string to bytes32 for Solidity
        file_hash_bytes = bytes.fromhex(file_hash_hex)

        # Build transaction
        nonce = w3.eth.get_transaction_count(
            Web3.to_checksum_address(OWNER_ADDRESS)
        )

        txn = contract.functions.storeCertificate(
            file_hash_bytes,
            student_id,
            course,
            year,
            issued_by
        ).build_transaction({
            'from'    : Web3.to_checksum_address(OWNER_ADDRESS),
            'nonce'   : nonce,
            'gas'     : 300000,
            'gasPrice': w3.to_wei('20', 'gwei'),
        })

        # Sign transaction with private key
        signed = w3.eth.account.sign_transaction(txn, private_key=OWNER_PRIVATE_KEY)

        # Send to Ganache
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)

        # Wait for block to be mined
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=60)

        return {
            'success'     : True,
            'tx_hash'     : receipt.transactionHash.hex(),  # Ethereum tx hash
            'block_number': receipt.blockNumber,
            'gas_used'    : receipt.gasUsed,
            'file_hash'   : file_hash_hex,
            'error'       : None,
        }

    except Exception as e:
        return {
            'success': False,
            'tx_hash': None,
            'error'  : str(e),
        }

# =====================================================
# VERIFY ON BLOCKCHAIN
# =====================================================

def verify_on_blockchain(file_hash_hex: str) -> dict:
    """
    Verify a certificate by checking its hash on the Ganache blockchain.

    Pass the SHA-256 hex of the certificate file.
    Returns on-chain data — if exists=False the certificate was NEVER registered.

    Returns dict:
      success   : True/False
      exists    : True = certificate is on-chain (GENUINE)
      student_id, course, year, issued_by, issued_at
      error     : Error message if call failed
    """
    try:
        w3 = _get_w3()

        if not w3.is_connected():
            return {'success': False, 'exists': False,
                    'error': 'Ganache is not running.'}

        contract        = _get_contract(w3)
        file_hash_bytes = bytes.fromhex(file_hash_hex)

        exists, student_id, course, year, issued_by, issued_at = \
            contract.functions.verifyCertificate(file_hash_bytes).call()

        return {
            'success'   : True,
            'exists'    : exists,
            'student_id': student_id,
            'course'    : course,
            'year'      : year,
            'issued_by' : issued_by,
            'issued_at' : issued_at,
            'error'     : None,
        }

    except Exception as e:
        return {'success': False, 'exists': False, 'error': str(e)}

# =====================================================
# CONNECTION STATUS
# =====================================================

def get_blockchain_status() -> dict:
    """Return Ganache connection status — shown in Django admin/dashboard."""
    try:
        w3       = _get_w3()
        connected = w3.is_connected()
        return {
            'connected'      : connected,
            'ganache_url'    : GANACHE_URL,
            'contract'       : CONTRACT_ADDRESS,
            'network_id'     : w3.eth.chain_id if connected else None,
            'latest_block'   : w3.eth.block_number if connected else None,
            'accounts'       : len(w3.eth.accounts) if connected else 0,
        }
    except Exception as e:
        return {'connected': False, 'error': str(e), 'ganache_url': GANACHE_URL}
