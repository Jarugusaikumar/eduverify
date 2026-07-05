"""
deploy_contract.py
=====================================================
Run this ONCE after starting Ganache to deploy the
CertificateRegistry smart contract.

STEPS:
  1. pip install web3 py-solc-x
  2. Open Ganache → Quickstart Ethereum (port 7545)
  3. Run: python blockchain/deploy_contract.py
  4. Copy the CONTRACT ADDRESS shown at the end
  5. Paste it into blockchain/blockchain_utils.py
=====================================================
"""

import json, os, sys

try:
    from web3 import Web3
    from solcx import compile_standard, install_solc
except ImportError:
    print("ERROR: Install required packages first:")
    print("  pip install web3 py-solc-x")
    sys.exit(1)

GANACHE_URL   = "http://127.0.0.1:7545"
CONTRACT_FILE = os.path.join(os.path.dirname(__file__), "CertificateRegistry.sol")

# ── Connect to Ganache ──────────────────────────
print(f"\nConnecting to Ganache at {GANACHE_URL} ...")
w3 = Web3(Web3.HTTPProvider(GANACHE_URL))

if not w3.is_connected():
    print("\nERROR: Cannot connect to Ganache!")
    print("  → Open Ganache desktop app")
    print("  → Click 'Quickstart Ethereum'")
    print("  → Make sure port is 7545")
    sys.exit(1)

print(f"Connected! Network ID: {w3.eth.chain_id}")
deployer = w3.eth.accounts[0]
balance  = w3.from_wei(w3.eth.get_balance(deployer), 'ether')
print(f"Deployer: {deployer}")
print(f"Balance : {balance} ETH\n")

# ── Compile contract ────────────────────────────
print("Installing Solidity compiler (0.8.0) ...")
install_solc("0.8.0")

print("Compiling CertificateRegistry.sol ...")
with open(CONTRACT_FILE, "r") as f:
    source = f.read()

compiled = compile_standard({
    "language": "Solidity",
    "sources": {"CertificateRegistry.sol": {"content": source}},
    "settings": {"outputSelection": {"*": {"*": ["abi", "evm.bytecode"]}}}
}, solc_version="0.8.0")

abi      = compiled["contracts"]["CertificateRegistry.sol"]["CertificateRegistry"]["abi"]
bytecode = compiled["contracts"]["CertificateRegistry.sol"]["CertificateRegistry"]["evm"]["bytecode"]["object"]
print("Compilation successful!")

# Save ABI
abi_path = os.path.join(os.path.dirname(__file__), "contract_abi.json")
with open(abi_path, "w") as f:
    json.dump(abi, f, indent=2)
print(f"ABI saved → {abi_path}")

# ── Deploy ──────────────────────────────────────
print("\nDeploying contract to Ganache ...")
tx_hash = w3.eth.send_transaction({
    'from': deployer,
    'data': '0x' + bytecode,
    'gas' : 2000000,
})
receipt          = w3.eth.wait_for_transaction_receipt(tx_hash)
contract_address = receipt.contractAddress

print(f"\n{'='*55}")
print(f"  CONTRACT DEPLOYED SUCCESSFULLY!")
print(f"{'='*55}")
print(f"  Contract Address : {contract_address}")
print(f"  Transaction Hash : {receipt.transactionHash.hex()}")
print(f"  Block Number     : {receipt.blockNumber}")
print(f"  Gas Used         : {receipt.gasUsed}")
print(f"{'='*55}")
print(f"\nNEXT STEPS:")
print(f"  1. Open: blockchain/blockchain_utils.py")
print(f"  2. Set: CONTRACT_ADDRESS = \"{contract_address}\"")
print(f"  3. Set: OWNER_ADDRESS = \"{deployer}\"")
print(f"  4. In Ganache UI → click key icon next to Account[0]")
print(f"     Copy the private key → set OWNER_PRIVATE_KEY")
print(f"  5. Run: python manage.py runserver")
print(f"{'='*55}\n")
