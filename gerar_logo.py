"""Gera logo.svg: letras largas e geométricas (P e R cortados), prisma de vidro no A e TRAINERS embaixo."""
import re
from pathlib import Path

PASTA = Path(__file__).resolve().parent
# cada letra numa grade de 40 de altura, traço de 9 (linha central de 4.5 a 35.5); valor = (largura, desenho)
GLIFOS = {
    "P": (48, "M0 4.5H40Q47.5 4.5 47.5 12V16Q47.5 23.5 40 23.5H4.5V40"),  # corte na lateral: a haste só começa na barra do meio
    "R": (50, "M0 4.5H40Q47.5 4.5 47.5 12V16Q47.5 23.5 40 23.5H4.5V40M33 23.5L49 40"),
    "I": (9, "M4.5 0V40"),
    "S": (49, "M49 4.5H12Q4.5 4.5 4.5 12V12.5Q4.5 20 12 20H37Q44.5 20 44.5 27.5V28Q44.5 35.5 37 35.5H0"),
    "M": (58, "M4.5 40V4.5L29 29L53.5 4.5V40"),
    "T": (48, "M0 4.5H48M24 4.5V40"),
    "A": (52, "M2 40L26 3L50 40"),  # Λ: sem a barra do meio
    "N": (48, "M4.5 40V4.5L43.5 35.5V0"),
    "E": (46, "M46 4.5H4.5V35.5H46M17 20H42"),  # o E também corta: o braço do meio não encosta
}


def palavra(texto, espaco):
    x, partes = 0.0, []
    for i, c in enumerate(texto):
        w, d = GLIFOS[c]
        partes.append(f'<path transform="translate({x:.1f} 0)" d="{d}"/>')
        x += w + espaco
    return "".join(partes), x - espaco


def gerar():
    antigo = (PASTA / "logo.svg").read_text("utf-8")
    prisma = re.search(r'href="(data:image/png;base64,[^"]+)"', antigo).group(1)
    letras, larg = palavra("PRISM", 14)
    s = 40 / 498  # escala do recorte do prisma (triângulo de 498 px de altura vira 40)
    ax = larg + 10  # onde começa o A
    total = ax + 54
    sub, lsub = palavra("TRAINERS", 34)
    esc = total * 0.5 / lsub  # TRAINERS ocupa metade da largura de PRISMA
    sx, sy = (total - lsub * esc) / 2, 40 + 11
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -5 {total + 8:.0f} {sy + 40 * esc + 9:.1f}" width="{total + 8:.0f}" height="{sy + 40 * esc + 9:.1f}">
  <defs>
    <linearGradient id="ouro" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="40">
      <stop offset="0" stop-color="#ffe59b"/><stop offset=".45" stop-color="#f3c479"/><stop offset=".75" stop-color="#d59a55"/><stop offset="1" stop-color="#b47736"/>
    </linearGradient>
    <filter id="brilho" x="-10%" y="-30%" width="120%" height="160%">
      <feGaussianBlur stdDeviation="1.6" result="b"/>
      <feColorMatrix in="b" values="1 0 0 0 0  0 .75 0 0 0  0 0 .35 0 0  0 0 0 .55 0"/>
      <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <g fill="none" stroke="url(#ouro)" stroke-width="9" stroke-linejoin="round" filter="url(#brilho)">
    {letras}
    <g transform="translate({sx:.1f} {sy}) scale({esc:.4f})">{sub}</g>
  </g>
  <image x="{ax - 23 * s:.2f}" y="{-17 * s:.2f}" width="{630 * s:.2f}" height="{530 * s:.2f}" href="{prisma}"/>
</svg>
'''
    (PASTA / "logo.svg").write_text(svg, "utf-8")


if __name__ == "__main__":
    gerar()
    print("ok")
