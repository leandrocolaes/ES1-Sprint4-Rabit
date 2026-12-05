"""Hash com salt para PIN e resposta de segurança (RNF-6): nunca guardamos texto puro."""
import hashlib
import hmac
import secrets


class ServicoHash:
    ITERACOES = 120_000

    def gerar_salt(self) -> str:
        return secrets.token_hex(16)

    def gerar_hash(self, valor: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", valor.encode("utf-8"), bytes.fromhex(salt), self.ITERACOES).hex()

    def verificar(self, valor: str, salt: str, hash_esperado: str) -> bool:
        return hmac.compare_digest(self.gerar_hash(valor, salt), hash_esperado)
