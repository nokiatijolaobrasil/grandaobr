#!/usr/bin/env python3
"""Gera e opcionalmente testa usernames curtos para Discord via serviço externo."""

from __future__ import annotations

import argparse
import json
import random
import string
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ALLOWED_CHARS = string.ascii_lowercase + string.digits + "_."


def load_blocked_names(path: str | None) -> set[str]:
    """Carrega nomes já usados/indisponíveis (um por linha), em minúsculo."""
    if not path:
        return set()

    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    return {
        line.strip().lower()
        for line in file_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def is_valid_candidate(name: str) -> bool:
    """Valida regras básicas compatíveis com username do Discord."""
    if not 2 <= len(name) <= 4:
        return False
    if not name.endswith("7"):
        return False
    if ".." in name:
        return False
    if name.startswith(".") or name.endswith("."):
        return False
    if all(ch.isdigit() for ch in name):
        return False
    return all(ch in ALLOWED_CHARS for ch in name)


def generate_candidate(length: int, rng: random.Random) -> str:
    core = "".join(rng.choice(ALLOWED_CHARS) for _ in range(length - 1))
    return f"{core}7"


def build_suggestions(
    quantity: int,
    min_length: int,
    max_length: int,
    blocked: set[str],
    seed: int | None,
) -> list[str]:
    rng = random.Random(seed)
    suggestions: set[str] = set()

    attempts = 0
    max_attempts = quantity * 300

    while len(suggestions) < quantity and attempts < max_attempts:
        attempts += 1
        length = rng.randint(min_length, max_length)
        candidate = generate_candidate(length, rng).lower()

        if not is_valid_candidate(candidate):
            continue
        if candidate in blocked:
            continue

        suggestions.add(candidate)

    return sorted(suggestions)


def _request_json(url: str, method: str = "GET", payload: dict | None = None, timeout: int = 15) -> dict | None:
    data = None
    headers = {"Accept": "application/json,text/plain,*/*", "User-Agent": "discord-username-generator/1.0"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url=url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", errors="replace")

    try:
        return json.loads(body)
    except json.JSONDecodeError:
        lowered = body.lower()
        if "available" in lowered:
            return {"available": True, "raw": body}
        if "unavailable" in lowered or "taken" in lowered:
            return {"available": False, "raw": body}
        return None


def parse_availability(response: dict) -> bool | None:
    """Extrai disponibilidade de formatos de resposta comuns."""
    for key in ("available", "isAvailable", "valid", "ok"):
        if key in response and isinstance(response[key], bool):
            return response[key]

    for key in ("taken", "isTaken", "exists"):
        if key in response and isinstance(response[key], bool):
            return not response[key]

    status = response.get("status")
    if isinstance(status, str):
        lowered = status.lower()
        if lowered in {"available", "ok", "free", "valid"}:
            return True
        if lowered in {"unavailable", "taken", "invalid"}:
            return False

    message = str(response.get("message", "")).lower()
    if "available" in message:
        return True
    if "taken" in message or "unavailable" in message:
        return False

    return None


def check_username_remote(username: str, service_url: str, timeout: int = 15) -> tuple[bool | None, str]:
    """Tenta consultar disponibilidade em endpoints comuns do serviço."""
    base = service_url.rstrip("/")
    encoded = urllib.parse.quote(username)

    attempts: list[tuple[str, str, dict | None]] = [
        ("GET", f"{base}/api/check?username={encoded}", None),
        ("POST", f"{base}/api/check", {"username": username}),
        ("GET", f"{base}/check?username={encoded}", None),
        ("POST", f"{base}/check", {"username": username}),
    ]

    errors: list[str] = []
    for method, url, payload in attempts:
        try:
            data = _request_json(url=url, method=method, payload=payload, timeout=timeout)
            if data is None:
                errors.append(f"{method} {url}: resposta sem JSON reconhecível")
                continue

            available = parse_availability(data)
            if available is None:
                errors.append(f"{method} {url}: JSON sem campo de disponibilidade ({data})")
                continue

            return available, f"{method} {url}"
        except urllib.error.HTTPError as err:
            errors.append(f"{method} {url}: HTTP {err.code}")
        except urllib.error.URLError as err:
            errors.append(f"{method} {url}: erro de conexão ({err.reason})")
        except TimeoutError:
            errors.append(f"{method} {url}: timeout")

    return None, " | ".join(errors)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera nomes de usuário para Discord (2-4 chars, terminando em 7)."
    )
    parser.add_argument("-n", "--quantity", type=int, default=30, help="Quantidade de sugestões")
    parser.add_argument("--min-length", type=int, default=2, choices=[2, 3, 4], help="Tamanho mínimo")
    parser.add_argument("--max-length", type=int, default=4, choices=[2, 3, 4], help="Tamanho máximo")
    parser.add_argument(
        "--blocked-file",
        type=str,
        help="Arquivo de nomes já indisponíveis (1 por linha) para filtrar localmente",
    )
    parser.add_argument("--seed", type=int, default=None, help="Seed para resultados reprodutíveis")

    parser.add_argument(
        "--check-online",
        action="store_true",
        help="Consulta disponibilidade no serviço remoto (pomelo.lixqa.cc ou compatível)",
    )
    parser.add_argument(
        "--service-url",
        type=str,
        default="https://pomelo.lixqa.cc",
        help="URL base do serviço de checagem",
    )
    parser.add_argument("--timeout", type=int, default=15, help="Timeout de rede (segundos)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.min_length > args.max_length:
        raise ValueError("--min-length não pode ser maior que --max-length")

    blocked = load_blocked_names(args.blocked_file)
    suggestions = build_suggestions(
        quantity=args.quantity,
        min_length=args.min_length,
        max_length=args.max_length,
        blocked=blocked,
        seed=args.seed,
    )

    if not suggestions:
        print("Não foi possível gerar sugestões com os critérios atuais.")
        return

    if not args.check_online:
        print("Sugestões (teste manualmente no Discord):")
        for item in suggestions:
            print(item)
        return

    print(f"Testando {len(suggestions)} candidatos em {args.service_url}...")
    available: list[str] = []
    unavailable: list[str] = []
    unknown: list[str] = []

    for name in suggestions:
        result, source = check_username_remote(name, args.service_url, timeout=args.timeout)
        if result is True:
            available.append(name)
            print(f"[DISPONÍVEL] {name} ({source})")
        elif result is False:
            unavailable.append(name)
            print(f"[INDISPONÍVEL] {name} ({source})")
        else:
            unknown.append(name)
            print(f"[NÃO FOI POSSÍVEL VALIDAR] {name} ({source})")

    print("\nResumo:")
    print(f"- disponíveis: {len(available)}")
    print(f"- indisponíveis: {len(unavailable)}")
    print(f"- sem resposta conclusiva: {len(unknown)}")


if __name__ == "__main__":
    main()
