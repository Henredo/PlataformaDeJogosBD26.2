"""Autenticação sem dependências externas.

- Senhas: PBKDF2-HMAC-SHA256 com sal aleatório por usuário.
- Sessão: token assinado (HS256, formato JWT) com prazo de validade.
- Limitador de tentativas de login em memória.

Este módulo não acessa o banco; a leitura e a gravação de usuários ficam em app.py.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from functools import lru_cache

ITERACOES = 600_000
LIMITE_ITERACOES = 5_000_000
PADRAO_LOGIN = re.compile(r"^[a-z0-9_.-]{3,50}$")


class TokenInvalido(Exception):
    """Token ausente, malformado, adulterado ou expirado."""


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _b64d(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def hash_senha(senha: str, iteracoes: int = ITERACOES) -> str:
    sal = secrets.token_bytes(16)
    derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, iteracoes)
    return f"pbkdf2_sha256${iteracoes}${_b64(sal)}${_b64(derivado)}"


def verificar_senha(senha: str, armazenado: str) -> bool:
    try:
        algoritmo, iteracoes, sal, esperado = armazenado.split("$")
        iteracoes = int(iteracoes)
        if algoritmo != "pbkdf2_sha256" or not 1 <= iteracoes <= LIMITE_ITERACOES:
            return False
        derivado = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), _b64d(sal), iteracoes)
        return hmac.compare_digest(derivado, _b64d(esperado))
    except (ValueError, AttributeError):
        return False


@lru_cache(maxsize=1)
def hash_falso() -> str:
    """Hash descartável para gastar o mesmo tempo quando o login não existe."""
    return hash_senha(secrets.token_hex(8))


def validar_login(login: str) -> str:
    texto = str(login).strip().lower()
    if not PADRAO_LOGIN.fullmatch(texto):
        raise ValueError(
            "O login deve ter de 3 a 50 caracteres: letras, números, ponto, hífen ou sublinhado."
        )
    return texto


def validar_senha(senha) -> str:
    if not isinstance(senha, str) or not 8 <= len(senha) <= 128:
        raise ValueError("A senha deve ter de 8 a 128 caracteres.")
    return senha


def _assinar(conteudo: str, segredo: str) -> str:
    return _b64(hmac.new(segredo.encode("utf-8"), conteudo.encode("ascii"), hashlib.sha256).digest())


def criar_token(login: str, segredo: str, horas: float = 8, agora: float | None = None) -> tuple[str, int]:
    """Gera o token e devolve também o instante de expiração (epoch, em segundos)."""
    emitido = int(agora if agora is not None else time.time())
    expira = emitido + int(horas * 3600)
    cabecalho = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    corpo = _b64(json.dumps({"sub": login, "iat": emitido, "exp": expira}, separators=(",", ":")).encode())
    conteudo = f"{cabecalho}.{corpo}"
    return f"{conteudo}.{_assinar(conteudo, segredo)}", expira


def validar_token(token: str, segredo: str, agora: float | None = None) -> dict:
    try:
        cabecalho_b64, corpo_b64, assinatura = token.split(".")
        if not hmac.compare_digest(_assinar(f"{cabecalho_b64}.{corpo_b64}", segredo), assinatura):
            raise TokenInvalido("Assinatura inválida.")
        cabecalho = json.loads(_b64d(cabecalho_b64))
        if not isinstance(cabecalho, dict) or cabecalho.get("alg") != "HS256":
            raise TokenInvalido("Algoritmo não aceito.")
        corpo = json.loads(_b64d(corpo_b64))
    except TokenInvalido:
        raise
    except (ValueError, TypeError, AttributeError) as erro:
        raise TokenInvalido("Token malformado.") from erro
    expira = corpo.get("exp") if isinstance(corpo, dict) else None
    if isinstance(expira, bool) or not isinstance(expira, int):
        raise TokenInvalido("Token sem validade.")
    if expira <= (agora if agora is not None else time.time()):
        raise TokenInvalido("Token expirado.")
    if not isinstance(corpo.get("sub"), str) or not corpo["sub"]:
        raise TokenInvalido("Token sem usuário.")
    return corpo


class LimitadorTentativas:
    """Bloqueia uma chave após `maximo` falhas dentro de `janela` segundos."""

    def __init__(self, maximo: int = 5, janela: int = 300):
        self.maximo = maximo
        self.janela = janela
        self._falhas: dict[str, list[float]] = {}
        self._trava = threading.Lock()

    def _recentes(self, chave: str, agora: float) -> list[float]:
        recentes = [t for t in self._falhas.get(chave, []) if agora - t < self.janela]
        if recentes:
            self._falhas[chave] = recentes
        else:
            self._falhas.pop(chave, None)
        return recentes

    def bloqueado(self, chave: str, agora: float | None = None) -> int:
        """Segundos restantes de bloqueio (0 se liberado)."""
        agora = agora if agora is not None else time.time()
        with self._trava:
            recentes = self._recentes(chave, agora)
            if len(recentes) < self.maximo:
                return 0
            return max(1, int(self.janela - (agora - recentes[0])))

    def registrar_falha(self, chave: str, agora: float | None = None) -> None:
        agora = agora if agora is not None else time.time()
        with self._trava:
            self._recentes(chave, agora)
            self._falhas.setdefault(chave, []).append(agora)

    def limpar(self, chave: str) -> None:
        with self._trava:
            self._falhas.pop(chave, None)
