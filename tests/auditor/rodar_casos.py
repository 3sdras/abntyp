#!/usr/bin/env python3
"""Compila casos/casos-limite.typ numa matriz de versões do Typst e configurações e
confere invariantes geométricos; compila casos/referencias-6023.typ em cada versão e
confere referências (NBR 6023) e chamadas autor-data (NBR 10520). Imprime só falhas e
pontos de atenção, agrupados.

Uso:
  python3 tests/auditor/rodar_casos.py            # todas as versões instaladas
  python3 tests/auditor/rodar_casos.py --typst 0.14.2 --suite
  python3 tests/auditor/rodar_casos.py --manter   # imprime onde ficaram os PDFs
  python3 tests/auditor/rodar_casos.py --raiz ~/copia   # audita uma cópia (proposta)

--suite também roda tests/run_tests.py em cada versão (com as fontes substitutas).

Níveis: FALHA = viola uma medida calibrada, a regra de paginação da NBR 14724 ou
uma regra de referência/chamada que a norma decide sozinha;
ATENÇÃO = algo que pede julgamento do auditor (não é, por si, não conformidade).
Ver README.md para a origem de cada verificação.
"""
import argparse
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import pdfplumber

sys.dont_write_bytecode = True  # não criar __pycache__ na pasta do usuário
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comum import (AQUI, CACHE, REPO, SAIDA, SIMPLES, UM_E_MEIO, cm, compilar,  # noqa: E402
                   estilo, linhas_chars, linhas_pagina, typst_instalados, versao)

CASO_REL = Path("tests/auditor/casos/casos-limite.typ")
REFS_REL = Path("tests/auditor/casos/referencias-6023.typ")
CONFIGS = [
    {"frente-verso": "false", "paginacao": "auto", "pagina-inicial": "1"},
    {"frente-verso": "false", "paginacao": "todas", "pagina-inicial": "1"},
    {"frente-verso": "true", "paginacao": "auto", "pagina-inicial": "1"},
    {"frente-verso": "true", "paginacao": "todas", "pagina-inicial": "3"},
]
TOPO = 2.5  # cm: acima disso é cabeçalho (número de página)
TOL_CM, TOL_PT = 0.06, 0.12
TOL_MARGEM = 0.15  # cm: o Typst deixa hífen e pontuação "pendurados" na margem (text.overhang)


def proximo(a, b, tol):
    return abs(a - b) <= tol


