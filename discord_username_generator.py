#!/usr/bin/env python3
"""Gera sugestões de usernames para Discord com até 4 caracteres e final 7.

Observação: este script NÃO consulta a disponibilidade em tempo real no Discord.
Ele gera candidatos válidos para você testar manualmente no app/site oficial.
"""

from __future__ import annotations

import argparse
import random
import string
from pathlib import Path

ALLOWED_CHARS = string.ascii_lowercase + string.digits + "_."


def load_blocked_names(path: str | None) -> set[str]:
    """Carrega nomes já usados (um por linha), em minúsculo."""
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
    core_length = length - 1
    core = "".join(rng.choice(ALLOWED_CHARS) for _ in range(core_length))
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
    max_attempts = quantity * 200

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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Gera nomes de usuário para Discord com até 4 caracteres e terminando em 7."
        )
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

    print("Sugestões (teste manualmente no Discord):")
    for item in suggestions:
        print(item)


if __name__ == "__main__":
    main()
