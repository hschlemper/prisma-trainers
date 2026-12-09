<p align="center"><img src="logo.svg" alt="Prisma Trainers" width="420"></p>

<p align="center">Um launcher leve para os trainers do FLiNG, com visual liquid glass.</p>

## O que faz

- Organiza os seus trainers do FLiNG por jogo, com capa, fundo e ícone.
- Lê a lista de cheats direto do trainer e mostra um botão para cada um.
- Abre o trainer escondido: você controla tudo pelo Prisma Trainers.
- Busca capas na Steam e no SteamGridDB, e acha o jogo pelos atalhos da área de trabalho.
- Funciona offline. Sem conta, sem login.

## Como usar

Precisa de Windows 10 ou 11 e Python 3.12 ou mais novo.

```
pip install --target libs -r requirements.txt
pythonw prisma.py
```

Depois é só clicar em **Importar pasta de trainers** ou **Adicionar jogo**.

## Avisos

- A logo é gerada por `gerar_logo.py`.
- Os trainers não vêm junto. Baixe no site oficial do FLiNG.
- Use só no modo de um jogador. Cheat em modo online pode dar ban.
- O Prisma Trainers não tem ligação com o FLiNG nem com o Wand.
