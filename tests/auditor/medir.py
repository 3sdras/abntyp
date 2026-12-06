#!/usr/bin/env python3
"""Mede um PDF (ou compila um .typ e mede) com saída curta, pensada para auditoria.

Modos:
  linhas     (padrão) página, fundo, Δ, Δ/t, x0/x1 em cm, corpo e texto de cada linha
  cabecalho  palavras na margem superior (< 2,5 cm): número de página, posição
  margens    por página: menor x0, maior x1, primeira e última linha (cm)
  chars      ocorrências de caracteres (padrão: hífen, meia-risca, travessão, menos)
  fontes     combinações fonte/corpo mais usadas por página
  refs       texto de cada linha com estilo: «I:…» itálico, «B:…» negrito; espaços como no PDF

Exemplos:
  python3 tests/auditor/medir.py examples/tcc-exemplo.typ -p 12-13 --grep 'Figura|Fonte'
  python3 tests/auditor/medir.py saida.pdf -m chars --codigos 2013,2014
  python3 tests/auditor/medir.py tests/nbr10520_numerico.typ -m cabecalho --typst 0.13.1
  python3 tests/auditor/medir.py tests/auditor/casos/referencias-6023.typ -m refs --grep 'COSTA|PRADO'

Δ é a diferença de `fundo` para a linha anterior da mesma página. Só compare Δ entre
linhas do mesmo corpo. Referências: Δ/t 1,150 = simples; 1,725 = 1,5; 3,450 = linha
de 1,5 em branco (12 pt: 13,8 / 20,7 / 41,4 pt).
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import pdfplumber

sys.dont_write_bytecode = True  # não criar __pycache__ na pasta do usuário
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import CACHE, cm, faixa_paginas, linhas_chars, linhas_pagina, marcar_estilo, pdf_de  # noqa: E402

TOPO_CM = 2.5  # o número de página fica ~1,8 cm; o 1º título, ~3 cm


def resolver_typst(v):
    if v is None or "/" in v:
        return v
    return str(CACHE / "bin" / f"typst-{v}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo", help=".typ (compila com --root no repositório) ou .pdf")
    ap.add_argument("-m", "--modo", default="linhas",
                    choices=["linhas", "cabecalho", "margens", "chars", "fontes", "refs"])
    ap.add_argument("-p", "--paginas", help="ex.: 1,3-5 (padrão: todas)")
    ap.add_argument("-g", "--grep", help="regex: mostra só as linhas que casam (Δ continua relativo à linha anterior real)")
    ap.add_argument("--codigos", default="2D,2010,2011,2012,2013,2014,2212",
                    help="modo chars: códigos Unicode em hexadecimal")
    ap.add_argument("--max", type=int, default=300, help="máximo de linhas impressas")
    ap.add_argument("--largura", type=int, default=70, help="caracteres de texto por linha")
    ap.add_argument("--typst", help="versão instalada (ex.: 0.13.1) ou caminho do binário")
    ap.add_argument("--input", action="append", default=[], metavar="CHAVE=VALOR",
                    help="repassado como --input ao Typst (sys.inputs)")
    a = ap.parse_args()

    entradas = dict(kv.split("=", 1) for kv in a.input)
    pdf_path = pdf_de(a.arquivo, typst=resolver_typst(a.typst), entradas=entradas)
    rx = re.compile(a.grep) if a.grep else None
    saida = []

    with pdfplumber.open(pdf_path) as pdf:
        pags = faixa_paginas(a.paginas, len(pdf.pages))
        saida.append(f"{len(pdf.pages)} página(s); {pdf.pages[0].width:.1f}×{pdf.pages[0].height:.1f} pt "
                     f"({cm(pdf.pages[0].width):.2f}×{cm(pdf.pages[0].height):.2f} cm)")
        if a.modo == "linhas":
            saida.append(f"{'pg':>3} {'fundo':>7} {'Δ':>6} {'Δ/t':>6} {'x0cm':>6} {'x1cm':>6} {'t':>5}  texto")
        elif a.modo == "cabecalho":
            saida.append(f"{'pg':>3} {'x0cm':>6} {'x1cm':>6} {'topo_cm':>7} {'t':>5}  texto")
        elif a.modo == "margens":
            saida.append(f"{'pg':>3} {'x0min':>6} {'x1max':>6} {'1ª_top':>7} {'últ_fundo':>9}  (cm; ignora < {TOPO_CM} cm do topo)")

        for n in sorted(pags):
            pg = pdf.pages[n - 1]
            if a.modo == "linhas":
                for ln in linhas_pagina(pg):
                    if rx and not rx.search(ln["texto"]):
                        continue
                    d = ln["delta"]
                    ds = f"{d:6.2f}" if d is not None else "     -"
                    rs = f"{d / ln['tam']:6.3f}" if d is not None else "     -"
                    saida.append(f"{n:3d} {ln['fundo']:7.2f} {ds} {rs} {cm(ln['x0']):6.2f} {cm(ln['x1']):6.2f} "
                                 f"{ln['tam']:5.1f}  {ln['texto'][:a.largura]}")
            elif a.modo == "cabecalho":
                for w in pg.extract_words(extra_attrs=["size"]):
                    if cm(w["top"]) < TOPO_CM and (not rx or rx.search(w["text"])):
                        saida.append(f"{n:3d} {cm(w['x0']):6.2f} {cm(w['x1']):6.2f} {cm(w['top']):7.2f} "
                                     f"{w['size']:5.1f}  {w['text']}")
            elif a.modo == "margens":
                ls = [ln for ln in linhas_pagina(pg) if cm(ln["top"]) >= TOPO_CM]
                if ls:
                    saida.append(f"{n:3d} {cm(min(l['x0'] for l in ls)):6.2f} {cm(max(l['x1'] for l in ls)):6.2f} "
                                 f"{cm(ls[0]['top']):7.2f} {cm(ls[-1]['fundo']):9.2f}")
            elif a.modo == "chars":
                alvo = {chr(int(c, 16)) for c in a.codigos.split(",")}
                linhas = linhas_pagina(pg)
                for ch in pg.chars:
                    if ch["text"] in alvo:
                        ln = min(linhas, key=lambda l: abs(l["fundo"] - ch["bottom"]))
                        if rx and not rx.search(ln["texto"]):
                            continue
                        saida.append(f"{n:3d} U+{ord(ch['text']):04X} x={cm(ch['x0']):5.2f}cm  {ln['texto'][:a.largura]}")
            elif a.modo == "refs":
                for texto, cs, _ in linhas_chars(pg):
                    if rx and not rx.search(texto):
                        continue
                    saida.append(f"{n:3d} {marcar_estilo(cs)}")
            elif a.modo == "fontes":
                c = Counter((ch["fontname"].split("+")[-1], round(ch["size"], 1)) for ch in pg.chars)
                saida.append(f"{n:3d} " + "; ".join(f"{f} {s}pt ×{k}" for (f, s), k in c.most_common(5)))

    corte = saida[: a.max + 2]
    print("\n".join(corte))
    if len(saida) > len(corte):
        print(f"... (+{len(saida) - len(corte)} linhas omitidas; use -p, --grep ou --max)")


if __name__ == "__main__":
    main()
