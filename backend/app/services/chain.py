import json
from functools import lru_cache

from eth_account import Account
from web3 import Web3

from app.config import settings


class ChainService:
    def __init__(self):
        self.w3 = Web3(Web3.HTTPProvider(settings.chain_rpc_url))
        with open(settings.contract_abi_path, encoding="utf-8") as f:
            abi = json.load(f)["abi"]
        self.contract = self.w3.eth.contract(
            address=Web3.to_checksum_address(settings.contract_address), abi=abi)
        self.owner = Account.from_key(settings.chain_owner_private_key)

    def _send(self, tx_fn, account) -> str:
        tx = tx_fn.build_transaction({
            "from": account.address,
            "nonce": self.w3.eth.get_transaction_count(account.address),
            "chainId": self.w3.eth.chain_id,
        })
        signed = account.sign_transaction(tx)
        # web3 v7 : raw_transaction ; web3 v6 : rawTransaction
        raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction
        tx_hash = self.w3.eth.send_raw_transaction(raw)
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
        if receipt.status != 1:
            raise RuntimeError("Transaction rejetée par le contrat")
        return tx_hash.hex()

    def fund(self, address: str, eth: float = 1.0) -> None:
        tx = {
            "from": self.owner.address, "to": address,
            "value": self.w3.to_wei(eth, "ether"),
            "nonce": self.w3.eth.get_transaction_count(self.owner.address),
            "gas": 21000, "chainId": self.w3.eth.chain_id,
            "gasPrice": self.w3.eth.gas_price,
        }
        signed = self.owner.sign_transaction(tx)
        raw = getattr(signed, "raw_transaction", None) or signed.rawTransaction
        self.w3.eth.wait_for_transaction_receipt(self.w3.eth.send_raw_transaction(raw))

    def add_issuer(self, address: str) -> str:
        return self._send(self.contract.functions.addIssuer(Web3.to_checksum_address(address)), self.owner)

    def issue(self, hash_hex: str, account) -> str:
        return self._send(self.contract.functions.issue(bytes.fromhex(hash_hex)), account)

    def revoke(self, hash_hex: str, account) -> str:
        return self._send(self.contract.functions.revoke(bytes.fromhex(hash_hex)), account)

    def verify(self, hash_hex: str) -> dict:
        exists, issuer, issued_at, revoked, revoked_at = \
            self.contract.functions.verify(bytes.fromhex(hash_hex)).call()
        return {"exists": exists, "issuer": issuer, "issued_at": issued_at,
                "revoked": revoked, "revoked_at": revoked_at}


@lru_cache
def get_chain() -> ChainService:
    return ChainService()