def verificar(pdf_path, cfg):
    """Lista de (nível, id, mensagem)."""
    out = []
    fv = cfg["frente-verso"] == "true"
    ini = int(cfg["pagina-inicial"])
    with pdfplumber.open(pdf_path) as pdf:
        pags = pdf.pages
        p0 = pags[0]
        if not (proximo(cm(p0.width), 21.0, 0.02) and proximo(cm(p0.height), 29.7, 0.02)):
            out.append(("FALHA", "papel", f"papel {cm(p0.width):.2f}×{cm(p0.height):.2f} cm, não A4"))
        linhas = [linhas_pagina(p) for p in pags]
        corpo = [[l for l in ls if cm(l["top"]) >= TOPO] for ls in linhas]

        def achar(rx):
            for i, ls in enumerate(linhas):
                for j, l in enumerate(ls):
                    if re.search(rx, l["texto"]):
                        return i, j
            return None

        # --- Paginação (NBR 14724 5.3: conta a partir da folha de rosto) ---
        rosto = achar(r"MARCA-ROSTO")[0]
        intro = achar(r"^1 INTRODUÇÃO$")
        intro = intro[0] if intro else None
        primeira_visivel = rosto if cfg["paginacao"] == "todas" else intro
        for i, p in enumerate(pags):
            nums = [w for w in p.extract_words() if cm(w["top"]) < TOPO and w["text"].isdigit()]
            esperado = ini + (i - rosto)
            com_texto = bool(corpo[i])
            if i < primeira_visivel:
                if nums:
                    out.append(("FALHA", "pag-oculta",
                                f"p.{i + 1}: número {nums[0]['text']} antes da 1ª página numerada "
                                f"(paginacao={cfg['paginacao']})"))
                continue
            if not nums:
                if com_texto:
                    out.append(("FALHA", "pag-ausente", f"p.{i + 1}: sem número (esperado {esperado})"))
                continue
            w = nums[0]
            n = int(w["text"])
            if n != esperado:
                out.append(("FALHA", "pag-valor",
                            f"p.{i + 1}: número {n}, esperado {esperado} (pagina-inicial={ini}, rosto na p.{rosto + 1})"))
            esquerda = fv and n % 2 == 0
            if esquerda and not proximo(cm(w["x0"]), 2.0, TOL_CM):
                out.append(("FALHA", "pag-posicao", f"p.{i + 1}: nº par em frente-verso com x0={cm(w['x0']):.2f} cm (esperado 2,00)"))
            if not esquerda and not proximo(cm(w["x1"]), 19.0, TOL_CM):
                out.append(("FALHA", "pag-posicao", f"p.{i + 1}: nº com x1={cm(w['x1']):.2f} cm (esperado 19,00)"))
            # Margens coerentes com o lado do número (anverso: esq. 3, dir. 2; verso: esq. 2, dir. 3)
            if com_texto:
                esq, dir_ = (2.0, 18.0) if esquerda else (3.0, 19.0)
                x0 = min(l["x0"] for l in corpo[i])
                x1 = max(l["x1"] for l in corpo[i])
                if cm(x0) < esq - TOL_MARGEM or cm(x1) > dir_ + TOL_MARGEM:
                    out.append(("FALHA", "margem",
                                f"p.{i + 1} (nº {n}): texto em {cm(x0):.2f}–{cm(x1):.2f} cm; margens pedem {esq:.0f}–{dir_:.0f} cm"))

        # --- Parágrafo em 1,5 e nota de rodapé em simples (calibração) ---
        for marca, fator, rot in (("MARCA-PAR", UM_E_MEIO, "1,5"), ("MARCA-NOTA", SIMPLES, "simples")):
            i, j = achar(marca)
            ls = linhas[i]
            t = ls[j]["tam"]
            for l in ls[j + 1:]:
                if l["tam"] != t or not (0.9 * fator * t < l["delta"] < 1.15 * fator * t):
                    break
                if not proximo(l["delta"], fator * t, TOL_PT):
                    out.append(("FALHA", f"entrelinha-{marca}",
                                f"p.{i + 1}: Δ={l['delta']:.2f} pt em {t} pt; esperado {fator * t:.2f} ({rot})"))
                    break

        # --- Ilustrações: título, ilustração, Fonte e Nota ---
        ordem = []
        for i, ls in enumerate(linhas):
            for j, l in enumerate(ls):
                m = re.match(r"(Figura|Tabela|Quadro) (\d+) — (MARCA-[A-Z0-9-]+)", l["texto"])
                if m:
                    ordem.append((m.group(1), int(m.group(2)), i, l["fundo"], m.group(3)))
                if not (m and m.group(1) == "Figura"):
                    continue
                rects = [r for r in pags[i].rects if r["top"] > l["fundo"] and r["height"] > 30]
                if not rects:
                    out.append(("FALHA", "fig-quebra", f"{m.group(3)}: título na p.{i + 1}, ilustração em outra página"))
                    continue
                r = min(rects, key=lambda r: r["top"])
                titulo = [l]
                for k in ls[j + 1:]:
                    if k["fundo"] >= r["top"]:
                        break
                    titulo.append(k)
                if not proximo(cm(l["x0"]), cm(r["x0"]), TOL_CM):
                    out.append(("FALHA", "fig-titulo-x0",
                                f"{m.group(3)}: título em x0={cm(l['x0']):.2f}, ilustração em {cm(r['x0']):.2f} cm"))
                if any(cm(k["x1"]) > cm(r["x1"]) + TOL_CM for k in titulo):
                    out.append(("FALHA", "fig-titulo-x1",
                                f"{m.group(3)}: título passa da largura da ilustração ({cm(r['x1']):.2f} cm)"))
                for a, b in zip(titulo, titulo[1:]):
                    if not proximo(b["delta"], SIMPLES * b["tam"], TOL_PT):
                        out.append(("FALHA", "fig-titulo-entrelinha",
                                    f"{m.group(3)}: Δ={b['delta']:.2f} pt entre linhas do título (esperado {SIMPLES * b['tam']:.2f})"))
                        break
                abaixo = [k for k in ls if k["top"] > r["bottom"]]
                fonte = next((k for k in abaixo if k["texto"].startswith("Fonte:")), None)
                if not fonte:
                    out.append(("FALHA", "fig-fonte", f"{m.group(3)}: 'Fonte:' não está na mesma página da ilustração"))
                    continue
                if not proximo(cm(fonte["x0"]), cm(r["x0"]), TOL_CM):
                    out.append(("FALHA", "fig-fonte-x0",
                                f"{m.group(3)}: Fonte em x0={cm(fonte['x0']):.2f}, ilustração em {cm(r['x0']):.2f} cm"))
                idx = ls.index(fonte)
                nota = ls[idx + 1] if idx + 1 < len(ls) and ls[idx + 1]["texto"].startswith("Nota:") else None
                if nota and not proximo(nota["delta"], SIMPLES * nota["tam"], TOL_PT):
                    out.append(("ATENÇÃO", "fig-fonte-nota",
                                f"Fonte→Nota: Δ={nota['delta']:.2f} pt em {nota['tam']} pt "
                                f"(espaço simples = {SIMPLES * nota['tam']:.2f}); decidir se é desvio"))

        # Ordem de leitura x numeração (flutuantes podem inverter)
        por_tipo = defaultdict(list)
        for tipo, num, i, fundo, marca in sorted(ordem, key=lambda o: (o[2], o[3])):
            por_tipo[tipo].append((num, marca, i + 1))
        for tipo, seq in por_tipo.items():
            nums = [s[0] for s in seq]
            if nums != sorted(nums):
                out.append(("ATENÇÃO", "ordem-numeracao",
                            f"{tipo}s na ordem de leitura: " + ", ".join(f"{n} (p.{p})" for n, _, p in seq)
                            + " — flutuante fora de sequência"))

        # --- Tabela de várias páginas (NBR 14724 5.9 → normas tabulares do IBGE) ---
        tab = achar(r"MARCA-TAB")
        if tab:
            i0 = tab[0]
            fim = next((i for i in range(i0, len(pags)) if any("(conclusão)" in l["texto"] for l in linhas[i])), None)
            if fim is None or fim == i0:
                out.append(("FALHA", "tab-varias-paginas", "tabela longa não marcou '(conclusão)' em página posterior"))
            else:
                for i in range(i0, fim + 1):
                    txt = [l["texto"] for l in linhas[i]]
                    esperado = "(continua)" if i == i0 else "(conclusão)" if i == fim else "(continuação)"
                    if esperado not in txt:
                        out.append(("FALHA", "tab-marcador", f"p.{i + 1}: falta '{esperado}'"))
                    if not any(t.startswith("N Quadrado") for t in txt):
                        out.append(("FALHA", "tab-cabecalho", f"p.{i + 1}: cabeçalho da tabela não repetido"))
                if not any(l["texto"].startswith("Fonte:") for l in linhas[fim]):
                    out.append(("FALHA", "tab-fonte", "Fonte da tabela não está na página da conclusão"))
    return out


