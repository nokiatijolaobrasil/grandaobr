# Gerador de username para Discord

Este repositório inclui um script para gerar sugestões de username com estas regras:
- até 4 caracteres;
- último caractere igual a `7`.

> Importante: o script **não** consulta disponibilidade em tempo real no Discord.
> Ele apenas gera candidatos para você testar manualmente na interface oficial.

## Uso

```bash
python3 discord_username_generator.py -n 20
```

### Opções úteis

- `--min-length 2 --max-length 4`: define o tamanho dos nomes.
- `--blocked-file nomes_indisponiveis.txt`: remove localmente nomes que você já testou.
- `--seed 42`: reproduz os mesmos resultados.

Exemplo:

```bash
python3 discord_username_generator.py -n 50 --blocked-file usados.txt --seed 42
```
