#!/usr/bin/env python3
"""Mostra qual definição cada nome exportado por lib.typ realmente entrega ao usuário.

No Typst, `#import "m.typ": *` traz todos os nomes do escopo de m (inclusive os que
m importou), e um import posterior sombreia o anterior. Este script refaz essa
resolução estaticamente, na ordem das linhas, a partir de lib.typ.

Uso:
  python3 tests/auditor/sombreamento.py            # nomes com definições concorrentes
  python3 tests/auditor/sombreamento.py citar-anos # de onde vem um nome (e quem perde)
  python3 tests/auditor/sombreamento.py --todos    # tabela completa nome -> arquivo:linha

Limites: considera só `#let` na coluna 0 e imports de arquivos do repositório
(pacotes @preview são ignorados); não avalia código condicional.
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # não criar __pycache__ na pasta do usuário
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import REPO  # noqa: E402

RX_LET = re.compile(r"^#let\s+([A-Za-z_][\w-]*)")
RX_IMPORT = re.compile(r'^\s*#import\s+"([^"]+)"\s*(?::\s*(.*))?$')


def tirar_comentario(linha):
    return re.sub(r"\s//.*$", "", linha.rstrip())


def resolver(caminho, base):
    if caminho.startswith("@"):
        return None
    p = (REPO / caminho.lstrip("/")) if caminho.startswith("/") else (base.parent / caminho)
    return p.resolve()


def declaracoes(arq):
    """[(nº linha, 'let', nome) | (nº linha, 'import', Path, itens|None)] na ordem do arquivo."""
    linhas = arq.read_text(encoding="utf-8").splitlines()
    out, i = [], 0
    while i < len(linhas):
        ln = tirar_comentario(linhas[i])
        m = RX_LET.match(ln)
        if m:
            out.append((i + 1, "let", m.group(1)))
        m = RX_IMPORT.match(ln)
        if m:
            itens = (m.group(2) or "").strip()
            inicio = i
            if itens.startswith("(") and ")" not in itens:
                while ")" not in itens and i + 1 < len(linhas):
                    i += 1
                    itens += " " + tirar_comentario(linhas[i]).strip()
            alvo = resolver(m.group(1), arq)
            if alvo:
                if itens.strip() == "*":
                    out.append((inicio + 1, "import", alvo, None))
                elif itens:
                    nomes = {}
                    for parte in itens.strip("()").split(","):
                        parte = parte.strip()
                        if not parte:
                            continue
                        orig, _, novo = parte.partition(" as ")
                        nomes[orig.strip()] = (novo or orig).strip()
                    out.append((inicio + 1, "import", alvo, nomes))
        i += 1
    return out


_cache = {}


def escopo(arq, pilha=()):
    """nome -> (arquivo de origem, linha) visível no fim de `arq`."""
    if arq in _cache:
        return _cache[arq]
    if arq in pilha or not arq.exists():
        return {}
    esc = {}
    for d in declaracoes(arq):
        if d[1] == "let":
            esc[d[2]] = (arq, d[0])
        else:
            sub = escopo(d[2], pilha + (arq,))
            if d[3] is None:
                esc.update(sub)
            else:
                for orig, novo in d[3].items():
                    if orig in sub:
                        esc[novo] = sub[orig]
    _cache[arq] = esc
    return esc


def rel(p):
    return str(p.relative_to(REPO))


def main():
    lib = REPO / "lib.typ"
    # Histórico por nome: quem forneceu, na ordem dos imports de lib.typ
    historico = {}
    for d in declaracoes(lib):
        if d[1] == "let":
            historico.setdefault(d[2], []).append((d[0], lib, (lib, d[0])))
            continue
        sub = escopo(d[2])
        nomes = sub.items() if d[3] is None else ((n2, sub[o]) for o, n2 in d[3].items() if o in sub)
        for nome, origem in nomes:
            historico.setdefault(nome, []).append((d[0], d[2], origem))

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--todos" in sys.argv:
        for nome in sorted(historico):
            o = historico[nome][-1][2]
            print(f"{nome:40s} {rel(o[0])}:{o[1]}")
        return
    if args:
        for nome in args:
            h = historico.get(nome)
            if not h:
                print(f"{nome}: não exportado por lib.typ")
                continue
            print(f"{nome}:")
            for i, (linha_lib, via, (arq, ln)) in enumerate(h):
                marca = "VENCE" if i == len(h) - 1 else "perde"
                print(f"  [{marca}] lib.typ:{linha_lib} via {rel(via)} -> definido em {rel(arq)}:{ln}")
        return

    conflitos = {n: h for n, h in historico.items() if len({o for _, _, o in h}) > 1}
    print(f"lib.typ exporta {len(historico)} nomes; {len(conflitos)} com definições concorrentes"
          f" (a última importada vence):")
    for nome in sorted(conflitos):
        h = conflitos[nome]
        venc = h[-1][2]
        perd = sorted({o for _, _, o in h if o != venc})
        print(f"  {nome}: vence {rel(venc[0])}:{venc[1]}; perde "
              + ", ".join(f"{rel(a)}:{l}" for a, l in perd))


if __name__ == "__main__":
    main()
