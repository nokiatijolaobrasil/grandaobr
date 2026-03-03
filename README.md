# Gerador de username para Discord

Script para gerar usernames com estas regras:
- 2 a 4 caracteres;
- último caractere igual a `7`.

Agora ele também pode tentar validar disponibilidade via serviço web compatível (por padrão `https://pomelo.lixqa.cc`).

## Uso básico (somente gerar)

```bash
python3 discord_username_generator.py -n 20
```

## Testar automaticamente no serviço

```bash
python3 discord_username_generator.py -n 30 --check-online
```

### Opções úteis

- `--min-length 2 --max-length 4`: define o tamanho dos nomes.
- `--blocked-file nomes_indisponiveis.txt`: remove localmente nomes que você já testou.
- `--seed 42`: reproduz os mesmos resultados.
- `--service-url https://pomelo.lixqa.cc`: troca URL base do serviço.
- `--timeout 20`: timeout de rede em segundos.

## Observação importante

O script tenta endpoints comuns (`/api/check` e `/check`, via GET/POST). Se o serviço mudar o formato da API, você pode ver status “NÃO FOI POSSÍVEL VALIDAR”.

Exemplo completo:

```bash
python3 discord_username_generator.py -n 50 --blocked-file usados.txt --seed 42 --check-online
```
