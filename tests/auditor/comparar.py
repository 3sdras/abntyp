#!/usr/bin/env python3
"""Compara a saída compilada de duas versões do repositório (efeitos colaterais).

Exporta cada versão para uma pasta no cache (git archive; nada é gravado no
repositório), compila os mesmos arquivos nas duas e compara página a página:
número de páginas e, em cada linha, texto, corpo, x0/x1 (0,01 cm) e fundo (0,1 pt).
Só imprime o que mudou.

Uso:
  python3 tests/auditor/comparar.py --de 5fe281b                 # 5fe281b vs. pasta de trabalho
  python3 tests/auditor/comparar.py --de ecee5b7 --para dc6d640
  python3 tests/auditor/comparar.py --de HEAD~1 examples/tcc-exemplo.typ tests/nbr14724_anverso.typ

Padrão de arquivos: examples/*.typ e tests/*.typ (arquivos que não existem nas
duas versões são listados à parte).
"""
import argparse
import difflib
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pdfplumber

sys.dont_write_bytecode = True  # não criar __pycache__ na pasta do usuário
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import CACHE, REPO, cm, compilar, linhas_pagina, typst_padrao, versao  # noqa: E402

GIT_ENV = dict(os.environ, GIT_OPTIONAL_LOCKS="0")  # não criar index.lock na pasta do usuário


def exportar(ref, destino):
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    if ref == "trabalho":
        subprocess.run(["rsync", "-a", "--exclude", ".git", "--exclude", "*.pdf", f"{REPO}/", f"{destino}/"],
                       check=True)
        return "pasta de trabalho"
    sha = subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", ref], env=GIT_ENV,
                         capture_output=True, text=True, check=True).stdout.strip()
    arq = subprocess.Popen(["git", "-C", str(REPO), "archive", "--format=tar", sha], env=GIT_ENV,
                           stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", str(destino)], stdin=arq.stdout, check=True)
    arq.wait()
    return sha


def assinatura(pdf):
    with pdfplumber.open(pdf) as doc:
        return [[f"{l['texto']} | t={l['tam']} x={cm(l['x0']):.2f}-{cm(l['x1']):.2f} f={l['fundo']:.1f}"
                 for l in linhas_pagina(p)] for p in doc.pages]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--de", required=True, help="commit/ref de referência (antes)")
    ap.add_argument("--para", default="trabalho", help="commit/ref novo, ou 'trabalho' (padrão)")
    ap.add_argument("--typst", default=None, help="caminho do binário (padrão: o do preparar.sh)")
    ap.add_argument("--mostrar", type=int, default=4, help="linhas de diferença por arquivo")
    ap.add_argument("arquivos", nargs="*", help="caminhos relativos ao repositório")
    a = ap.parse_args()

    typst = a.typst or typst_padrao()
    raiz = CACHE / "arvores"
    lados = {}
    for nome, ref in (("antes", a.de), ("depois", a.para)):
        pasta = raiz / nome
        lados[nome] = (pasta, exportar(ref, pasta))
    print(f"antes = {lados['antes'][1]} | depois = {lados['depois'][1]} | typst {versao(typst)}")

    if a.arquivos:
        alvos = a.arquivos
    else:
        alvos = sorted({str(p.relative_to(pasta)) for pasta, _ in lados.values()
                        for pat in ("examples/*.typ", "tests/*.typ") for p in pasta.glob(pat)})
    so_um = [f for f in alvos if not all((p / f).exists() for p, _ in lados.values())]
    comuns = [f for f in alvos if f not in so_um]

    def processar(f):
        res = {}
        for nome, (pasta, _) in lados.items():
            pdf = CACHE / "comparar" / nome / (f.replace("/", "__") + ".pdf")
            r = compilar(pasta / f, pdf, typst=typst, raiz=pasta)
            res[nome] = (r, assinatura(pdf) if r["ok"] else None, pdf)
        return f, res

    iguais, diferentes = [], []
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 2) as ex:
        resultados = list(ex.map(processar, comuns))
    for f, res in resultados:
        (ra, sa, pa), (rd, sd, pd) = res["antes"], res["depois"]
        msgs = []
        if ra["ok"] != rd["ok"]:
            msgs.append(f"compilação: antes {'ok' if ra['ok'] else 'FALHA'}, depois {'ok' if rd['ok'] else 'FALHA'}")
            if rd["erro"]:
                msgs.append("  " + rd["erro"].split("\n")[0])
        if len(ra["avisos"]) != len(rd["avisos"]):
            msgs.append(f"avisos: {len(ra['avisos'])} -> {len(rd['avisos'])}")
            msgs += ["  " + b.split("\n")[0] for b in rd["avisos"][:2]]
        if sa is not None and sd is not None:
            if len(sa) != len(sd):
                msgs.append(f"páginas: {len(sa)} -> {len(sd)}")
            pags = [i + 1 for i in range(min(len(sa), len(sd))) if sa[i] != sd[i]]
            if pags:
                msgs.append(f"páginas com mudança: {pags[:15]}{' ...' if len(pags) > 15 else ''}")
                i = pags[0] - 1
                dif = [d for d in difflib.unified_diff(sa[i], sd[i], lineterm="", n=0)
                       if d[:1] in "+-" and not d.startswith(("+++", "---"))]
                msgs += [f"  p.{i + 1} {d}" for d in dif[: a.mostrar]]
                if len(dif) > a.mostrar:
                    msgs.append(f"  (+{len(dif) - a.mostrar} linhas; medir.py {pd} -p {i + 1})")
        (diferentes if msgs else iguais).append((f, msgs))

    for f, msgs in diferentes:
        print(f"\n## {f}")
        print("\n".join(msgs))
    print(f"\nResumo: {len(iguais)} iguais, {len(diferentes)} com diferenças"
          + (f"; só em uma das versões: {', '.join(so_um)}" if so_um else ""))
    print(f"PDFs em {CACHE / 'comparar'}/{{antes,depois}}/")


if __name__ == "__main__":
    main()
