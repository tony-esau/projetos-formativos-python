"""Senhas: o sistema guarda só um resumo (hash), nunca a senha em si.

O hash é uma conta de mão única: da senha se chega ao hash, mas do hash
não se volta à senha. Para conferir uma senha digitada, o sistema faz a
mesma conta e compara os resultados.

O sal é um valor aleatório diferente para cada senha. Sem ele, duas
pessoas com a mesma senha teriam o mesmo hash, e tabelas prontas de
hashes de senhas comuns quebrariam todas de uma vez.
"""

import hashlib
import hmac
import secrets

from rh.excecoes import SenhaInvalida

TAMANHO_MINIMO = 6
# O PBKDF2 repete a conta muitas vezes de propósito: para quem confere
# uma senha, é um instante; para quem tenta milhões, fica caro demais.
ITERACOES = 600_000


def validar_senha(senha: str):
    """Levanta SenhaInvalida se a senha nova não segue as regras."""

    if len(senha) < TAMANHO_MINIMO:
        raise SenhaInvalida(
            f"A senha precisa ter pelo menos {TAMANHO_MINIMO} caracteres.")
    if senha != senha.strip():
        raise SenhaInvalida("A senha não pode começar nem terminar com "
                            "espaço.")


def _calcular(senha: str, sal: str, iteracoes: int) -> str:
    """O hash da senha com esse sal, em hexadecimal."""

    return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"),
                               bytes.fromhex(sal), iteracoes).hex()


def gerar_hash(senha: str) -> dict:
    """Valida a senha e devolve o que deve ser guardado no lugar dela.

    As iterações também são guardadas: se um dia o número aumentar, as
    senhas antigas continuam sendo conferidas com o número delas.
    """

    validar_senha(senha)
    sal = secrets.token_hex(16)
    return {"sal": sal, "iteracoes": ITERACOES,
            "hash": _calcular(senha, sal, ITERACOES)}


def conferir_senha(senha: str, guardada: dict) -> bool:
    """True se a senha digitada gera o mesmo hash que foi guardado.

    compare_digest compara em tempo constante: não termina mais cedo
    no primeiro caractere diferente, o que daria pistas a um atacante.
    """

    calculado = _calcular(senha, guardada["sal"], guardada["iteracoes"])
    return hmac.compare_digest(calculado, guardada["hash"])