# --- Referências (NBR 6023:2020) e chamadas autor-data (NBR 10520:2023) -----------

LATIM = [(re.compile(r"et al"), "et al."), (re.compile(r"[Ss]\. l\."), "S. l."),
         (re.compile(r"s\. n\."), "s. n."), (re.compile(r"s\. d\."), "s. d.")]


def verificar_refs(pdf_path):
    """Lista de (nível, id, mensagem) para casos/referencias-6023.typ."""
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        linhas = [ln for p in pdf.pages for ln in linhas_chars(p)]
    textos = [t for t, _, _ in linhas]
    try:
        i_ref = next(i for i, t in enumerate(textos) if t.strip() == "REFERÊNCIAS")
        i_man = next(i for i, t in enumerate(textos) if "MARCA-MANUAL" in t)
    except StopIteration:
        return [("FALHA", "refs-estrutura", "não achei REFERÊNCIAS ou MARCA-MANUAL no PDF")]
    cit = " ".join(textos[:i_ref])
    refs = " ".join(textos[i_ref + 1:i_man])

    def chamada(marca):
        m = re.search(marca + r"\s+(.*?)(?=\s+MARCA-|$)", cit)
        return m.group(1).strip() if m else ""

    # Uma referência por item: linha que começa com SOBRENOME, ou com título (obra sem
    # autor) seguido de ponto, abre item novo; as demais continuam o item anterior.
    itens = []
    for t in textos[i_ref + 1:i_man]:
        t = t.strip()
        if not t:
            continue
        sobrenome = re.match(r"[A-ZÀ-Ú]{2,}[A-ZÀ-Ú .'-]*,", t)
        titulo = (re.match(r"[A-ZÀ-Ú][^.]*\. ", t) and itens and itens[-1].endswith(".")
                  and not re.match(r"(DOI|ISSN|ISBN|Disponível|Acesso)\b", t))
        if itens and not (sobrenome or titulo):
            itens[-1] += " " + t
        else:
            itens.append(t)

    def entrada(titulo):
        return next((e for e in itens if titulo + "." in e), "")

    # Itálico das expressões latinas (8.4.4, 8.5.5, 8.5.6, 8.1.1.2; exemplos da norma)
    ruins = []
    for t, cs, mapa in linhas[:len(linhas)]:
        if t.strip() == "REFERÊNCIAS":
            continue
        for rx, nome in LATIM:
            for m in rx.finditer(t):
                letras = [cs[mapa[k]] for k in range(m.start(), m.end()) if t[k].isalpha()]
                if any("I" not in estilo(c) for c in letras):
                    ruins.append(f"{nome} em «{t[max(0, m.start() - 20):m.end() + 5].strip()}»")
    if ruins:
        out.append(("FALHA", "latim-italico", f"{len(ruins)} ocorrência(s) sem itálico; 1ª: {ruins[0]}"))

    # Pontuação e espaços (6023 6.7: padronização; A1/A6 da auditoria)
    for i in range(i_ref + 1, len(linhas)):
        if "  " in textos[i].strip():
            out.append(("FALHA", "espaco-duplo", f"«{textos[i].strip()[:70]}»"))
            break
    if refs.count("[") != refs.count("]"):
        out.append(("FALHA", "colchetes", f"{refs.count('[')} '[' × {refs.count(']')} ']' na lista"))
    m = re.search(r"\[S\. l[^.]", refs)
    if m:
        out.append(("FALHA", "s-l-ponto", f"'S. l' sem ponto: «{refs[m.start():m.end() + 15]}»"))
    m = re.search(r"\(\s*;|;\s*;|[,;]\s*\)|\(\s*\)", cit)
    if m:
        out.append(("FALHA", "chamada-vazia", f"«{cit[max(0, m.start() - 25):m.end() + 5]}»"))
    if re.search(r"In: \d{4}", refs):
        out.append(("FALHA", "evento-sem-nome", "@inproceedings sem evento gera 'In: <ano>'"))
    if "RAMOS, Ivo. UFJ." in refs:
        out.append(("FALHA", "relatorio-instituicao", "instituição antes do título em @report"))

    # 10520 6.1.7: mesmo autor, anos diferentes, chamada simultânea -> #citar-anos()
    c = chamada("MARCA-CIT-CITARANOS")
    if c != "(Souza, 2001, 2002)":
        out.append(("FALHA", "10520-6.1.7", f"#citar-anos: esperado (Souza, 2001, 2002); saiu {c}"))
    c = chamada("MARCA-CIT-ANOS")
    if c != "(Souza, 2001, 2002)":
        out.append(("ATENÇÃO", "10520-6.1.7-csl", f"@a @b do mesmo autor saiu {c}: limitação aceita "
                    "(collapse removido por causa da 6.1.8); o usuário deve usar #citar-anos()"))

    # 10520 6.1.8: autores diferentes separados por ponto e vírgula
    c = chamada("MARCA-CIT-AUTORES")
    partes = c.strip("()").split("; ")
    if len(partes) != 4 or not all(re.search(r"\d{4}", x) for x in partes):
        out.append(("FALHA", "10520-6.1.8", f"esperado 4 autores separados por '; '; saiu {c}"))

    # 10520 6.1.6: letras "conforme a lista de referências"
    letras_lista = re.findall(r"COSTA, Davi\. \w+\. .*?2010([a-z]?)\.", refs)
    if letras_lista != sorted(letras_lista) or "" in letras_lista:
        out.append(("FALHA", "10520-6.1.6", f"letras na ordem da lista: {letras_lista} "
                    "(Zebra citada antes de Abelha)"))
    junt = re.findall(r"2010([a-z])", chamada("MARCA-CIT-JUNTOS"))
    if junt != sorted(junt):
        out.append(("FALHA", "10520-6.1.6-grupo", f"letras dentro da chamada: {chamada('MARCA-CIT-JUNTOS')}"))

    # 6023 8.6.1.3: ano provável com date = {2020?}
    if "[2020?]" not in entrada("Ano provável"):
        out.append(("FALHA", "data-provavel-lista", f"«{entrada('Ano provável')}» sem [2020?]"))
    if "[2020?]" not in chamada("MARCA-CIT-INCERTA"):
        out.append(("FALHA", "data-provavel-chamada", f"saiu {chamada('MARCA-CIT-INCERTA')}"))

    # NBR 6023:2025 (typst >= 0.14): DOI:, e-localização, type de artigo, suplemento, tese
    if "DOI: 10.1590/S1980-220X2017020403304" not in entrada("Fatores associados"):
        out.append(("FALHA", "2025-doi", f"esperado 'DOI: 10.1590/…' (7.2.2, 7.7.6): «{entrada('Fatores associados')}»"))
    if "v. 52, e03304, 2018." not in entrada("Fatores associados"):
        out.append(("FALHA", "2025-e-localizacao", f"esperado 'v. 52, e03304, 2018.' (7.7.6 ex. 8): "
                    f"«{entrada('Fatores associados')}»"))
    if "Resenha" in entrada("Resenha sem página").split("Revista Y")[-1]:
        out.append(("FALHA", "artigo-type", f"type de @article impresso no lugar da página: "
                    f"«{entrada('Resenha sem página')}»"))
    if not entrada("Reticuloperitonite traumática").endswith("2011. Suplemento 3."):
        out.append(("FALHA", "2025-suplemento", f"suplemento deve vir após a data (7.7.4): "
                    f"«{entrada('Reticuloperitonite traumática')}»"))
    if "Tese (Doutorado em Física) – Universidade Federal de Jataí" not in entrada("Tese de teste"):
        out.append(("FALHA", "tese-tipo", f"tipo do trabalho acadêmico ausente (7.1.2): «{entrada('Tese de teste')}»"))

    # --- ATENÇÃO: dependem de decisão do usuário ---
    # Data ausente: decisão do usuário (2026-12-06) = marcador [s. d.], itálico, com espaço
    m = re.search(r"\[s\.d\.\]|\[S\. ?d\.\]|s\. d\.(?!\])", cit + " " + refs)
    if m:
        out.append(("FALHA", "s-d-forma", f"marcador de data ausente fora do padrão [s. d.]: "
                    f"«{(cit + ' ' + refs)[max(0, m.start() - 15):m.end() + 5]}»"))
    if "[s. d.]" not in entrada("Livro sem data"):
        out.append(("FALHA", "s-d-ausente", f"obra sem data sem marcador: «{entrada('Livro sem data')}»"))
    if refs.find("COSTA, Davi. Abelha") > refs.find("COSTA, Davi. Zebra"):
        out.append(("ATENÇÃO", "6023-9.1-titulo", "Zebra antes de Abelha (mesmo autor e ano): "
                    "ordem alfabética por título não aplicada"))
    if "[ca. 2019]" not in entrada("Ano aproximado"):
        out.append(("ATENÇÃO", "data-aproximada", f"date = {{2019~}} saiu «{entrada('Ano aproximado')}»; "
                    "a norma usa [ca. 2019]"))
    if "[2020?]" not in entrada("Outro provável"):
        out.append(("ATENÇÃO", "year-incerto", "year = {2020?} perde o '?': só date = funciona (documentar)"))
    if "MORFOLOGIA dos artrópodes" not in refs:
        out.append(("ATENÇÃO", "6023-8.1.4-sem-autor", "obra sem autor: 1ª palavra do título não está "
                    "em maiúsculas (6.7 e 8.1.4: 'deve'). Contorno documentado em bibliography.typ: o "
                    "usuário escreve a 1ª palavra em MAIÚSCULAS no .bib (o CSL não consegue)"))
    return out


def rodar_suite(binario):
    env = dict(os.environ, PATH=f"{Path(binario).parent}:{os.environ['PATH']}",
               TYPST_FONT_PATHS=str(CACHE / "fontes"))
    tmp = CACHE / "suite-bin"
    tmp.mkdir(parents=True, exist_ok=True)
    link = tmp / "typst"
    if link.exists() or link.is_symlink():
        link.unlink()
    link.symlink_to(binario)
    env["PATH"] = f"{tmp}:{os.environ['PATH']}"
    r = subprocess.run([sys.executable, str(REPO / "tests" / "run_tests.py")], cwd=REPO, env=env,
                       capture_output=True, text=True)
    linhas = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode == 0:
        avisos = [l for l in linhas if "[warn]" in l and "font family" not in l]
        return "ok" + (f" ({len(avisos)} aviso(s) além de fonte)" if avisos else ""), avisos
    return "FALHOU", linhas[-8:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--typst", action="append", help="versão instalada (repetível); padrão: todas")
    ap.add_argument("--suite", action="store_true", help="também roda tests/run_tests.py")
    ap.add_argument("--manter", action="store_true", help="mostra onde ficaram os PDFs")
    ap.add_argument("--raiz", default=str(REPO),
                    help="raiz a auditar (padrão: este repositório); use uma cópia para testar propostas")
    a = ap.parse_args()
    raiz = Path(a.raiz).expanduser().resolve()
    caso, refs_typ = raiz / CASO_REL, raiz / REFS_REL

    bins = [CACHE / "bin" / f"typst-{v}" for v in a.typst] if a.typst else typst_instalados()
    if not bins:
        raise SystemExit("Nenhum Typst no cache: rode antes bash tests/auditor/preparar.sh")

    achados = defaultdict(list)
    total = 0
    for b in bins:
        v = versao(str(b))
        if a.suite:
            st, det = rodar_suite(str(b))
            print(f"typst {v} | tests/run_tests.py: {st}")
            for l in det:
                print("    " + l)
        for cfg in CONFIGS:
            rotulo = f"{v} fv={cfg['frente-verso']} pag={cfg['paginacao']} ini={cfg['pagina-inicial']}"
            pdf = SAIDA / "casos" / (rotulo.replace(" ", "_").replace("=", "-") + ".pdf")
            r = compilar(caso, pdf, typst=str(b), raiz=raiz, entradas=cfg)
            total += 1
            if not r["ok"]:
                achados[("FALHA", "compilacao", r["erro"].split("\n")[0])].append(rotulo)
                continue
            for aviso in r["avisos"]:
                achados[("FALHA", "aviso", aviso.split("\n")[0])].append(rotulo)
            for nivel, ident, msg in verificar(pdf, cfg):
                if rotulo not in achados[(nivel, ident, msg)]:
                    achados[(nivel, ident, msg)].append(rotulo)

    achados_refs = defaultdict(list)
    n_refs = 0
    if refs_typ.exists():
        for b in bins:
            v = versao(str(b))
            pdf = SAIDA / "casos" / f"referencias-6023_{v}.pdf"
            r = compilar(refs_typ, pdf, typst=str(b), raiz=raiz)
            n_refs += 1
            if not r["ok"]:
                achados_refs[("FALHA", "compilacao", r["erro"].split("\n")[0])].append(v)
                continue
            for aviso in r["avisos"]:
                achados_refs[("FALHA", "aviso", aviso.split("\n")[0])].append(v)
            for chave in verificar_refs(pdf):
                achados_refs[chave].append(v)

    n_f = sum(1 for k in achados if k[0] == "FALHA")
    n_a = len(achados) - n_f
    print(f"casos-limite: {total} compilações ({len(bins)} versão(ões) × {len(CONFIGS)} configurações); "
          f"{n_f} falha(s), {n_a} ponto(s) de atenção")
    for (nivel, ident, msg), onde in sorted(achados.items()):
        em = "todas" if len(onde) == total else "; ".join(onde)
        print(f"  [{nivel}] {ident}: {msg}\n      em: {em}")
    if n_refs:
        nf_r = sum(1 for k in achados_refs if k[0] == "FALHA")
        print(f"referencias-6023: {n_refs} compilação(ões); {nf_r} falha(s), "
              f"{len(achados_refs) - nf_r} ponto(s) de atenção")
        for (nivel, ident, msg), onde in sorted(achados_refs.items()):
            em = "todas" if len(onde) == n_refs else "; ".join(onde)
            print(f"  [{nivel}] {ident}: {msg}\n      em: {em}")
        n_f += nf_r
    if a.manter:
        print(f"PDFs em {SAIDA / 'casos'}")
    sys.exit(1 if n_f else 0)


if __name__ == "__main__":
    main()
