#!/usr/bin/env python3
"""Suíte de regressão geométrica e estrutural do ABNTyp (NBR 14724:2024)."""
import os
import re
import subprocess
import sys
import tempfile
import pdfplumber

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTS_DIR = os.path.join(ROOT, "tests")
PT_TO_CM = 2.54 / 72.0

def cm(pt):
    return pt * PT_TO_CM

def approx(actual, expected, tol=0.25):
    return abs(actual - expected) <= tol

def compile_typ(src_path, out_pdf):
    res = subprocess.run(
        ["typst", "compile", "--root", ROOT, src_path, out_pdf],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise AssertionError(f"Falha ao compilar {src_path}:\n{res.stderr}")
    if "did not converge" in res.stderr:
        raise AssertionError(f"Layout não convergiu em {src_path}:\n{res.stderr}")
    if res.stderr.strip():
        print(f"  [warn] {os.path.basename(src_path)}: {res.stderr.strip()}")

def lines_on_page(page, min_top=75):
    words = [w for w in page.extract_words(extra_attrs=["size"]) if w["top"] >= min_top]
    by_y = {}
    for w in words:
        by_y.setdefault(round(w["top"], 1), []).append(w)
    out = []
    for y in sorted(by_y):
        lw = sorted(by_y[y], key=lambda x: x["x0"])
        out.append({
            "top": y,
            "x0": lw[0]["x0"],
            "x1": lw[-1]["x1"],
            "size": lw[0]["size"],
            "text": " ".join(x["text"] for x in lw),
        })
    return out

def header_nums(page):
    return [w for w in page.extract_words(extra_attrs=["size"]) if w["top"] < 75]

def test_anverso(tmpdir):
    pdf_path = os.path.join(tmpdir, "anverso.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr14724_anverso.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        # 1. Papel A4
        p1 = pdf.pages[0]
        assert approx(cm(p1.width), 21.0, 0.05) and approx(cm(p1.height), 29.7, 0.05), "Papel deve ser A4"

        # 2. Folha de rosto: natureza a 11.0cm (meio da mancha gráfica), 12pt
        p_rosto = pdf.pages[1]
        assert header_nums(p_rosto) == [], "Folha de rosto não deve exibir número"
        nat = [l for l in lines_on_page(p_rosto) if "Dissertação" in l["text"]][0]
        assert approx(cm(nat["x0"]), 11.0, 0.05), f"Natureza x0={cm(nat['x0']):.2f}cm != 11.0cm"
        assert approx(nat["size"], 12.0, 0.1), f"Natureza size={nat['size']} != 12pt"

        # 3. Ficha catalográfica: alinhada à esquerda dentro da caixa (x0 = 5.25cm), 10pt
        p_ficha = pdf.pages[2]
        ficha_lines = lines_on_page(p_ficha)
        assert approx(cm(ficha_lines[0]["x0"]), 5.25, 0.05), f"Ficha desalinhada: x0={cm(ficha_lines[0]['x0']):.2f}cm"
        assert approx(ficha_lines[0]["size"], 10.0, 0.1), "Ficha deve ser 10pt"

        # 4. Errata: vão 41.4pt, referência em espaço simples (13.8pt)
        p_errata = pdf.pages[3]
        el = lines_on_page(p_errata)
        assert approx(el[1]["top"] - el[0]["top"], 41.4, 0.5), f"Errata vão={el[1]['top'] - el[0]['top']:.2f}pt"
        assert approx(el[2]["top"] - el[1]["top"], 13.8, 0.5), f"Errata ref leading={el[2]['top'] - el[1]['top']:.2f}pt"

        # 5. Lista de ilustrações (tipo: "todas"): inclui Figura e Quadro, exclui Listagem (raw)
        p_lista = pdf.pages[7]
        lista_txt = "\n".join(l["text"] for l in lines_on_page(p_lista))
        assert "Figura 1 —" in lista_txt and "Quadro 1 —" in lista_txt, "Lista deve conter Figura e Quadro com travessão"
        assert "Listagem" not in lista_txt, "Lista de ilustrações não deve incluir raw/Listagem"

        # 6. Sumário: vão 41.4pt, passo 20.7pt (1,5)
        p_sum = pdf.pages[10]
        sl = lines_on_page(p_sum)
        assert approx(sl[1]["top"] - sl[0]["top"], 41.4, 0.5), f"Sumário vão={sl[1]['top'] - sl[0]['top']:.2f}pt"
        assert approx(sl[2]["top"] - sl[1]["top"], 20.7, 0.5), f"Sumário passo={sl[2]['top'] - sl[1]['top']:.2f}pt"

        # 7. Página da Introdução (P12 do PDF): número = 9 (capa, ficha e errata não contam)
        #    Flutuante no topo, vão 41.4pt, citação longa 7.0cm/10pt/11.5pt, rodapé 10pt/11.5pt
        p_intro = pdf.pages[11]
        h_intro = header_nums(p_intro)
        assert len(h_intro) == 1 and h_intro[0]["text"] == "9", f"Introdução número={h_intro} != ['9']"
        assert approx(cm(p_intro.width - h_intro[0]["x1"]), 2.0, 0.05), "Número deve ficar a 2.0cm da borda direita"
        il = lines_on_page(p_intro)
        assert "Figura 1 —" in il[0]["text"], f"Figura flutuante deveria estar no topo, veio: {il[0]['text']}"

        # Encontrar 1 INTRODUÇÃO e 1.1 SUBSEÇÃO
        idx_h1 = next(i for i, l in enumerate(il) if "INTRODUÇÃO" in l["text"])
        assert approx(il[idx_h1 + 1]["top"] - il[idx_h1]["top"], 41.4, 0.5), "Vão após seção primária != 41.4pt"
        idx_h2 = next(i for i, l in enumerate(il) if "SUBSEÇÃO" in l["text"])
        assert approx(il[idx_h2 + 1]["top"] - il[idx_h2]["top"], 41.4, 0.5), "Vão após subseção != 41.4pt"

        # Citação longa (linhas em x0=7.0cm e 10pt)
        cit = [l for l in il if approx(cm(l["x0"]), 7.0, 0.05) and approx(l["size"], 10.0, 0.1) and l["top"] < 650]
        assert len(cit) >= 2, f"Esperadas >=2 linhas na citação longa, achei {len(cit)}"
        assert approx(cit[1]["top"] - cit[0]["top"], 11.5, 0.3), "Citação longa leading != 11.5pt"

        # Notas de rodapé: 10pt uniforme e 11.5pt intra e inter-notas
        fn = [l for l in il if l["top"] > 700 and approx(l["size"], 10.0, 0.5)]
        assert len(fn) >= 3, f"Esperadas >=3 linhas de rodapé, achei {len(fn)}"
        for l in fn:
            assert approx(l["size"], 10.0, 0.1), f"Rodapé size={l['size']} != 10.0pt"
        for a, b in zip(fn, fn[1:]):
            assert approx(b["top"] - a["top"], 11.5, 0.4), f"Rodapé passo={b['top'] - a['top']:.2f}pt != 11.5pt"

        # 8. Página de figuras relativas (P13): 80%=12.8cm, 50%=8.0cm, 100%=16.0cm, 2cm<=3 linhas
        p_figs = pdf.pages[12]
        rects = sorted([r for r in p_figs.rects if r["width"] > 20 and r["height"] > 20], key=lambda r: r["top"])
        widths = [round(cm(r["width"]), 2) for r in rects]
        assert widths == [12.8, 8.0, 16.0, 2.0], f"Larguras relativas erradas: {widths}"
        fl = lines_on_page(p_figs)
        q_lines = [l for l in fl if l["top"] > rects[2]["bottom"] and l["top"] < rects[3]["top"] and not l["text"].startswith("Fonte:")]
        assert len(q_lines) <= 3, f"Quadro 2cm quebrou em {len(q_lines)} linhas (>3)"

        # 9. Apêndice com travessão
        p_ap = pdf.pages[13]
        assert any("APÊNDICE A —" in l["text"] for l in lines_on_page(p_ap)), "Apêndice deve usar travessão —"

    print("  [OK] nbr14724_anverso.typ")

def test_frente_verso(tmpdir):
    pdf_path = os.path.join(tmpdir, "fv.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr14724_frente_verso.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        # Localiza página da Introdução (exclui Sumário) e verso seguinte
        intro_idx = next(
            i for i, p in enumerate(pdf.pages)
            if any("INTRODUÇÃO" in l["text"] for l in lines_on_page(p))
            and not any("SUMÁRIO" in l["text"] for l in lines_on_page(p))
        )
        assert (intro_idx + 1) % 2 == 1, "Introdução deve abrir em página física ímpar (anverso)"
        h_anv = header_nums(pdf.pages[intro_idx])
        h_ver = header_nums(pdf.pages[intro_idx + 1])
        # Contagem literal da 5.3: ficha (verso da folha de rosto) e errata não contam
        # rosto=1, resumo=2, verso=3, sumário=4, verso=5, intro=6 (anverso, direita), verso=7 (esquerda)
        assert h_anv[0]["text"] == "6" and approx(cm(pdf.pages[intro_idx].width - h_anv[0]["x1"]), 2.0, 0.05), f"Anverso={h_anv}"
        assert h_ver[0]["text"] == "7" and approx(cm(h_ver[0]["x0"]), 2.0, 0.05), f"Verso={h_ver}"

    print("  [OK] nbr14724_frente_verso.typ")

def test_relatorio_errata(tmpdir):
    pdf_path = os.path.join(tmpdir, "rel.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr14724_relatorio_errata.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        heads = [[w["text"] for w in header_nums(p)] for p in pdf.pages]
        # P1 capa=[], P2 rosto=['11'], P3 errata=[], P4 errata cont=[], P5 sumario=['12'], P6 intro=['13']
        assert heads == [[], ["11"], [], [], ["12"], ["13"]], f"Cabeçalhos inesperados: {heads}"
        # Relatório em espaço simples: vão de títulos = 27.6pt, sumário = 13.8pt
        sl = lines_on_page(pdf.pages[4])
        assert approx(sl[1]["top"] - sl[0]["top"], 27.6, 0.5), f"Sumário relatório vão={sl[1]['top'] - sl[0]['top']:.2f}pt"
        assert approx(sl[2]["top"] - sl[1]["top"], 13.8, 0.5), f"Sumário relatório passo={sl[2]['top'] - sl[1]['top']:.2f}pt"

    print("  [OK] nbr14724_relatorio_errata.typ")

def test_csl_sync():
    res = subprocess.run(
        [sys.executable, os.path.join(TESTS_DIR, "gerar_csl_auxiliares.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr or res.stdout
    print("  [OK] CSL auxiliares sincronizados com abnt.csl")

def test_nbr10520_autordata(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr10520.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr10520_citacoes.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        # R01: sem letras falsas 1995a / 1998b
        assert "1995a" not in full_text and "1998b" not in full_text, f"R01 falhou (letras falsas):\n{full_text}"
        assert "(Cagliari, 1986, p. 104 apud Suassuna, 1995, p. 55)" in full_text, "R01 apud incorreto"
        # R02: obra sem autoria em pag() preserva título
        assert "Anteprojeto [...] (1987, p. 55)" in full_text, "R02 falhou"
        # R03: apud com consultada sem autoria
        assert "(Freire, 1994 apud A flor [...], 1995, p. 4)" in full_text, "R03 falhou"
        # R04 + R06: mistura @chave e pag() mantém desambiguação e ordem direta O. Barbosa
        assert "(Barbosa, C., 1958)" in full_text and "O. Barbosa (1958)" in full_text, f"R04A/R06 falhou:\n{full_text}"
        assert "Reeside (1927a)" in full_text and "(Reeside, 1927b)" in full_text, f"R04B falhou:\n{full_text}"
        # R05: anos separados por vírgula
        assert "(Dreyfuss, 1989, 1991, 1995)" in full_text, "R05A falhou"
        assert "Cruz, Correa e Costa (1998, 1999, 2000)" in full_text, "R05B falhou"
        # R07: evento sem autor sem MAIÚSCULAS
        assert "(Anais [...], 2020)" in full_text, "R07 falhou"
        # R13: ponto final automático em citacao-longa
        assert "(Nichols, 1993, p. 181)." in full_text, "R13 falhou"
        # R14: sem espaços dentro das aspas em citacao-curta
        assert "\u201ctexto sem espaços nas pontas\u201d" in full_text, "R14 falhou"
        # R18: pag() com localizacao, traducao, grifo
        assert "Brody e Harnad (2004, slide 2, tradução nossa, grifo nosso)" in full_text, "R18 falhou"
        # R19: citar-varios com acento ordenado (Ávila antes de Costa)
        assert "(Ávila, 2019; Costa, 2021; Silva, 2020)" in full_text, "R19 falhou"
        # R20: apud na sentença
        assert "Freire (1994, p. 13 apud Suassuna, 1995, p. 55)" in full_text, "R20 falhou"
        # R21: volume em notas abreviadas
        assert "Id., 2006, v. 1, p. 12." in full_text, "R21 falhou"
        # T16 (N1): dois autores diferentes no mesmo ano (1991) via abnt-ano.csl NÃO geram 1991a/1991b
        assert "1991a" not in full_text and "1991b" not in full_text, f"T16/N1 falhou (1991a/b falsos):\n{full_text}"
        assert "(Cruz; Correa; Costa, 1990, 1991)" in full_text, "T16 cruz falhou"
        assert "Hubert Dreyfuss (1991)" in full_text, "T16 pag autor falhou"
        # T17 (N2): entidade com parênteses em citar-anos(frase: true)
        assert "Confederação Nacional da Indústria (Brasil) (1993, 1995)" in full_text, f"T17/N2 falhou:\n{full_text}"

        # R15: expressões latinas em itálico no PDF
        italic_words = {
            w["text"]
            for p in pdf.pages
            for w in p.extract_words(extra_attrs=["fontname"])
            if "Italic" in w["fontname"] or "Oblique" in w["fontname"]
        }
        for tok in ("apud", "et", "al.", "Id.", "Ibid.", "op.", "cit.", "loc.", "passim", "Cf.", "seq."):
            assert tok in italic_words, f"R15 falhou: '{tok}' não está em itálico ({italic_words})"

    print("  [OK] nbr10520_citacoes.typ")

def test_nbr10520_numerico(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr10520_num.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr10520_numerico.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        p1 = pdf.pages[0]
        txt1 = p1.extract_text() or ""
        # R08: expoente colado à aspa de fechamento (sem espaço)
        assert "viver\u201d1, p. 34 e segue a frase." in txt1, f"R08/R09 falhou:\n{txt1}"
        # R10: localizacao, traducao, grifo
        assert "(2, local. 72, tradução nossa, grifo nosso)." in txt1, f"R10 falhou:\n{txt1}"
        # R15: apud em itálico no numérico
        italic_words = {w["text"] for w in p1.extract_words(extra_attrs=["fontname"]) if "Italic" in w["fontname"] or "Oblique" in w["fontname"]}
        assert "apud" in italic_words, "R15 numérico falhou: apud não está em itálico"
        # R11: citacao-num-longa com passo 11.5pt inclusive entre parágrafos internos
        il = lines_on_page(p1)
        cit = [l for l in il if approx(cm(l["x0"]), 7.0, 0.05) and approx(l["size"], 10.0, 0.1)]
        assert len(cit) >= 4, f"R11: esperadas >=4 linhas em citacao-num-longa, achei {len(cit)}"
        for a, b in zip(cit, cit[1:]):
            assert approx(b["top"] - a["top"], 11.5, 0.4), f"R11 passo={b['top'] - a['top']:.2f}pt != 11.5pt"

        # R12: bibliografia-numerica: vão 41.4pt, passo 27.6pt entre entradas, sem nota cinza
        p2 = pdf.pages[1]
        txt2 = p2.extract_text() or ""
        assert "omitidas" not in txt2, "R12 falhou: nota cinza de omitidas ainda aparece no PDF"
        bl = lines_on_page(p2)
        assert approx(bl[1]["top"] - bl[0]["top"], 41.4, 0.5), f"R12 vão={bl[1]['top'] - bl[0]['top']:.2f}pt"
        assert approx(bl[2]["top"] - bl[1]["top"], 27.6, 0.5), f"R12 entre entradas={bl[2]['top'] - bl[1]['top']:.2f}pt"

    print("  [OK] nbr10520_numerico.typ")

def test_nbr6023_referencias(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr6023.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr6023_referencias.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        # A1: [S. l.: s. n.], [s. d.] completo com ponto e colchetes fechados
        assert "[S. l.: s. n.], [s. d.]." in full_text, f"A1 falhou:\n{full_text}"
        assert "[S. l:" not in full_text, "A1: ainda falta ponto em S. l."
        # A6: sem espaço duplo antes de [S. l.]: Atlas
        assert "Livro sem local. [S. l.]: Atlas, 2020." in full_text, f"A6 falhou:\n{full_text}"
        assert "  [S. l.]" not in full_text, "A6: espaço duplo antes de [S. l.]"
        # A2: et al. em itálico na lista de referências
        italic_words = {
            w["text"]
            for p in pdf.pages[1:]
            for w in p.extract_words(extra_attrs=["fontname"])
            if "Italic" in w["fontname"] or "Oblique" in w["fontname"]
        }
        for tok in ("et", "al", "S.", "l.:", "s.", "n.", "l."):
            assert tok in italic_words, f"A2/A5 falhou: '{tok}' não está em itálico ({italic_words})"
        # A3 / 10520 6.1.6: letras na lista seguem ordem consistente (2010a antes de 2010b)
        assert full_text.index("2010a.") < full_text.index("2010b."), f"A3/6.1.6: 2010a deve preceder 2010b na lista:\n{full_text}"
        # A4: date = {2020?} gera [2020?] na chamada e na lista
        assert "(Mendes, [2020?])" in full_text, f"A4 chamada falhou:\n{full_text}"
        assert "Goiânia: UFG, [2020?]." in full_text, f"A4 lista falhou:\n{full_text}"
        # N2: sem citação vazia "; ;"
        assert "; ;" not in full_text, f"N2 falhou (citação vazia):\n{full_text}"
        assert "(Aznar, 1957; Aznar, [s. d.]; Neves, 2011)" in full_text, f"N2 texto:\n{full_text}"
        # N3: @inproceedings sem eventtitle não gera "In: 2011"
        assert "In: 2011" not in full_text, f"N3 falhou:\n{full_text}"
        assert "In: Anais do Congresso. São Paulo: USP, 2011." in full_text, f"N3 texto:\n{full_text}"
        # N4: @report com institution não põe UFJ antes do título e usa UFJ como publicadora
        assert "RAMOS, Ivo. UFJ." not in full_text, f"N4 falhou:\n{full_text}"
        assert "RAMOS, Ivo. Relatório técnico. Jataí: UFJ, 2022." in full_text, f"N4 texto:\n{full_text}"
        # D1 (NBR 6023:2025): DOI com dois-pontos ("DOI: ")
        assert "DOI: https://doi.org/10.1590/S1980-220X2017020403304." in full_text.replace("//\n", "//"), f"D1 (DOI:) falhou:\n{full_text}"
        # D2 (NBR 6023:2025, 7.7.6): e-localização preserva zero à esquerda e sai sem prefixo após volume
        assert "São Paulo, v. 52, e03304, 2018." in full_text, f"D2 (e-localização) falhou:\n{full_text}"
        assert "e3304" not in full_text, f"D2: zero à esquerda perdido em e03304:\n{full_text}"
        # D2 regressão: @article com type={Resenha} sem eid não imprime "Resenha" no lugar da página
        flat_text = " ".join(full_text.split())
        assert "Curitiba, v. 2, 2021." in flat_text and "Resenha" not in flat_text, f"D2 (type em article) falhou:\n{full_text}"
        # D2 borda: @article com type e eid simultâneos preserva eid
        assert "Recife, v. 7, e00912, 2024." in flat_text, f"D2 (type+eid) falhou:\n{full_text}"

    print("  [OK] nbr6023_referencias.typ")

def test_nbr6024_6027_6028(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr6024_6027_6028.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr6024_6027_6028.typ"), pdf_path)

    def lines_with_font(page, min_top=75):
        words = [w for w in page.extract_words(extra_attrs=["fontname", "size"]) if w["top"] >= min_top]
        by_y = {}
        for w in words:
            by_y.setdefault(round(w["top"], 1), []).append(w)
        out = []
        for y in sorted(by_y):
            lw = sorted(by_y[y], key=lambda x: x["x0"])
            out.append({
                "top": y,
                "x0": lw[0]["x0"],
                "w1_x0": lw[1]["x0"] if len(lw) > 1 else None,
                "x1": lw[-1]["x1"],
                "font": lw[0]["fontname"],
                "words": lw,
                "text": " ".join(x["text"] for x in lw),
            })
        return out

    with pdfplumber.open(pdf_path) as pdf:
        # --- NBR 6028:2021 (P1: RESUMO com referência + P2: RESUMEN) ---
        p_res = pdf.pages[0]
        rl = lines_with_font(p_res)
        # Título centralizado na área útil (3.0cm..19.0cm -> centro = 11.0cm = 311.8pt)
        assert rl[0]["text"] == "RESUMO" and approx((rl[0]["x0"] + rl[0]["x1"]) / 2, 311.8, 1.0), f"6028 título: {rl[0]}"
        # Referência logo após título (41.4pt), em espaço simples (13.8pt) e alinhada à esquerda (85.0pt)
        assert approx(rl[1]["top"] - rl[0]["top"], 41.4, 0.5), f"6028 vão título-ref={rl[1]['top'] - rl[0]['top']:.2f}pt"
        assert approx(rl[1]["x0"], 85.0, 0.5), f"6028 ref x0={rl[1]['x0']:.1f}"
        assert approx(rl[2]["top"] - rl[1]["top"], 13.8, 0.5), f"6028 ref espaço simples={rl[2]['top'] - rl[1]['top']:.2f}pt"
        # Corpo do resumo após vão 41.4pt, sem recuo de 1ª linha, passo 20.7pt (1,5)
        idx_body = next(i for i, l in enumerate(rl) if l["text"].startswith("Este resumo"))
        assert approx(rl[idx_body]["top"] - rl[idx_body - 1]["top"], 41.4, 0.5), "6028 vão ref-corpo != 41.4pt"
        assert approx(rl[idx_body]["x0"], 85.0, 0.5), "6028 corpo sem recuo"
        assert approx(rl[idx_body + 1]["top"] - rl[idx_body]["top"], 20.7, 0.5), "6028 corpo passo != 20.7pt"
        # Palavras-chave após vão 41.4pt, separadas por '; ' e terminadas por '.' (mesmo com footnote no último item)
        idx_last_body = next(i for i, l in enumerate(rl) if "resumos acadêmicos." in l["text"])
        idx_kw = next(i for i, l in enumerate(rl) if l["text"].startswith("Palavras-chave:"))
        assert approx(rl[idx_kw]["top"] - rl[idx_last_body]["top"], 41.4, 0.5), f"6028 vão palavras-chave={rl[idx_kw]['top'] - rl[idx_last_body]['top']:.2f}pt"
        # O marcador da nota (sobrescrito) pode ou não ser extraído entre "ABNT" e o ponto,
        # conforme a fonte; o que importa é haver exatamente um ponto final.
        assert re.search(r"ABNT\d*\.$", rl[idx_kw]["text"].replace(" ;", ";").replace(" .", ".")) \
            and not rl[idx_kw]["text"].endswith(".."), \
            f"6028 kw com footnote perdeu ponto final: {rl[idx_kw]['text']}"

        # P2: foreign-abstract("Resumen") -> RESUMEN maiúsculo centralizado, sem ponto duplo mesmo em content formatado
        p_es = pdf.pages[1]
        esl = lines_with_font(p_es)
        assert esl[0]["text"] == "RESUMEN" and approx((esl[0]["x0"] + esl[0]["x1"]) / 2, 311.8, 1.0), f"6028 RESUMEN: {esl[0]}"
        assert esl[-1]["text"].replace(" .", ".").endswith("aegypti.") and ".." not in esl[-1]["text"], f"6028 ponto duplo em content formatado: {esl[-1]['text']}"

        # --- NBR 6027:2012 (P3: SUMÁRIO) ---
        p_sum = pdf.pages[2]
        sl = lines_with_font(p_sum)
        # 6.1: título "SUMÁRIO" em caixa alta centralizado com destaque de seção primária
        assert sl[0]["text"] == "SUMÁRIO" and "Bold" in sl[0]["font"], f"6027 6.1 título: {sl[0]}"
        assert approx((sl[0]["x0"] + sl[0]["x1"]) / 2, 311.8, 1.0), f"6027 6.1 centro: {sl[0]}"
        # 5.7: hyperlinks presentes nas entradas (5 seções + 3 pós-textuais = 8)
        assert len(p_sum.annots) >= 8, f"6027 5.7 hyperlinks={len(p_sum.annots)} < 8"
        sum_txt = "\n".join(l["text"] for l in sl)
        # 3.4 / 6024 4.1 b: todos os 5 níveis no sumário padrão; nível 6 e pré-textuais fora (6.3)
        for ind in ("1 SEÇÃO PRIMÁRIA", "1.1 SEÇÃO SECUNDÁRIA", "1.1.1 Seção terciária", "1.1.1.1 Seção quaternária", "1.1.1.1.1 Seção quinária"):
            assert ind in sum_txt, f"6027 faltou entrada '{ind}' no sumário:\n{sum_txt}"
        assert "sexto nível" not in sum_txt, "6027/6024: nível 6 não deve constar no sumário padrão"
        assert "RESUMO" not in sum_txt and "RESUMEN" not in sum_txt, "6027 6.3: pré-textuais não podem constar no sumário"
        # 5.1 & 5.2: indicativos na margem esquerda (85.0pt); títulos e pós-textuais alinhados na mesma coluna
        ind_lines = [l for l in sl[1:] if l["words"][0]["text"][0].isdigit()]
        assert len(ind_lines) == 5, f"Esperadas 5 linhas com indicativo, achei {len(ind_lines)}"
        title_col_x0 = ind_lines[0]["w1_x0"]
        for l in ind_lines:
            assert approx(l["x0"], 85.0, 0.5), f"6027 5.1 indicativo fora da margem: {l['text']} x0={l['x0']}"
            assert approx(l["w1_x0"], title_col_x0, 0.5), f"6027 5.2 título desalinhado: {l['text']} w1={l['w1_x0']} != {title_col_x0}"
        for post in ("REFERÊNCIAS", "APÊNDICE A", "ANEXO A"):
            pl = next(l for l in sl if l["text"].startswith(post))
            assert approx(pl["x0"], title_col_x0, 0.5), f"6027 5.2 pós-textual desalinhado: {pl['text']} x0={pl['x0']} != {title_col_x0}"
        # 6.2: destaque tipográfico espelha seções (1=bold, 2=regular, 3=bold, 4=regular, 5=italic)
        assert "Bold" in ind_lines[0]["font"]
        assert "Bold" not in ind_lines[1]["font"] and "Italic" not in ind_lines[1]["font"]
        assert "Bold" in ind_lines[2]["font"]
        assert "Bold" not in ind_lines[3]["font"] and "Italic" not in ind_lines[3]["font"]
        assert "Italic" in ind_lines[4]["font"]
        # 5.4: todos os números de página do sumário alinhados à margem direita (538.6pt), nunca à esquerda
        for l in sl[1:]:
            assert not (len(l["words"]) == 1 and l["words"][0]["text"].isdigit() and l["x0"] < 500), \
                f"6027 5.4: número de página quebrou para a esquerda: {l}"
            if l["words"][-1]["text"].isdigit():
                assert approx(l["x1"], 538.6, 1.0), f"6027 5.4: número de página fora da margem direita: {l}"

        # --- NBR 6024:2012 (Seções 1..5, nível 6, alíneas, subalíneas, títulos sem número) ---
        all_lines = []
        for p in pdf.pages[3:]:
            all_lines.extend(lines_with_font(p))

        # 4.1 c, i: títulos multilinha alinhados à esquerda (não justificados) e 2ª linha sob 1ª letra do título
        for prefix in ("1 SEÇÃO PRIMÁRIA", "1.1 SEÇÃO SECUNDÁRIA", "1.1.1 Seção terciária", "1.1.1.1 Seção quaternária", "1.1.1.1.1 Seção quinária"):
            idx = next(i for i, l in enumerate(all_lines) if l["text"].startswith(prefix))
            l1, l2 = all_lines[idx], all_lines[idx + 1]
            assert l1["x1"] < 538.0, f"6024 4.1 c: título justificado em vez de alinhado à esquerda: {l1['text']} (x1={l1['x1']})"
            assert approx(l2["x0"], l1["w1_x0"], 0.6), f"6024 4.1 i: 2ª linha ({l2['x0']}) != 1ª letra do título ({l1['w1_x0']}) em '{prefix}'"

        # 4.1 b: nível 6 sem indicativo numérico e @rótulo aponta para o título (sem "Seção " vazio)
        l6 = next(l for l in all_lines if "Seção de sexto nível" in l["text"])
        assert l6["text"].startswith("Seção de sexto nível"), f"6024 4.1 b: nível 6 recebeu numeração: {l6['text']}"
        all_txt_pre = "\n".join(l["text"] for l in all_lines)
        assert "Ver Seção de sexto nível que ultrapassa o limite da seção quinária e Seção 1.1.1.1.1." in " ".join(all_txt_pre.split()), \
            f"6024 4.1 b: referência cruzada @sexto/@quinto falhou:\n{all_txt_pre}"

        # 4.2 c, d, g: alíneas a)..z), aa), bb), recuo da margem esquerda, 2ª linha sob 1ª letra
        idx_a = next(i for i, l in enumerate(all_lines) if l["text"].startswith("a) primeira alínea"))
        la1, la2 = all_lines[idx_a], all_lines[idx_a + 1]
        assert la1["x0"] > 95.0, f"6024 4.2 d: alínea sem recuo (x0={la1['x0']})"
        assert approx(la2["x0"], la1["w1_x0"], 0.6), f"6024 4.2 g: 2ª linha da alínea ({la2['x0']}) != texto ({la1['w1_x0']})"
        all_txt = "\n".join(l["text"] for l in all_lines)
        assert "z) vigésima sexta;" in all_txt and "aa) vigésima sétima;" in all_txt and "bb) vigésima oitava." in all_txt, \
            "6024 4.2 c: alíneas após z) devem usar letras dobradas (aa), bb))"

        # 4.3 a, b, d: subalíneas com travessão (U+2014), recuo em relação à alínea, 2ª linha alinhada
        idx_sa = next(i for i, l in enumerate(all_lines) if "primeira subalínea aninhada" in l["text"])
        sa1, sa2 = all_lines[idx_sa], all_lines[idx_sa + 1]
        assert sa1["text"].startswith("\u2014 "), f"6024 4.3 a: subalínea deve começar com travessão U+2014, veio {repr(sa1['text'][:3])}"
        assert sa1["x0"] > la1["x0"] + 10.0, f"6024 4.3 b: subalínea ({sa1['x0']}) sem recuo em relação à alínea ({la1['x0']})"
        assert approx(sa2["x0"], sa1["w1_x0"], 0.6), f"6024 4.3 d: 2ª linha da subalínea ({sa2['x0']}) != texto ({sa1['w1_x0']})"

        # Função auxiliar #subalineas também usa U+2014
        sa_fn = next(l for l in all_lines if "subalínea via função auxiliar" in l["text"])
        assert sa_fn["text"].startswith("\u2014 "), f"6024 4.3 a (#subalineas): esperado U+2014, veio {repr(sa_fn['text'][:3])}"

        # NBR 6028 4.2: resenha com título centralizado, referência em espaço simples e autor à direita
        l_resenha = next(l for l in all_lines if l["text"] == "RESENHA")
        assert approx((l_resenha["x0"] + l_resenha["x1"]) / 2, 311.8, 1.0), f"6028 4.2 RESENHA não centralizado: {l_resenha}"
        l_autor_res = next(l for l in all_lines if l["text"] == "Maria Oliveira")
        assert approx(l_autor_res["x1"], 538.6, 1.0), f"6028 4.2 autor da resenha não alinhado à direita: {l_autor_res}"

        # 4.1 h: títulos pós-textuais sem indicativo efetivamente centralizados (não encostados em 85pt)
        for titulo in ("REFERÊNCIAS", "APÊNDICE A — QUESTIONÁRIO", "ANEXO A — DOCUMENTO"):
            tl = next(l for l in all_lines if l["text"] == titulo)
            assert approx((tl["x0"] + tl["x1"]) / 2, 311.8, 1.5), f"6024 4.1 h: '{titulo}' não centralizado (x0={tl['x0']}, x1={tl['x1']})"

    print("  [OK] nbr6024_6027_6028.typ")

def test_nbr6028_paragrafo_unico(tmpdir):
    """NBR 6028:2021 4.1.2 ("deve"): resumo em parágrafo único, sem enumeração de tópicos."""
    cabecalho = '#import "/lib.typ": *\n#show: normas-abnt\n'
    aceitos = {
        "simples": '#resumo([Texto único com _itálico_ e *negrito*.], palavras-chave: ("a",))',
        "pontas": '#resumo[\n\nTexto com linhas em branco só nas pontas.\n\n]',
        "nota": '#resumo[Texto com nota#footnote[Nota com\n\ndois parágrafos.] no meio.]',
        "set-rule": '#resumo[#set text(lang: "pt")\nTexto após regra set.]',
    }
    recusados = {
        "dois-paragrafos": ('#resumo[Primeiro.\n\nSegundo.]', "mais de um parágrafo"),
        "lista": ('#resumo[Texto:\n- um;\n- dois.]', "enumeração de tópicos"),
        "enumeracao": ('#resumo[Texto:\n+ um;\n+ dois.]', "enumeração de tópicos"),
        "apos-set-rule": ('#resumo[#set text(lang: "pt")\nUm.\n\nDois.]', "mais de um parágrafo"),
        "estrangeiro": ('#foreign-abstract(conteudo: [One.\n\nTwo.])', "mais de um parágrafo"),
        "relatorio": ('#resumo-relatorio[Um.\n\nDois.]', "mais de um parágrafo"),
    }
    def compila(nome, corpo):
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6028_", suffix=".typ", delete=False) as f:
            f.write(cabecalho + corpo + "\n")
            src = f.name
        try:
            return subprocess.run(
                ["typst", "compile", "--root", ROOT, src, os.path.join(tmpdir, nome + ".pdf")],
                capture_output=True, text=True,
            )
        finally:
            os.remove(src)
    for nome, corpo in aceitos.items():
        res = compila(nome, corpo)
        assert res.returncode == 0, f"6028 4.1.2: caso válido '{nome}' recusado:\n{res.stderr}"
    for nome, (corpo, motivo) in recusados.items():
        res = compila(nome, corpo)
        assert res.returncode != 0, f"6028 4.1.2: caso '{nome}' deveria interromper a compilação"
        assert "NBR 6028:2021 4.1.2" in res.stderr and motivo in res.stderr, \
            f"6028 4.1.2: mensagem inesperada em '{nome}':\n{res.stderr}"
    print("  [OK] nbr6028 4.1.2 (parágrafo único, sem enumeração de tópicos)")

def test_nbr6022_artigo(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr6022_artigo.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr6022_artigo.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        p1 = pdf.pages[0]
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)

        # 6.1: paginação visível desde a p. 1 em tamanho menor uniforme (10pt) à direita (538.6pt)
        for pi, p in enumerate(pdf.pages, 1):
            hn = header_nums(p)
            assert len(hn) == 1 and hn[0]["text"] == str(pi), f"6022 6.1 p.{pi} header={hn}"
            assert approx(hn[0]["size"], 10.0, 0.1), f"6022 6.1 paginação size={hn[0]['size']} != 10pt"
            assert approx(hn[0]["x1"], 538.6, 0.6), f"6022 6.1 paginação x1={hn[0]['x1']}"

        # 5.1: ordem dos pré-textuais (título -> título-en -> autores -> RESUMO -> ABSTRACT -> datas -> DOI -> 1 INTRODUÇÃO)
        ordem = [
            "CONFORMIDADE NORMATIVA DE ARTIGOS CIENTÍFICOS:",
            "Normative compliance of scientific articles",
            "Ana Silva",
            "RESUMO",
            "Palavras-chave:",
            "ABSTRACT",
            "Keywords:",
            "Data de submissão: 10 de março de 2026.",
            "Data de aprovação: 20 de abril de 2026.",
            "DOI: https://doi.org/10.5555/nbr6022.2026.01",
            "1 INTRODUÇÃO",
        ]
        pos = [full_text.index(tok) for tok in ordem]
        assert pos == sorted(pos), f"6022 5.1 ordem pré-textual incorreta: {list(zip(ordem, pos))}"
        # Sem ponto duplo nas datas ou nas palavras-chave formatadas / com footnote
        assert ".." not in full_text, f"6022/6028 ponto duplo encontrado:\n{full_text}"
        assert "Aedes aegypti." in full_text.replace(" .", "."), "6022 5.1.3 palavra-chave formatada falhou"

        # 5.1.2: afiliações com sistema de chamada próprio (* e †) e 1ª nota do corpo iniciando em 1
        p1_words = p1.extract_words(extra_attrs=["size"])
        assert any(w["text"] == "*" for w in p1_words) and any(w["text"] == "†" for w in p1_words), \
            "6022 5.1.2: afiliações devem usar símbolos (*, †)"
        # O marcador da nota pode sair como palavra isolada ("1") ou colado à seguinte
        # ("1Primeira"), conforme a fonte e o extrator; o que importa é a numeração começar em 1.
        assert any(re.match(r"1(?!\d)", w["text"]) and w["top"] > 690 for w in p1_words) \
            and not any(re.match(r"2(?!\d)", w["text"]) and w["top"] > 690 for w in p1_words), \
            "6022 5.1.2: primeira nota do corpo deve começar em 1 (sem colidir com afiliações)"
        fn_lines = [l for l in lines_on_page(p1) if l["top"] > 690]
        assert any("Doutora em Ciência" in l["text"] and approx(l["size"], 10.0, 0.1) for l in fn_lines), \
            f"6022 6.1 nota de afiliação != 10pt: {fn_lines}"
        # Abstract em inglês usa hifenização inglesa (sem hífen repetido do português "-textual")
        assert "\n-textual" not in full_text, "6022: ABSTRACT hifenizou com regra do português (-textual)"

        # 6.1: citação longa, legenda de figura, fonte e nota todos em 10pt uniforme
        all_lines = []
        for p in pdf.pages:
            all_lines.extend(lines_on_page(p))
        for tok in ("Citação direta com mais de três linhas", "Figura 1 —", "Fonte: Elaborado", "Nota: Nota explicativa"):
            line = next(l for l in all_lines if tok in l["text"])
            assert approx(line["size"], 10.0, 0.1), f"6022 6.1 '{tok}' size={line['size']} != 10pt"

        # 6.5: equação numerada (1) alinhada à direita
        eq_num = next(
            w for p in pdf.pages for w in p.extract_words()
            if w["text"] == "(1)" and w["top"] >= 75
        )
        assert approx(eq_num["x1"], 538.6, 1.0), f"6022 6.5 equação (1) fora da margem direita: {eq_num}"

        # 5.3: pós-textuais na ordem (REFERÊNCIAS -> APÊNDICE A -> ANEXO A -> AGRADECIMENTOS) e centralizados
        pos_post = [full_text.index(t) for t in ("REFERÊNCIAS", "APÊNDICE A —", "ANEXO A —", "AGRADECIMENTOS")]
        assert pos_post == sorted(pos_post), f"6022 5.3 ordem pós-textual incorreta: {pos_post}"
        for titulo in ("REFERÊNCIAS", "APÊNDICE A — INSTRUMENTO DE COLETA", "ANEXO A — DOCUMENTO EXTERNO", "AGRADECIMENTOS"):
            tl = next(l for l in all_lines if l["text"] == titulo)
            assert approx((tl["x0"] + tl["x1"]) / 2, 311.8, 1.5), f"6022 5.3 '{titulo}' não centralizado: {tl}"

    # 5.1.3 / 6028 4.1.2: resumo do artigo também rejeita mais de um parágrafo
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6022_", suffix=".typ", delete=False) as f:
        f.write('#import "/lib.typ": *\n#show: artigo.with(titulo: "T", resumo: [Um.\n\nDois.])\n= Intro\nTexto.\n')
        src_bad = f.name
    try:
        res_bad = subprocess.run(
            ["typst", "compile", "--root", ROOT, src_bad, os.path.join(tmpdir, "bad6022.pdf")],
            capture_output=True, text=True,
        )
    finally:
        os.unlink(src_bad)
    assert res_bad.returncode != 0 and "NBR 6028:2021 4.1.2" in res_bad.stderr, \
        f"6022/6028: resumo do artigo deveria recusar 2 parágrafos:\n{res_bad.stderr}"

    # 6.1 / 6.5 em periodical-article(): paginação 10pt, legenda 10pt e equação numerada (1)
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_per_", suffix=".typ", delete=False) as f:
        f.write(
            '#import "/lib.typ": *\n'
            '#show: periodical.with(titulo: "Revista Teste", local: "Goiânia", volume: 1, numero: 1, ano: 2026)\n'
            '#periodical-article(titulo: "Artigo em periódico", resumo: [Resumo único.], palavras-chave: ("teste",))[\n'
            '= Introdução\n'
            '$ a + b = c $\n'
            '#container(titulo: [Figura no periódico], fonte: [Autor (2026).])[#rect(width: 6cm, height: 1.5cm)]\n'
            ']\n'
        )
        per_src = f.name
    per_pdf = os.path.join(tmpdir, "per_art.pdf")
    try:
        compile_typ(per_src, per_pdf)
    finally:
        os.unlink(per_src)
    with pdfplumber.open(per_pdf) as pdf:
        hn = header_nums(pdf.pages[0])
        assert len(hn) == 1 and approx(hn[0]["size"], 10.0, 0.1), f"6022 6.1 periodical paginação != 10pt: {hn}"
        pl = lines_on_page(pdf.pages[0])
        fig_l = next(l for l in pl if "Figura 1 —" in l["text"])
        assert approx(fig_l["size"], 10.0, 0.1), f"6022 6.1 periodical legenda != 10pt: {fig_l}"
        eq_w = next(w for w in pdf.pages[0].extract_words() if w["text"] == "(1)" and w["top"] >= 75)
        assert approx(eq_w["x1"], 538.6, 1.0), f"6022 6.5 periodical equação (1) desalinhada: {eq_w}"

    print("  [OK] nbr6022_artigo.typ")

def test_nbr15287_projeto(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr15287_projeto.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr15287_projeto.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)

        # P1 capa, P2 folha de rosto, P3 sumário: pré-textuais sem número exibido (5.3)
        for pi in (0, 1, 2):
            assert header_nums(pdf.pages[pi]) == [], f"15287 5.3 p.{pi+1} pré-textual não deve exibir número"

        # Capa (4.1.1): ordem e 12pt
        p1_txt = pdf.pages[0].extract_text() or ""
        ordem_capa = [
            "UNIVERSIDADE FEDERAL DE EXEMPLO",
            "MARIA AUDITORA",
            "AUDITORIA NORMATIVA DE PROJETOS DE PESQUISA:",
            "Volume 2",
            "GOIÂNIA",
            "2026",
        ]
        pos_capa = [p1_txt.index(tok) for tok in ordem_capa]
        assert pos_capa == sorted(pos_capa), f"15287 4.1.1 ordem capa incorreta: {pos_capa}"

        # Folha de rosto (4.2.1.1 & 5.2): tipo-projeto a 11.0cm (meio da mancha), 12pt, espaço simples (13.8pt),
        # Orientador e Coorientador separados por 13.8pt (sem quebra dupla) e 27.6pt após entidade
        rl = lines_on_page(pdf.pages[1])
        idx_tipo = next(i for i, l in enumerate(rl) if "Projeto de pesquisa" in l["text"])
        assert approx(cm(rl[idx_tipo]["x0"]), 11.0, 0.05), f"15287 5.2 tipo-projeto x0={cm(rl[idx_tipo]['x0']):.2f}cm != 11.0cm"
        assert approx(rl[idx_tipo]["size"], 12.0, 0.1), f"15287 5.1 tipo-projeto size={rl[idx_tipo]['size']}"
        assert approx(rl[idx_tipo + 1]["top"] - rl[idx_tipo]["top"], 13.8, 0.5), "15287 5.2 tipo-projeto deve ser espaço simples"
        idx_ori = next(i for i, l in enumerate(rl) if l["text"].startswith("Orientador:"))
        idx_co = next(i for i, l in enumerate(rl) if l["text"].startswith("Coorientador:"))
        assert approx(rl[idx_co]["top"] - rl[idx_ori]["top"], 13.8, 0.5), f"15287 5.2 orient/coorient passo={rl[idx_co]['top'] - rl[idx_ori]['top']:.2f}pt != 13.8pt"
        assert approx(rl[idx_ori]["top"] - rl[idx_ori - 1]["top"], 27.6, 0.6), f"15287 5.2 vão antes de Orientador={rl[idx_ori]['top'] - rl[idx_ori - 1]['top']:.2f}pt != 27.6pt"

        # 5.3: paginação contínua para volume 2 (pagina-inicial: 21 -> rosto=21, sumário=22, intro=23)
        h_intro = header_nums(pdf.pages[3])
        assert len(h_intro) == 1 and h_intro[0]["text"] == "23", f"15287 5.3 intro num={h_intro} != ['23']"
        assert approx(h_intro[0]["size"], 10.0, 0.1), f"15287 5.1 paginação size={h_intro[0]['size']} != 10pt"
        assert approx(h_intro[0]["x1"], 538.6, 0.6), f"15287 5.3 paginação x1={h_intro[0]['x1']}"

        # 5.7: equação (1) alinhada à direita
        eq_w = next(w for p in pdf.pages for w in p.extract_words() if w["text"] == "(1)" and w["top"] >= 75)
        assert approx(eq_w["x1"], 538.6, 1.0), f"15287 5.7 equação (1) desalinhada: {eq_w}"

        # 4.2.3: ordem pós-textual com arquivo-bibliografia (REFERÊNCIAS -> GLOSSÁRIO -> APÊNDICE A -> ANEXO A)
        pos_post = [full_text.rindex(t) for t in ("REFERÊNCIAS", "GLOSSÁRIO", "APÊNDICE A —", "ANEXO A —")]
        assert pos_post == sorted(pos_post), f"15287 4.2.3 ordem pós-textual incorreta: {pos_post}"
        # 4.2.3.2: glossário em ordem alfabética (ABNT antes de Typst)
        assert full_text.index("ABNT:") < full_text.index("Typst:"), "15287 4.2.3.2 glossário fora de ordem alfabética"

        # 5.2.3: títulos sem indicativo centralizados
        all_lines = [l for p in pdf.pages[3:] for l in lines_on_page(p)]
        for titulo in ("REFERÊNCIAS", "GLOSSÁRIO", "APÊNDICE A — QUESTIONÁRIO DO PROJETO", "ANEXO A — DOCUMENTO DE REFERÊNCIA"):
            tl = next(l for l in all_lines if l["text"] == titulo)
            assert approx((tl["x0"] + tl["x1"]) / 2, 311.8, 1.5), f"15287 5.2.3 '{titulo}' não centralizado: {tl}"

        # 5.4 / 6024 4.2: recursos() sem valores sai como alíneas a), b)
        assert "a) Servidor" in full_text and "b) Licença" in full_text, "15287 5.4: recursos() sem valores deve usar alíneas"

    # 5.3: pagina-inicial par em frente-verso é recusada (anverso de novo volume é sempre ímpar)
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_15287_par_", suffix=".typ", delete=False) as f:
        f.write('#import "/lib.typ": *\n#show: projeto-pesquisa.with(frente-verso: true, pagina-inicial: 22)\n#project-title-page()\n= Intro\nTexto.\n')
        src_par = f.name
    try:
        res_par = subprocess.run(
            ["typst", "compile", "--root", ROOT, src_par, os.path.join(tmpdir, "bad_par.pdf")],
            capture_output=True, text=True,
        )
    finally:
        os.unlink(src_par)
    assert res_par.returncode != 0 and "ímpar" in res_par.stderr, \
        f"15287 5.3: pagina-inicial par em frente-verso deveria falhar:\n{res_par.stderr}"

    print("  [OK] nbr15287_projeto.typ")

def test_nbr10719_relatorio(tmpdir):
    pdf_path = os.path.join(tmpdir, "nbr10719_relatorio.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr10719_relatorio.typ"), pdf_path)

    with pdfplumber.open(pdf_path) as pdf:
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)

        # P1 capa, P2 folha de rosto, P3 verso (ficha), P4 agradecimentos, P5 resumo, P6 sumário: sem número
        for pi in range(6):
            assert header_nums(pdf.pages[pi]) == [], f"10719 5.2 p.{pi+1} pré-textual não deve exibir número"

        # 5.2: verso da folha de rosto (P3) não conta -> rosto=1, agradecimentos=2, resumo=3, sumário=4, intro=5
        h_intro = header_nums(pdf.pages[6])
        assert len(h_intro) == 1 and h_intro[0]["text"] == "5", f"10719 5.2 intro num={h_intro} != ['5']"
        assert approx(h_intro[0]["size"], 10.0, 0.1), f"10719 5.1 paginação size={h_intro[0]['size']} != 10pt"

        # 4.2.1.1.1 f: código de identificação formatado com zeros à esquerda
        assert "UFG-RT-2026-ABNT-007" in full_text, "10719 4.2.1.1.1 f: report-code falhou"
        assert "ISSN 1234-5679" in full_text, "10719 4.1.1.1: ISSN formatado falhou"

        # 4.2.1.3: agradecimentos com vão calibrado em espaço simples (27.6pt)
        agl = lines_on_page(pdf.pages[3])
        assert agl[0]["text"] == "AGRADECIMENTOS" and approx(agl[1]["top"] - agl[0]["top"], 27.6, 0.5), \
            f"10719 agradecimentos vão={agl[1]['top'] - agl[0]['top']:.2f}pt != 27.6pt"

        # 5.1: citações longas, notas, CIP, legendas, notas e fontes todos em 10pt uniforme
        all_lines = [l for p in pdf.pages for l in lines_on_page(p)]
        for tok in ("AUDITORA, Ana.", "Citação direta com mais de três linhas", "Figura 1 —", "Fonte: Elaborado", "Nota: Nota explicativa", "Nota de rodapé do relatório"):
            line = next(l for l in all_lines if tok in l["text"])
            assert approx(line["size"], 10.0, 0.1), f"10719 5.1 '{tok}' size={line['size']} != 10pt"

        # 5.7: equação (1) alinhada à direita
        eq_w = next(w for p in pdf.pages for w in p.extract_words() if w["text"] == "(1)" and w["top"] >= 75)
        assert approx(eq_w["x1"], 538.6, 1.0), f"10719 5.7 equação (1) desalinhada: {eq_w}"

        # 4.2.3: ordem pós-textual (REFERÊNCIAS -> APÊNDICE A -> FORMULÁRIO DE IDENTIFICAÇÃO) e sem ponto duplo
        pos_post = [full_text.rindex(t) for t in ("REFERÊNCIAS", "APÊNDICE A —", "FORMULÁRIO DE IDENTIFICAÇÃO")]
        assert pos_post == sorted(pos_post), f"10719 4.2.3 ordem pós-textual incorreta: {pos_post}"
        assert "aegypti." in (pdf.pages[4].extract_text() or "") and "aegypti.." not in (pdf.pages[4].extract_text() or ""), \
            "10719 resumo: ponto duplo em palavra-chave formatada"
        assert "aegypti." in (pdf.pages[-1].extract_text() or "") and "aegypti.." not in (pdf.pages[-1].extract_text() or ""), \
            "10719 formulário: ponto duplo em palavra-chave formatada"

    # 5.2 em frente-verso: verso da folha de rosto conta como p. 2 -> Introdução (anverso) recebe número ímpar da sua página (sem deslocamento)
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_10719_fv_", suffix=".typ", delete=False) as f:
        f.write(
            '#import "/lib.typ": *\n'
            '#show: relatorio.with(titulo: "Relatório FV", frente-verso: true)\n'
            '#report-cover()\n'
            '#report-title-page()\n'
            '#report-title-page-verso(dados-catalogacao: [CIP.])\n'
            '#resumo-relatorio([Resumo único.], palavras-chave: ("a",))\n'
            '#sumario()\n'
            '= Introdução\n'
            '#lorem(250)\n'
            '#pagebreak()\n'
            'Texto no verso.\n'
            '#pagebreak()\n'
            'Texto no próximo anverso.\n'
        )
        fv_src = f.name
    fv_pdf = os.path.join(tmpdir, "nbr10719_fv.pdf")
    try:
        compile_typ(fv_src, fv_pdf)
    finally:
        os.unlink(fv_src)
    with pdfplumber.open(fv_pdf) as pdf:
        intro_idx = next(
            i for i, p in enumerate(pdf.pages)
            if any("1 INTRODUÇÃO" in l["text"] for l in lines_on_page(p))
            and not any("SUMÁRIO" in l["text"] for l in lines_on_page(p))
        )
        # Capa=P1 (não conta), P2 em branco (não conta -> rosto=P3=1, verso=P4=2, resumo=P5=3, P6=4, sumário=P7=5, P8=6, intro=P9=7)
        h_anv = header_nums(pdf.pages[intro_idx])
        h_ver = header_nums(pdf.pages[intro_idx + 1])
        h_anv2 = header_nums(pdf.pages[intro_idx + 2])
        n_intro = int(h_anv[0]["text"])
        assert n_intro % 2 == 1 and approx(h_anv[0]["x1"], 538.6, 0.6), f"10719 FV intro (anverso) deve ser ímpar à direita: {h_anv}"
        assert int(h_ver[0]["text"]) == n_intro + 1 and approx(cm(h_ver[0]["x0"]), 2.0, 0.05), f"10719 FV verso deve ser par à esquerda: {h_ver}"
        assert int(h_anv2[0]["text"]) == n_intro + 2 and approx(h_anv2[0]["x1"], 538.6, 0.6), f"10719 FV próximo anverso deve ser ímpar à direita: {h_anv2}"

    print("  [OK] nbr10719_relatorio.typ")

def test_nbr6029_livro(tmpdir):
    def footer_nums(page):
        return [w for w in page.extract_words(extra_attrs=["size"]) if w["top"] > page.height - 50 and w["text"].isdigit()]

    def find_page(pdf, token, exclude=None):
        for i, p in enumerate(pdf.pages):
            txt = p.extract_text() or ""
            if token in txt and (exclude is None or exclude not in txt):
                return i
        raise AssertionError(f"6029: página com '{token}' não encontrada")

    # --- 1. MODO ANVERSO ---
    anv_pdf = os.path.join(tmpdir, "nbr6029_anverso.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr6029_livro.typ"), anv_pdf)

    with pdfplumber.open(anv_pdf) as pdf:
        full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
        sum_idx = find_page(pdf, "SUMÁRIO")
        pref_idx = find_page(pdf, "PREFÁCIO", exclude="SUMÁRIO")
        cap1_idx = find_page(pdf, "1 FUNDAMENTOS", exclude="SUMÁRIO")
        cap2_idx = find_page(pdf, "2 DESENVOLVIMENTO", exclude="SUMÁRIO")
        col_idx = find_page(pdf, "Composto em Times New Roman")
        back_idx = find_page(pdf, "Resumo da obra na quarta capa.")

        # 5.1: capa e folhas iniciais até o Sumário (inclusive) sem número nem título corrente
        for pi in range(sum_idx + 1):
            assert footer_nums(pdf.pages[pi]) == [], f"6029 5.1 anverso p.{pi+1} não deve exibir número"
            assert header_nums(pdf.pages[pi]) == [], f"6029 5.3 anverso p.{pi+1} não deve exibir título corrente"

        # 4.2.2.1 + 5.1: Prefácio (após o Sumário) é elemento textual -> entra no sumário e exibe número
        sum_txt = pdf.pages[sum_idx].extract_text() or ""
        assert "PREFÁCIO" in sum_txt, "6029 4.2.2.1: PREFÁCIO (elemento textual) deve constar no sumário"
        for proibido in ("ERRATA", "AGRADECIMENTOS", "LISTA DE ILUSTRAÇÕES", "LISTA DE TABELAS", "LISTA DE ABREVIATURAS", "LISTA DE SÍMBOLOS"):
            assert proibido not in sum_txt, f"6029 / 6027 6.3: elemento pré-textual '{proibido}' não pode constar no sumário"

        # Falsa folha de rosto inicia a contagem em 1 (capa P1 não conta) -> página lógica = idx físico
        f_pref = footer_nums(pdf.pages[pref_idx])
        assert len(f_pref) == 1 and int(f_pref[0]["text"]) == pref_idx, \
            f"6029 5.1 anverso Prefácio num={f_pref} != {pref_idx}"
        assert approx(f_pref[0]["size"], 10.0, 0.1), f"6029 5.1 num size={f_pref[0]['size']} != 10pt"
        # Rodapé centralizado na mancha útil em anverso (left=3cm, right=2cm -> centro = 11.0cm), fora da mancha (>27.7cm)
        x_center_anv = (f_pref[0]["x0"] + f_pref[0]["x1"]) / 2.0
        assert approx(cm(x_center_anv), 11.0, 0.1), f"6029 5.1 anverso centro={cm(x_center_anv):.2f}cm != 11.0cm"
        assert cm(f_pref[0]["top"]) > 27.7, f"6029 5.1 número deve ficar fora da mancha: top={cm(f_pref[0]['top']):.2f}cm"

        # 5.3: título corrente ausente na abertura de capítulo e presente à direita na continuação
        assert header_nums(pdf.pages[cap1_idx]) == [], "6029 5.3 anverso: abertura do capítulo não deve ter título corrente"
        hdr_cont = header_nums(pdf.pages[cap1_idx + 1])
        assert len(hdr_cont) >= 1 and "Fundamentos" in " ".join(w["text"] for w in hdr_cont), \
            f"6029 5.3 anverso: continuação do Cap. 1 deveria ter título corrente: {hdr_cont}"
        assert approx(hdr_cont[-1]["x1"], 538.6, 0.6), f"6029 5.3 anverso título corrente desalinhado à direita: {hdr_cont[-1]}"

        # 4.2.1.3: errata com coluna "Página" (não "Folha")
        err_txt = pdf.pages[find_page(pdf, "ERRATA")].extract_text() or ""
        assert "Página" in err_txt and "Folha" not in err_txt, f"6029 4.2.1.3: errata deve usar 'Página' e não 'Folha':\n{err_txt}"

        # 4.2.3.4 / 4.2.3.5: apêndice e anexo com travessão U+2014 e sem espaço duplo quando letra: none
        for esperado in ("APÊNDICE A — DADOS COMPLEMENTARES", "APÊNDICE — APÊNDICE ÚNICO", "ANEXO A — DOCUMENTO EXTERNO", "ANEXO — ANEXO ÚNICO"):
            assert esperado in full_text, f"6029 4.2.3.4/5: faltando '{esperado}'"
        assert "APÊNDICE A –" not in full_text and "ANEXO A –" not in full_text, "6029 4.2.3.4/5: meia-risca encontrada em apêndice/anexo"
        assert "APÊNDICE  —" not in full_text and "ANEXO  —" not in full_text, "6029 4.2.3.4/5: espaço duplo com letra: none"

        # 5.7: equação (1) alinhada à direita e referência @eq-pit -> (1)
        eq_w = next(w for w in pdf.pages[cap1_idx].extract_words() if w["text"] == "(1)" and w["top"] >= 75)
        assert approx(eq_w["x1"], 538.6, 1.0), f"6029 5.7 equação (1) desalinhada: {eq_w}"
        assert "equação (1)." in (pdf.pages[cap1_idx].extract_text() or ""), "6029 5.7: @eq-pit deveria renderizar '(1)'"

        # 5.6: reiniciar-notas: true reinicia nota de rodapé para 1 no Cap. 2
        cap2_fn = [l for l in lines_on_page(pdf.pages[cap2_idx]) if "Primeira nota do segundo capítulo" in l["text"]]
        assert cap2_fn, "6029 5.6: nota do Cap. 2 não encontrada"
        cap2_fn_num = [
            w for w in pdf.pages[cap2_idx].extract_words(extra_attrs=["size"])
            if abs(w["top"] - cap2_fn[0]["top"]) < 5.0 and w["x1"] <= cap2_fn[0]["x0"] + 1.0
        ]
        assert len(cap2_fn_num) == 1 and cap2_fn_num[0]["text"] == "1", \
            f"6029 5.6: nota do Cap. 2 deveria reiniciar em 1: {cap2_fn_num}"

        # 4.2.3.7 + 5.3: colofão sem título corrente (não herda ÍNDICE)
        assert header_nums(pdf.pages[col_idx]) == [], f"6029 4.2.3.7/5.3: colofão não deve herdar título corrente: {header_nums(pdf.pages[col_idx])}"

        # 4.1.2.3: quarta capa com ISBN, sem número nem título corrente
        assert footer_nums(pdf.pages[back_idx]) == [] and header_nums(pdf.pages[back_idx]) == [], \
            "6029 4.1.2.3: quarta capa não deve ter número nem cabeçalho"
        assert "ISBN 978-65-00000-00-9" in (pdf.pages[back_idx].extract_text() or ""), "6029 4.1.2.3: ISBN ausente na quarta capa"

    # --- 2. MODO FRENTE-VERSO ---
    fv_src_txt = open(os.path.join(TESTS_DIR, "nbr6029_livro.typ")).read().replace(
        "reiniciar-notas: true,",
        "frente-verso: true,\n  reiniciar-notas: true,",
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6029_fv_", suffix=".typ", delete=False) as f:
        f.write(fv_src_txt)
        fv_src = f.name
    fv_pdf = os.path.join(tmpdir, "nbr6029_frente_verso.pdf")
    try:
        compile_typ(fv_src, fv_pdf)
    finally:
        os.unlink(fv_src)

    with pdfplumber.open(fv_pdf) as pdf:
        # Capa em P1 (ímpar), P2 em branco sem moldura, falsa folha de rosto em P3 (ímpar)
        assert (pdf.pages[1].extract_text() or "").strip() == "", "6029 FV: P2 (verso da capa) deve estar em branco"
        assert find_page(pdf, "Série Normas Brasileiras") == 3, "6029 FV: verso da falsa folha de rosto deve ser P4 (par)"
        assert find_page(pdf, "Revisão técnica: João Revisor") == 4, "6029 FV: folha de rosto deve ser P5 (ímpar)"
        assert find_page(pdf, "Todos os direitos reservados.") == 5, "6029 FV: verso da folha de rosto deve ser P6 (par)"

        # Elementos que DEVEM abrir em página física ímpar (1-indexed -> idx 0-indexed par)
        obrigatorios_impar = [
            ("Aos leitores atentos.", None, "4.2.1.4 Dedicatória"),
            ("AGRADECIMENTOS", None, "4.2.1.5 Agradecimentos"),
            ("A clareza é a cortesia do autor.", None, "4.2.1.6 Epígrafe"),
            ("SUMÁRIO", None, "6027 4.1 b Sumário"),
            ("PREFÁCIO", "SUMÁRIO", "4.2.2.1 Prefácio"),
            ("1 FUNDAMENTOS", "SUMÁRIO", "4.2.2.2 Capítulo 1"),
            ("2 DESENVOLVIMENTO", "SUMÁRIO", "4.2.2.2 Capítulo 2"),
            ("POSFÁCIO", "SUMÁRIO", "4.2.3.1 Posfácio"),
            ("GLOSSÁRIO", "SUMÁRIO", "4.2.3.3 Glossário"),
        ]
        for tok, excl, desc in obrigatorios_impar:
            idx = find_page(pdf, tok, exclude=excl)
            assert (idx + 1) % 2 == 1, f"6029 FV {desc} deveria abrir em página ímpar, abriu em P{idx+1}"

        # Quarta capa em página física PAR, precedida pela 3ª capa (ímpar, em branco e sem moldura, 3.6 NOTA / 4.1.2.2)
        back_idx = find_page(pdf, "Resumo da obra na quarta capa.")
        assert (back_idx + 1) % 2 == 0, f"6029 FV quarta capa deveria ser página par, caiu em P{back_idx+1}"
        assert footer_nums(pdf.pages[back_idx]) == [] and header_nums(pdf.pages[back_idx]) == [], \
            "6029 FV quarta capa não deve ter número nem cabeçalho"
        terceira_capa = pdf.pages[back_idx - 1]
        assert back_idx % 2 == 1, f"6029 FV 3ª capa deveria ser ímpar, foi P{back_idx}"
        assert (terceira_capa.extract_text() or "").strip() == "", \
            f"6029 FV 3ª capa (P{back_idx}) deve estar em branco e sem moldura"

        # Todas as páginas em branco sem cabeçalho nem número
        for i, p in enumerate(pdf.pages):
            body_w = [w for w in p.extract_words() if 75 <= w["top"] <= p.height - 50]
            if not body_w:
                assert footer_nums(p) == [] and header_nums(p) == [], \
                    f"6029 FV página em branco P{i+1} não pode ter cabeçalho nem número"

        # Supressão até o Sumário (inclusive)
        sum_idx = find_page(pdf, "SUMÁRIO")
        for pi in range(sum_idx + 1):
            assert footer_nums(pdf.pages[pi]) == [] and header_nums(pdf.pages[pi]) == [], \
                f"6029 FV p.{pi+1} até o Sumário não pode ter número nem cabeçalho"

        # Paridade e alinhamento espelhado no Cap. 1 (3 páginas: anverso ímpar, verso par, anverso ímpar)
        cap1_idx = find_page(pdf, "1 FUNDAMENTOS", exclude="SUMÁRIO")
        f_p1 = footer_nums(pdf.pages[cap1_idx])
        f_p2 = footer_nums(pdf.pages[cap1_idx + 1])
        f_p3 = footer_nums(pdf.pages[cap1_idx + 2])
        n1, n2, n3 = int(f_p1[0]["text"]), int(f_p2[0]["text"]), int(f_p3[0]["text"])
        assert n1 % 2 == 1 and n2 == n1 + 1 and n3 == n1 + 2, \
            f"6029 FV numeração sequencial ímpar/par/ímpar quebrada: {n1}, {n2}, {n3}"
        # Margens espelhadas (inside=3cm, outside=2cm): centro da mancha = 11.0cm (ímpar) e 10.0cm (par)
        assert approx(cm((f_p1[0]["x0"] + f_p1[0]["x1"]) / 2.0), 11.0, 0.1), "6029 FV número ímpar fora do centro (11.0cm)"
        assert approx(cm((f_p2[0]["x0"] + f_p2[0]["x1"]) / 2.0), 10.0, 0.1), "6029 FV número par fora do centro (10.0cm)"
        assert approx(cm((f_p3[0]["x0"] + f_p3[0]["x1"]) / 2.0), 11.0, 0.1), "6029 FV próximo número ímpar fora do centro (11.0cm)"

        # Título corrente espelhado (5.3): ausente na capitular (p1), à esquerda na par (p2, 2.0cm), à direita na ímpar (p3, 19.0cm)
        assert header_nums(pdf.pages[cap1_idx]) == [], "6029 FV 5.3: página capitular não deve ter título corrente"
        h_par = header_nums(pdf.pages[cap1_idx + 1])
        h_imp = header_nums(pdf.pages[cap1_idx + 2])
        assert "Manual" in " ".join(w["text"] for w in h_par) and approx(cm(h_par[0]["x0"]), 2.0, 0.05), \
            f"6029 FV 5.3: título corrente par deve ficar à esquerda (2.0cm): {h_par}"
        assert "Fundamentos" in " ".join(w["text"] for w in h_imp) and approx(h_imp[-1]["x1"], 538.6, 0.6), \
            f"6029 FV 5.3: título corrente ímpar deve ficar à direita (19.0cm): {h_imp}"

        # Colofão sem cabeçalho corrente também em frente-verso (e seu verso P38 em branco antes da 3ª capa P39)
        col_idx = find_page(pdf, "Composto em Times New Roman")
        assert header_nums(pdf.pages[col_idx]) == [], f"6029 FV colofão não deve ter título corrente: {header_nums(pdf.pages[col_idx])}"
        assert (col_idx + 1) % 2 == 1 and back_idx == col_idx + 3, \
            f"6029 FV colofão em ímpar P{col_idx+1} deve ter verso em branco + 3ª capa antes da 4ª capa (back=P{back_idx+1})"

    # --- 3. VALIDAÇÕES NORMATIVAS E EPÍGRAFE LONGA ---
    def _must_fail(code, expected_substr, label):
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6029_neg_", suffix=".typ", delete=False) as f:
            f.write('#import "/lib.typ": *\n' + code)
            src_neg = f.name
        try:
            res = subprocess.run(
                ["typst", "compile", "--root", ROOT, src_neg, os.path.join(tmpdir, f"{label}.pdf")],
                capture_output=True, text=True,
            )
        finally:
            os.unlink(src_neg)
        assert res.returncode != 0 and expected_substr in res.stderr, \
            f"6029 {label}: deveria falhar contendo '{expected_substr}', stderr:\n{res.stderr}"

    # 4.2.1.2.1 e: volume em algarismos romanos deve falhar (qualquer designação); falso positivo "mil" deve passar
    _must_fail('#show: livro.with(titulo: "T", volume: "III")\n#book-title-page()\n', "arábicos", "vol_romano")
    _must_fail('#show: livro.with(titulo: "T", volume: "Tomo IV")\n#book-title-page()\n', "arábicos", "tomo_romano")
    _must_fail('#show: livro.with(titulo: "T", volume: "Tomo IV.")\n#book-title-page()\n', "arábicos", "tomo_romano_ponto")
    _must_fail('#show: livro.with(titulo: "T", volume: "Tomo (IV)")\n#book-title-page()\n', "arábicos", "tomo_romano_paren")
    _must_fail('#show: livro.with(titulo: "T", volume: "Livro II")\n#book-title-page()\n', "arábicos", "livro_romano")
    _must_fail('#show: livro.with(titulo: "T", volume: "Fascículo III")\n#book-title-page()\n', "arábicos", "fasciculo_romano")
    _must_fail('#show: livro.with(titulo: "T", volume: "Volume 2, parte I")\n#book-title-page()\n', "arábicos", "parte_romano")
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6029_mil_", suffix=".typ", delete=False) as f:
        f.write('#import "/lib.typ": *\n#show: livro.with(titulo: "T", volume: "mil")\n#book-title-page()\n')
        mil_src = f.name
    try:
        compile_typ(mil_src, os.path.join(tmpdir, "vol_mil.pdf"))
    finally:
        os.unlink(mil_src)

    # 4.2.1.2.2 f: ficha catalográfica sem bibliotecario (CRB) deve falhar
    _must_fail('#show: livro.with(titulo: "T")\n#book-title-page()\n#book-title-page-verso(ficha-catalografica: [CIP.])\n', "CRB", "ficha_sem_crb")

    # 4.2.1.6 + NBR 10520 7.1.1: epígrafe longa (> 3 linhas) sem aspas, 10pt, espaço simples, com nota de rodapé
    # + 3ª capa quando o miolo termina em página PAR em frente-verso
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6029_ep_", suffix=".typ", delete=False) as f:
        f.write(
            '#import "/lib.typ": *\n'
            '#show: livro.with(titulo: "Teste", frente-verso: true, isbn: "978-65-00000-00-9")\n'
            '#book-cover()\n'
            '#book-title-page()\n'
            '#book-title-page-verso(ano-copyright: 2026, detentor-copyright: "Autor")\n'
            '#book-epigraph(\n'
            '  "Esta epígrafe propositalmente longa ultrapassa facilmente três linhas dentro da meia largura da mancha gráfica do livro para confirmar que as aspas são omitidas, a fonte cai para dez pontos e o espaçamento fica simples conforme a NBR 10520.",\n'
            '  [AUTOR. *Obra de referência*. Brasília: Editora, 2026.],\n'
            ')\n'
            '#book-toc()\n'
            '= Capítulo Único\n'
            'Página ímpar.\n'
            '#pagebreak()\n'
            'Página par final do miolo.\n'
            '#book-back-cover(resumo: [Quarta capa após miolo par.])\n'
        )
        ep_src = f.name
    ep_pdf = os.path.join(tmpdir, "nbr6029_epigrafe_longa.pdf")
    try:
        compile_typ(ep_src, ep_pdf)
    finally:
        os.unlink(ep_src)
    with pdfplumber.open(ep_pdf) as pdf:
        ep_idx = find_page(pdf, "Esta epígrafe propositalmente longa")
        ep_page = pdf.pages[ep_idx]
        ep_txt = ep_page.extract_text() or ""
        assert "\u201c" not in ep_txt and "\u201d" not in ep_txt, f"6029 4.2.1.6: epígrafe longa não pode ter aspas:\n{ep_txt}"
        assert "Obra de referência" in ep_txt, "6029 4.2.1.6: referência da epígrafe deve constar em nota de rodapé"
        ep_lines = [l for l in lines_on_page(ep_page) if l["x0"] > 250 and not l["text"].isdigit()]
        assert len(ep_lines) >= 4, f"6029 4.2.1.6: esperadas >=4 linhas na epígrafe longa, achei {len(ep_lines)}"
        assert all(approx(l["size"], 10.0, 0.1) for l in ep_lines), f"6029 4.2.1.6: epígrafe longa deve ser 10pt: {ep_lines}"
        assert approx(ep_lines[1]["top"] - ep_lines[0]["top"], 11.5, 0.4), \
            f"6029 4.2.1.6: epígrafe longa deve ter espaço simples (11.5pt): {ep_lines[1]['top'] - ep_lines[0]['top']:.2f}pt"

        # Miolo terminou em página par -> 3ª capa (ímpar, em branco) logo antes da 4ª capa (par)
        par_idx = find_page(pdf, "Página par final do miolo.")
        back2_idx = find_page(pdf, "Quarta capa após miolo par.")
        assert (par_idx + 1) % 2 == 0 and back2_idx == par_idx + 2, \
            f"6029 FV miolo par (P{par_idx+1}) deve ter 3ª capa em branco P{par_idx+2} antes da 4ª capa P{back2_idx+1}"
        assert (pdf.pages[par_idx + 1].extract_text() or "").strip() == "", "6029 FV 3ª capa após miolo par deve estar vazia"

    print("  [OK] nbr6029_livro.typ (anverso, frente-verso, 3ª capa, validações e epígrafe longa)")


def test_nbr6021_periodico(tmpdir):
    """Testa ABNT NBR 6021:2015 (publicação periódica): anverso, frente-verso,
    capas sem paginação, folha de rosto/verso, legenda bibliográfica (abreviada,
    compacta, anual, diária, suplemento), sumário bilíngue, validações e exemplo."""
    def find_page(pdf, token):
        for i, p in enumerate(pdf.pages):
            if token in (p.extract_text() or ""):
                return i
        raise AssertionError(f"6021: página com '{token}' não encontrada")

    def hdr_words(page):
        return [w for w in page.extract_words(extra_attrs=["size"]) if w["top"] < 70]

    def ftr_words(page):
        return [w for w in page.extract_words(extra_attrs=["size"]) if w["top"] > 780]

    def ftr_text(page):
        return " ".join(w["text"] for w in ftr_words(page))

    # 1) Anverso completo (com 1ª, 2ª, 3ª e 4ª capas, pagina-inicial: 101)
    anv_pdf = os.path.join(tmpdir, "nbr6021_anverso.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr6021_periodico.typ"), anv_pdf)
    with pdfplumber.open(anv_pdf) as pdf:
        # 1ª capa (P1), 2ª capa (P2), folha de rosto (P3=101), verso (P4=102),
        # sumário PT (P5=103), sumário EN (P6=104), editorial (P7=105),
        # art1 (P8-P9=106-107), art2 (P10-P11=108-109), instruções (P12=110),
        # 3ª capa (P13), 4ª capa (P14) -> 14 páginas físicas
        assert len(pdf.pages) == 14, f"6021 anverso esperadas 14 páginas, obtidas {len(pdf.pages)}"

        # 4.1.1 a: ISSN no canto superior direito da 1ª capa
        p1_words = pdf.pages[0].extract_words(extra_attrs=["size"])
        issn_w = [w for w in p1_words if "2965-0003" in w["text"]]
        assert issn_w and cm(issn_w[0]["x1"]) > 17.5 and cm(issn_w[0]["top"]) < 4.5, \
            f"6021 4.1.1 a: ISSN da 1ª capa deve ficar no canto superior direito: {issn_w}"
        p1_txt = pdf.pages[0].extract_text() or ""
        assert "v. 4" in p1_txt and "n. 2/3" in p1_txt and "maio/agosto 2026" in p1_txt, \
            f"6021 4.1.1 c/d / 5.5.1.1: volume, número e meses por extenso na capa:\n{p1_txt}"
        assert "Instituto Brasileiro de Exemplo" in p1_txt, "6021 4.1.1 e: instituição ausente na capa"

        # 5.6.2: 1ª, 2ª, 3ª e 4ª capas + folha de rosto sem cabeçalho nem rodapé;
        # verso da folha de rosto (P4) sem número no cabeçalho, mas com legenda do fascículo no rodapé (5.7.1)
        for pi in (0, 1, 2, 12, 13):
            assert hdr_words(pdf.pages[pi]) == [], f"6021 5.6.2: P{pi+1} não deve ter número no cabeçalho: {hdr_words(pdf.pages[pi])}"
            assert ftr_words(pdf.pages[pi]) == [], f"6021: P{pi+1} não deve ter legenda no rodapé: {ftr_words(pdf.pages[pi])}"
        assert hdr_words(pdf.pages[3]) == [], f"6021: P4 (verso) não deve ter número no cabeçalho: {hdr_words(pdf.pages[3])}"
        assert "Rev. Bras. Normas, Brasília, v. 4, n. 2/3, p. 101-110, maio/ago. 2026." in ftr_text(pdf.pages[3]), \
            f"6021 5.7.1: verso da folha de rosto (P4) deve exibir legenda do fascículo no rodapé: '{ftr_text(pdf.pages[3])}'"

        # 4.3.1.1 + 5.7.1.1: folha de rosto (P3) com título, subtítulo, ISSN acima da legenda completa (101-110, excluindo capas!)
        p3_txt = pdf.pages[2].extract_text() or ""
        assert "REVISTA BRASILEIRA DE NORMAS" in p3_txt and "Estudos de Documentação" in p3_txt, \
            f"6021 4.3.1.1 a: título e subtítulo na folha de rosto:\n{p3_txt}"
        assert "ISSN 2965-0003" in p3_txt, "6021 4.3.1.1 b: ISSN ausente na folha de rosto"
        assert "Rev. Bras. Normas, Brasília, v. 4, n. 2/3, p. 101-110, maio/ago. 2026." in p3_txt, \
            f"6021 5.7.1.1: legenda completa na folha de rosto incorreta (deve excluir 3ª/4ª capas):\n{p3_txt}"
        p3_words = pdf.pages[2].extract_words()
        y_issn = min(w["top"] for w in p3_words if "2965-0003" in w["text"])
        y_leg = min(w["top"] for w in p3_words if "101-110," in w["text"])
        assert y_issn < y_leg, f"6021 4.3.1.1 b: ISSN (y={y_issn}) deve ficar acima da legenda (y={y_leg})"

        # 4.3.1.2: verso da folha de rosto (P4)
        p4_txt = pdf.pages[3].extract_text() or ""
        for esperado in ("© 2026 Instituto Brasileiro de Exemplo", "reproduzida", "https://exemplo.org/rbn", "quadrimestral", "ISSN 2965-0003"):
            assert esperado in p4_txt, f"6021 4.3.1.2: '{esperado}' ausente no verso da folha de rosto"

        # 4.3.3: sumário PT (P5=103) e sumário EN (P6=104)
        toc_pt = pdf.pages[4].extract_text() or ""
        assert "Primeiro Artigo de Auditoria: um estudo de caso" in toc_pt and "106" in toc_pt, \
            f"6021 4.3.3: sumário PT sem artigo 1 / página 106:\n{toc_pt}"
        assert "Segundo Artigo de Auditoria" in toc_pt and "108" in toc_pt, \
            f"6021 4.3.3: sumário PT sem artigo 2 / página 108:\n{toc_pt}"
        assert "INSTRUÇÕES PARA AUTORES" in toc_pt and "110" in toc_pt, \
            f"6021 4.3.3: sumário PT sem instruções / página 110:\n{toc_pt}"
        assert "INTRODUÇÃO" not in toc_pt, "6021 4.3.3: seções internas dos artigos não devem entrar no sumário"

        toc_en = pdf.pages[5].extract_text() or ""
        assert "CONTENTS" in toc_en and "First Audit Paper: a case study" in toc_en and "Second Audit Paper" in toc_en and "AUTHOR GUIDELINES" in toc_en, \
            f"6021 4.3.3: sumário em língua estrangeira incompleto:\n{toc_en}"

        # 5.6 + 5.7.1.2: paginação sequencial 103..110 e legendas bibliográficas exatas por seção/artigo
        esperado_paginas = {
            4: ("103", "p. 103,"),
            5: ("104", "p. 104,"),
            6: ("105", "p. 105,"),
            7: ("106", "p. 106-107,"),
            8: ("107", "p. 106-107,"),
            9: ("108", "p. 108-109,"),
            10: ("109", "p. 108-109,"),
            11: ("110", "p. 110,"),
        }
        for pi, (num_str, faixa) in esperado_paginas.items():
            hw = hdr_words(pdf.pages[pi])
            assert [w["text"] for w in hw] == [num_str], f"6021 5.6: P{pi+1} deveria exibir página {num_str}, obteve {hw}"
            assert approx(hw[0]["size"], 10.0, 0.1), f"6021: número de página deve ser 10pt: {hw[0]}"
            assert approx(hw[0]["x1"], 538.6, 1.0), f"6021 anverso: número de página deve ficar à direita (19cm): {hw[0]}"
            ft = ftr_text(pdf.pages[pi])
            assert f"Rev. Bras. Normas, Brasília, v. 4, n. 2/3, {faixa} maio/ago. 2026." in ft, \
                f"6021 5.7.1.2: legenda da P{pi+1} incorreta: '{ft}'"

        # Reinício de seção e equação no 2º artigo
        art2_txt = pdf.pages[9].extract_text() or ""
        assert "1 INTRODUÇÃO" in art2_txt and "(1)" in art2_txt, \
            f"6021 4.4: 2º artigo deveria reiniciar seção 1 e equação (1):\n{art2_txt}"

    # 2) Frente-verso (com 1ª + 2ª + 3ª + 4ª capas)
    fv_src_txt = open(os.path.join(TESTS_DIR, "nbr6021_periodico.typ")).read().replace(
        "frente-verso: false,", "frente-verso: true,"
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_fv_", suffix=".typ", delete=False) as f:
        f.write(fv_src_txt)
        fv_src = f.name
    fv_pdf = os.path.join(tmpdir, "nbr6021_frente_verso.pdf")
    try:
        compile_typ(fv_src, fv_pdf)
    finally:
        os.unlink(fv_src)

    with pdfplumber.open(fv_pdf) as pdf:
        # P1=1ª capa (ímpar), P2=2ª capa (par), P3=folha de rosto (ímpar, p. 101), P4=verso (par, p. 102)
        fr_idx = find_page(pdf, "p. 101-110,")
        assert fr_idx == 2, f"6021 FV: folha de rosto deveria ser P3 (ímpar) com p. 101-110, caiu em P{fr_idx+1}"
        # P5 (ímpar)=103 alinhado à direita (19cm); P6 (par)=104 alinhado à esquerda (2cm)
        h_imp = hdr_words(pdf.pages[4])
        h_par = hdr_words(pdf.pages[5])
        assert [w["text"] for w in h_imp] == ["103"] and approx(h_imp[0]["x1"], 538.6, 1.0), \
            f"6021 FV: ímpar P5 deveria ter 103 à direita (19cm): {h_imp}"
        assert [w["text"] for w in h_par] == ["104"] and approx(h_par[0]["x0"], 56.7, 1.0), \
            f"6021 FV: par P6 deveria ter 104 à esquerda (2cm): {h_par}"
        # 3ª capa em ímpar, 4ª capa em par, sem moldura
        c3_idx = find_page(pdf, "OBJETIVOS DA PUBLICAÇÃO")
        c4_idx = find_page(pdf, "LANÇAMENTOS DA EDITORA")
        assert (c3_idx + 1) % 2 == 1, f"6021 FV: 3ª capa deve ser ímpar, caiu em P{c3_idx+1}"
        assert (c4_idx + 1) % 2 == 0, f"6021 FV: 4ª capa deve ser par, caiu em P{c4_idx+1}"
        assert hdr_words(pdf.pages[c3_idx]) == [] and ftr_words(pdf.pages[c3_idx]) == [], "6021 FV: 3ª capa sem moldura"
        assert hdr_words(pdf.pages[c4_idx]) == [] and ftr_words(pdf.pages[c4_idx]) == [], "6021 FV: 4ª capa sem moldura"

    # 3) Frente-verso SEM 2ª capa + periódico anual + formato compacto + data diária + suplemento
    var_src_txt = (
        '#import "/lib.typ": *\n'
        '#show: periodical.with(\n'
        '  titulo: "Annual Review of Chemistry",\n'
        '  titulo-abreviado: "Annu. Rep. Med. Chem.",\n'
        '  issn: "0317-8471",\n'
        '  volume: 48,\n'
        '  ano: 2013,\n'
        '  local: "New York",\n'
        '  suplemento: "Supl. 1",\n'
        '  frente-verso: true,\n'
        ')\n'
        '#periodical-cover()\n'
        '#periodical-title-page()\n'
        '#periodical-article(titulo: "Artigo Anual", autores: ((name: "A. Autor"),))[\n'
        '  = Seção\n'
        '  #bibliographic-legend(titulo-abreviado: "Rev. Flor", local: "Rio de Janeiro", volume: 5, numero: "1/6", paginas: "9-18", dia: 16, mes-inicio: 9, ano: 2014, formato: "compacto")\n'
        '  #parbreak()\n'
        '  #bibliographic-legend(titulo-abreviado: "Rev. Flor", local: "Rio de Janeiro", volume: 4, numero: 2, suplemento: "Supl. 1", paginas: "1-4", ano: 2026, formato: "compacto")\n'
        ']\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_var_", suffix=".typ", delete=False) as f:
        f.write(var_src_txt)
        var_src = f.name
    var_pdf = os.path.join(tmpdir, "nbr6021_variantes.pdf")
    try:
        compile_typ(var_src, var_pdf)
    finally:
        os.unlink(var_src)

    with pdfplumber.open(var_pdf) as pdf:
        # P1=capa, P2=verso em branco sem moldura, P3=folha de rosto (p. 1-2), P4=artigo (p. 2)
        assert (pdf.pages[1].extract_text() or "").strip() == "", "6021 FV sem 2ª capa: P2 deve ficar em branco"
        assert hdr_words(pdf.pages[1]) == [] and ftr_words(pdf.pages[1]) == [], "6021 FV P2 em branco sem moldura"
        p1_txt = pdf.pages[0].extract_text() or ""
        assert "Supl. 1" in p1_txt and "v. 48" in p1_txt and "n." not in p1_txt, \
            f"6021 5.4 / anual: capa anual com suplemento sem 'n.':\n{p1_txt}"
        p3_txt = pdf.pages[2].extract_text() or ""
        assert "Annu. Rep. Med. Chem., New York, v. 48, Supl. 1, p. 1-2, 2013." in p3_txt, \
            f"6021 5.4 / 5.7.2.5 e: legenda anual com suplemento na folha de rosto:\n{p3_txt}"
        p4_txt = pdf.pages[3].extract_text() or ""
        assert "Rev. Flor, Rio de Janeiro, 5(1/6):9-18, 16 set. 2014." in p4_txt, \
            f"6021 5.7.2.3 b / 5.7.2.4: legenda compacta com data diária:\n{p4_txt}"
        assert "Rev. Flor, Rio de Janeiro, 4(2), Supl. 1:1-4, 2026." in p4_txt, \
            f"6021 5.7.2.3 b: legenda compacta com suplemento deve manter dois-pontos:\n{p4_txt}"

    # 3b) Frente-verso SEM 3ª capa com miolo terminando em ÍMPAR (P5) e em PAR (P6)
    fv_impar_txt = (
        '#import "/lib.typ": *\n'
        '#show: periodical.with(titulo: "Revista FV", issn: "0317-8471", volume: 1, numero: 1, ano: 2026, local: "Brasília", frente-verso: true)\n'
        '#periodical-cover()\n'
        '#periodical-title-page()\n'
        '#periodical-title-page-verso(ano-copyright: 2026, detentor-copyright: "Editora")\n'
        '#periodical-article(titulo: "Artigo Único", autores: ((name: "A. Autor"),))[\n'
        '  = Seção\n'
        '  Última página do miolo em ímpar.\n'
        ']\n'
        '#periodical-back-cover[Quarta capa após miolo ímpar.]\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_fvi_", suffix=".typ", delete=False) as f:
        f.write(fv_impar_txt)
        fvi_src = f.name
    fvi_pdf = os.path.join(tmpdir, "nbr6021_fv_sem_c3_impar.pdf")
    try:
        compile_typ(fvi_src, fvi_pdf)
    finally:
        os.unlink(fvi_src)
    with pdfplumber.open(fvi_pdf) as pdf:
        # P1=capa, P2=branco, P3=rosto (1-3), P4=verso (2), P5=artigo (3, ímpar),
        # P6=verso em branco do miolo, P7=3ª capa vazia, P8=4ª capa (par)
        art_idx = find_page(pdf, "Última página do miolo em ímpar.")
        c4_idx = find_page(pdf, "Quarta capa após miolo ímpar.")
        assert (art_idx + 1) % 2 == 1, f"6021 FV: miolo deveria terminar em ímpar, caiu em P{art_idx+1}"
        assert c4_idx == art_idx + 3 and (c4_idx + 1) % 2 == 0, \
            f"6021 FV 3.1/4.1: 4ª capa após miolo ímpar (P{art_idx+1}) deve ter verso em branco + 3ª capa vazia (c4=P{c4_idx+1})"
        for br in (art_idx + 1, art_idx + 2):
            assert (pdf.pages[br].extract_text() or "").strip() == "", f"6021 FV: P{br+1} deve ficar vazia"
            assert hdr_words(pdf.pages[br]) == [] and ftr_words(pdf.pages[br]) == [], f"6021 FV: P{br+1} sem moldura"
        assert "p. 1-3," in (pdf.pages[2].extract_text() or ""), \
            f"6021 FV: legenda da folha de rosto deve contar só até o miolo (1-3):\n{pdf.pages[2].extract_text()}"

    fv_par_txt = fv_impar_txt.replace(
        "Última página do miolo em ímpar.",
        "Página 1 do artigo.\n#pagebreak()\nÚltima página do miolo em par."
    ).replace("Quarta capa após miolo ímpar.", "Quarta capa após miolo par.")
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_fvp_", suffix=".typ", delete=False) as f:
        f.write(fv_par_txt)
        fvp_src = f.name
    fvp_pdf = os.path.join(tmpdir, "nbr6021_fv_sem_c3_par.pdf")
    try:
        compile_typ(fvp_src, fvp_pdf)
    finally:
        os.unlink(fvp_src)
    with pdfplumber.open(fvp_pdf) as pdf:
        art_idx = find_page(pdf, "Última página do miolo em par.")
        c4_idx = find_page(pdf, "Quarta capa após miolo par.")
        assert (art_idx + 1) % 2 == 0, f"6021 FV: miolo deveria terminar em par, caiu em P{art_idx+1}"
        assert c4_idx == art_idx + 2 and (c4_idx + 1) % 2 == 0, \
            f"6021 FV 3.1/4.1: 4ª capa após miolo par (P{art_idx+1}) deve ter 3ª capa vazia P{art_idx+2} (c4=P{c4_idx+1})"
        assert (pdf.pages[art_idx + 1].extract_text() or "").strip() == "", "6021 FV: 3ª capa vazia deve ficar em branco"
        assert hdr_words(pdf.pages[art_idx + 1]) == [] and ftr_words(pdf.pages[art_idx + 1]) == [], "6021 FV: 3ª capa vazia sem moldura"

    # 3c) Instruções para autores dentro da 3ª capa (4.5.2, 5.6.2) em anverso e frente-verso
    #     + `periodical-title-page(paginas: "1-200")` refletido no verso (5.7.1.1)
    for modo, fv_flag in (("anverso", "false"), ("frente_verso", "true")):
        c3_src_txt = (
            '#import "/lib.typ": *\n'
            f'#show: periodical.with(titulo: "Revista C3", issn: "0317-8471", volume: 1, numero: 1, ano: 2026, local: "Brasília", frente-verso: {fv_flag})\n'
            '#periodical-cover()\n'
            '#periodical-title-page()\n'
            '#periodical-title-page-verso(ano-copyright: 2026, detentor-copyright: "Editora")\n'
            '#periodical-toc()\n'
            '#editorial[Apresentação.]\n'
            '#periodical-article(titulo: "Artigo Final", autores: ((name: "A. Autor"),))[\n'
            '  = Seção\n'
            '  Conteúdo do artigo final.\n'
            ']\n'
            '#periodical-third-cover[#author-guidelines[Normas na terceira capa.]]\n'
        )
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix=f"_tmp_6021_c3_{modo}_", suffix=".typ", delete=False) as f:
            f.write(c3_src_txt)
            c3_src = f.name
        c3_pdf = os.path.join(tmpdir, f"nbr6021_c3_{modo}.pdf")
        try:
            compile_typ(c3_src, c3_pdf)
        finally:
            os.unlink(c3_src)
        with pdfplumber.open(c3_pdf) as pdf:
            toc_idx = find_page(pdf, "SUMÁRIO")
            art_idx = find_page(pdf, "Conteúdo do artigo final.")
            c3_idx = find_page(pdf, "Normas na terceira capa.")
            toc_txt = pdf.pages[toc_idx].extract_text() or ""
            assert "INSTRUÇÕES PARA AUTORES" in toc_txt and "3ª capa" in toc_txt, \
                f"6021 5.6.2 ({modo}): sumário deve indicar '3ª capa' em vez de número de página:\n{toc_txt}"
            assert "p. 5," in ftr_text(pdf.pages[art_idx]) and "p. 5-6," not in ftr_text(pdf.pages[art_idx]), \
                f"6021 5.7.1.2 e ({modo}): legenda do último artigo não deve incluir página em branco/capa: '{ftr_text(pdf.pages[art_idx])}'"
            assert hdr_words(pdf.pages[c3_idx]) == [] and ftr_words(pdf.pages[c3_idx]) == [], \
                f"6021 5.6.2 ({modo}): 3ª capa com instruções não deve ter número nem legenda"

    # paginas explícito na folha de rosto propagado ao rodapé do verso (5.7.1.1)
    pg_src_txt = (
        '#import "/lib.typ": *\n'
        '#show: periodical.with(titulo: "Revista PG", issn: "0317-8471", volume: 1, numero: 1, ano: 2026, local: "Brasília")\n'
        '#periodical-cover()\n'
        '#periodical-title-page(paginas: "1-200")\n'
        '#periodical-title-page-verso(ano-copyright: 2026, detentor-copyright: "Editora")\n'
        '#periodical-article(titulo: "Artigo")[Texto.]\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_pg_", suffix=".typ", delete=False) as f:
        f.write(pg_src_txt)
        pg_src = f.name
    pg_pdf = os.path.join(tmpdir, "nbr6021_paginas_explicito.pdf")
    try:
        compile_typ(pg_src, pg_pdf)
    finally:
        os.unlink(pg_src)
    with pdfplumber.open(pg_pdf) as pdf:
        assert "p. 1-200," in (pdf.pages[1].extract_text() or ""), "6021 5.7.1.1: folha de rosto deve exibir p. 1-200"
        assert "p. 1-200," in ftr_text(pdf.pages[2]), \
            f"6021 5.7.1.1: verso da folha de rosto deve reutilizar paginas explícito (1-200): '{ftr_text(pdf.pages[2])}'"

    # 3d) Sumários estrangeiros (4.3.3) com título por idioma e rótulo da 3ª capa por idioma;
    #     instruções empurradas por conteúdo anterior na 3ª capa continuam na capa (5.6.2)
    for modo, fv_flag in (("anverso", "false"), ("frente_verso", "true")):
        id_src_txt = (
            '#import "/lib.typ": *\n'
            f'#show: periodical.with(titulo: "Revista ID", issn: "0317-8471", volume: 1, numero: 1, ano: 2026, local: "Brasília", frente-verso: {fv_flag})\n'
            '#periodical-cover()\n'
            '#periodical-title-page()\n'
            '#periodical-toc()\n'
            '#periodical-toc(titulo: "CONTENTS", idioma: "en")\n'
            '#periodical-toc(titulo: "SUMARIO", idioma: "es")\n'
            '#periodical-toc(titulo: "SOMMAIRE", idioma: "fr")\n'
            '#periodical-article(titulo: "Artigo traduzido", titulo-en: "Translated paper", titulos: (es: "Artículo traducido"))[Texto um.]\n'
            '#periodical-article(titulo: "Artigo só em português", titulo-en: "Portuguese only")[Texto dois.]\n'
            '#periodical-third-cover[*OBJETIVOS* Divulgar pesquisas. #author-guidelines[Normas na capa.]]\n'
            '#periodical-back-cover[Quarta.]\n'
        )
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix=f"_tmp_6021_idiomas_{modo}_", suffix=".typ", delete=False) as f:
            f.write(id_src_txt)
            id_src = f.name
        id_pdf = os.path.join(tmpdir, f"nbr6021_idiomas_{modo}.pdf")
        try:
            compile_typ(id_src, id_pdf)
        finally:
            os.unlink(id_src)
        with pdfplumber.open(id_pdf) as pdf:
            def _toc(token):
                return pdf.pages[find_page(pdf, token)].extract_text() or ""
            pt, en, es, fr = _toc("SUMÁRIO"), _toc("CONTENTS"), _toc("SUMARIO"), _toc("SOMMAIRE")
            assert "3ª capa" in pt and "INSTRUÇÕES PARA AUTORES" in pt, f"6021 ({modo}) sumário pt:\n{pt}"
            assert "3rd cover" in en and "AUTHOR GUIDELINES" in en and "Translated paper" in en, f"6021 ({modo}) sumário en:\n{en}"
            assert "3.ª de cubierta" in es and "INSTRUCCIONES PARA LOS AUTORES" in es, f"6021 ({modo}) sumário es:\n{es}"
            assert "Artículo traducido" in es and "Artigo só em português" in es and "Portuguese only" not in es, \
                f"6021 ({modo}) sumário es: título por idioma, senão o original (não o inglês):\n{es}"
            assert "3e de couverture" in fr and "INSTRUCTIONS AUX AUTEURS" in fr, f"6021 ({modo}) sumário fr:\n{fr}"
            c3_idx = find_page(pdf, "Normas na capa.")
            assert "OBJETIVOS" in (pdf.pages[c3_idx].extract_text() or ""), \
                f"6021 4.5.2 ({modo}): instruções dentro da 3ª capa devem seguir na própria capa, sem quebra de página"
            for i in range(c3_idx, len(pdf.pages)):
                assert hdr_words(pdf.pages[i]) == [] and ftr_text(pdf.pages[i]) == "", \
                    f"6021 5.6.2 ({modo}): P{i+1} (3ª capa em diante) não deve ter número nem legenda"

    # 4) Validações negativas (ISSN inválido e volume/número em romanos)
    def _must_fail(body, expected_substr, label):
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6021_neg_", suffix=".typ", delete=False) as f:
            f.write('#import "/lib.typ": *\n' + body)
            src = f.name
        try:
            res = subprocess.run(["typst", "compile", "--root", ROOT, src, os.path.join(tmpdir, f"{label}.pdf")],
                                 capture_output=True, text=True)
        finally:
            os.unlink(src)
        assert res.returncode != 0 and expected_substr in res.stderr, \
            f"6021 {label}: deveria falhar contendo '{expected_substr}', stderr:\n{res.stderr}"

    _must_fail('#show: periodical.with(titulo: "T", issn: "0317-8472")\n#periodical-cover()\n', "ISSN", "issn_invalido")
    _must_fail('#show: periodical.with(titulo: "T", volume: "IV")\n#periodical-cover()\n', "arábicos", "vol_romano")
    _must_fail('#show: periodical.with(titulo: "T", numero: "II")\n#periodical-cover()\n', "arábicos", "num_romano")
    # 4.3.3: sumário em língua estrangeira antes do sumário em português
    _must_fail(
        '#show: periodical.with(titulo: "T", volume: 1, numero: 1)\n'
        '#periodical-toc(titulo: "CONTENTS", idioma: "en")\n'
        '#periodical-toc()\n',
        "língua estrangeira", "toc_en_antes_pt"
    )
    # 4.5.2: instruções para autores na 4ª capa
    _must_fail(
        '#show: periodical.with(titulo: "T", volume: 1, numero: 1)\n'
        '#periodical-article(titulo: "A")[Texto.]\n'
        '#periodical-back-cover[#author-guidelines[Normas.]]\n',
        "quarta capa", "instrucoes_4a_capa"
    )
    # 4.3.4: editorial depois de artigo
    _must_fail(
        '#show: periodical.with(titulo: "T", volume: 1, numero: 1)\n'
        '#periodical-article(titulo: "A")[Texto.]\n'
        '#editorial[Texto.]\n',
        "preceder", "editorial_depois_artigo"
    )
    # 4.5.2: instruções para autores fora do fim (seguidas de artigo)
    _must_fail(
        '#show: periodical.with(titulo: "T", volume: 1, numero: 1)\n'
        '#author-guidelines[Normas.]\n'
        '#periodical-article(titulo: "A")[Texto.]\n',
        "última página", "instrucoes_fora_do_fim"
    )

    # 5) Validação de examples/periodico-exemplo.typ com pdfplumber
    ex_pdf = os.path.join(tmpdir, "periodico_exemplo.pdf")
    compile_typ(os.path.join(ROOT, "examples", "periodico-exemplo.typ"), ex_pdf)
    with pdfplumber.open(ex_pdf) as pdf:
        assert len(pdf.pages) == 17, f"periodico-exemplo.typ esperadas 17 páginas, obtidas {len(pdf.pages)}"
        assert "p. 181-196," in (pdf.pages[1].extract_text() or ""), "periodico-exemplo: folha de rosto deve exibir p. 181-196"
        assert "p. 185-187," in ftr_text(pdf.pages[5]), f"periodico-exemplo: artigo 1 deveria ter p. 185-187: {ftr_text(pdf.pages[5])}"
        assert "p. 188-191," in ftr_text(pdf.pages[8]), f"periodico-exemplo: artigo 2 deveria ter p. 188-191: {ftr_text(pdf.pages[8])}"
        assert "p. 192-195," in ftr_text(pdf.pages[12]), f"periodico-exemplo: artigo 3 deveria ter p. 192-195: {ftr_text(pdf.pages[12])}"
        assert "p. 196," in ftr_text(pdf.pages[16]), f"periodico-exemplo: instruções deveria ter p. 196: {ftr_text(pdf.pages[16])}"

    print("  [OK] nbr6021_periodico.typ (anverso, frente-verso, capas, legendas, variantes e periodico-exemplo)")


def test_nbr15437_poster(tmpdir):
    """Testa ABNT NBR 15437:2006 (pôsteres técnicos e científicos): dimensões,
    estrutura obrigatória/opcional, resumo <= 100 palavras (NBR 6028), legibilidade
    a 1 m, variantes (A0, 60x90, eletrônico 16:9), validações e poster-exemplo."""
    def check_legibility(page, label):
        words = page.extract_words(extra_attrs=["size"])
        # Ignora sobrescritos curtos de afiliação ("1", "2"); todo texto >= 19.5pt (piso 20pt)
        non_sup = [w for w in words if not (w["text"].isdigit() and len(w["text"]) == 1 and w["size"] < 16.0)]
        min_w = min(non_sup, key=lambda w: w["size"])
        assert min_w["size"] >= 19.5, f"15437 5.3 ({label}): texto abaixo do piso de legibilidade (20pt): {min_w}"

    # 1) Fixture completa (90 x 120 cm)
    p_pdf = os.path.join(tmpdir, "nbr15437_poster.pdf")
    compile_typ(os.path.join(TESTS_DIR, "nbr15437_poster.typ"), p_pdf)
    with pdfplumber.open(p_pdf) as pdf:
        assert len(pdf.pages) == 1, f"15437: pôster deve caber em 1 página, obteve {len(pdf.pages)}"
        p = pdf.pages[0]
        assert approx(cm(p.width), 90.0, 0.1) and approx(cm(p.height), 120.0, 0.1), \
            f"15437 5.2: dimensões esperadas 90x120cm, obtidas {cm(p.width):.2f}x{cm(p.height):.2f}cm"
        check_legibility(p, "fixture")

        txt = p.extract_text() or ""
        words = p.extract_words(extra_attrs=["size"])
        # 4.1 + 4.2 + 4.3: título no topo, subtítulo abaixo, autores abaixo do título
        y_tit = min(w["top"] for w in words if "NORMALIZAÇÃO" in w["text"])
        y_aut = min(w["top"] for w in words if w["text"] == "Ana")
        assert y_tit < y_aut, f"15437 4.1/4.3: título (y={y_tit}) deve ficar acima dos autores (y={y_aut})"
        tit_w = [w for w in words if "NORMALIZAÇÃO" in w["text"]][0]
        assert approx(tit_w["size"], 72.0, 0.2), f"15437 4.1: título deveria estar em 72pt, obteve {tit_w['size']}"
        assert "CIENTÍFICOS:" in txt and "estudo conforme a ABNT NBR 15437" in txt, "15437 4.2: título: subtítulo"
        assert "Orientadores: Prof. Dr. Carlos Souza, Profa. Dra. Helena Martins" in txt, \
            f"15437 4.3 Nota: múltiplos orientadores ausentes:\n{txt}"
        assert "Brasília, DF, Brasil — Outubro de 2026" in txt, "15437 4.4: local e data ausentes"
        assert "Palavras-chave: pôster científico; normalização; ABNT NBR 15437." in txt, \
            "15437 4.5: palavras-chave formatadas incorretamente"
        assert "Tabela 1 – Avaliação de conformidade" in txt and "Fonte: Elaborado pelos autores (2026)" in txt, \
            "15437 4.6: tabela com legenda no topo e Fonte embaixo"
        assert "REFERÊNCIAS" in txt and "ABNT NBR 15437" in txt, "15437 4.7: referências ausentes"

        # 4.7 + NBR 6023 6.3: referências com espaço simples (~23pt em 20pt) e linha em branco entre elas (~46pt)
        ref_words = [w for w in words if w["text"] in ("ASSOCIAÇÃO", "técnicos", "INSTITUTO")]
        # Linha 1 da ref 1 ("ASSOCIAÇÃO"), linha 2 da ref 1 ("técnicos" ou próxima linha na mesma coluna), linha 1 da ref 2 ("INSTITUTO")
        x_ref = min(w["x0"] for w in words if w["text"] == "ASSOCIAÇÃO")
        y_ref_start = min(w["top"] for w in words if w["text"] == "ASSOCIAÇÃO")
        y_ref2_start = min(w["top"] for w in words if w["text"] == "INSTITUTO" and w["top"] > y_ref_start)
        # Só a coluna das referências (x0 >= margem da coluna) e linhas agrupadas pela
        # linha de base: palavras da coluna vizinha ou em negrito (topo diferente) não
        # podem virar "linhas" (a métrica da fonte muda entre ambientes)
        ref_w = [w for w in words if w["x0"] >= x_ref - 1 and y_ref_start - 1 <= w["top"] < y_ref2_start - 1]
        ref1_lines = []
        for b in sorted(w["bottom"] for w in ref_w):
            if not ref1_lines or b - ref1_lines[-1] > 3:
                ref1_lines.append(b)
        y_ref2_base = min(w["bottom"] for w in words if w["text"] == "INSTITUTO" and w["top"] > y_ref_start)
        assert len(ref1_lines) >= 2, f"15437 4.7: esperadas >=2 linhas na 1ª referência: {ref1_lines}"
        passo_intra = ref1_lines[1] - ref1_lines[0]
        passo_inter = y_ref2_base - ref1_lines[-1]
        assert approx(passo_intra, 23.0, 1.5), f"15437 4.7 / 6023 6.3: passo intra-referência esperado ~23pt (20pt simples), obtido {passo_intra:.2f}pt"
        assert approx(passo_inter, 46.0, 2.0), f"15437 4.7 / 6023 6.3: passo entre referências esperado ~46pt (1 linha em branco), obtido {passo_inter:.2f}pt"

    # 2) Variantes: A0, A1/mínimo 5.2, eletrônico 16:9 com corpo 12pt + tamanho-minimo 10pt (5.1/5.3),
    #    título em content terminado em "?" (4.2), resumo com 80 palavras + 40 travessões (4.5), conteúdo visual (4.6)
    resumo_travessoes = " ".join(["termo —"] * 40 + ["termo"] * 40) + "."
    variantes = [
        ("a0", 84.1, 118.9, True, '#show: poster-a0.with(titulo: [Pôster *A0*?], subtitulo: "subtítulo sem dois-pontos", autores: "Instituto de Exemplo")\n= Seção\nConteúdo.'),
        ("a1", 60.0, 90.0, True, f'#show: poster-a1.with(titulo: "Pôster Mínimo", autores: "Autor Único", texto-resumo: [{resumo_travessoes}], palavras-chave: ("a",))\n#rect(width: 10cm, height: 5cm)'),
        ("eletronico", 33.867, 19.05, False, '#show: poster.with(titulo: "Pôster Eletrônico", autores: "Entidade Científica", texto-resumo: [Resumo conciso para tela eletrônica em 16:9.], palavras-chave: ("eletrônico", "pôster"), largura: 33.867cm, altura: 19.05cm, tamanho-titulo: 20pt, tamanho-corpo: 12pt, tamanho-minimo: 9pt, num-colunas: 2)\n= Introdução\nConteúdo em tela 16:9 que cabe na página 1.\n= Conclusão\nSegundo bloco de conteúdo.'),
    ]
    for nome, w_cm, h_cm, check_20pt, code in variantes:
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix=f"_tmp_15437_{nome}_", suffix=".typ", delete=False) as f:
            f.write('#import "/lib.typ": *\n' + code + "\n")
            src = f.name
        out_pdf = os.path.join(tmpdir, f"nbr15437_{nome}.pdf")
        try:
            compile_typ(src, out_pdf)
        finally:
            os.unlink(src)
        with pdfplumber.open(out_pdf) as pdf:
            assert len(pdf.pages) == 1, f"15437 ({nome}): esperado 1 página, obteve {len(pdf.pages)}"
            p = pdf.pages[0]
            assert approx(cm(p.width), w_cm, 0.1) and approx(cm(p.height), h_cm, 0.1), \
                f"15437 ({nome}): dimensões {cm(p.width):.2f}x{cm(p.height):.2f}cm != {w_cm}x{h_cm}cm"
            if check_20pt:
                check_legibility(p, nome)
            if nome == "a0":
                txt = p.extract_text() or ""
                assert "A0?" in txt and "A0?:" not in txt, f"15437 4.2: não duplicar ':' após '?' em content:\n{txt}"

    # 2b) Pôster curto (1 seção + referências em 3 colunas equilibradas): título REFERÊNCIAS
    #     deve permanecer na mesma coluna e acima da primeira entrada (sticky: true)
    curto_txt = (
        '#import "/lib.typ": *\n'
        '#show: poster.with(titulo: "Pôster Curto", autores: "Autor Único", num-colunas: 3)\n'
        '#poster-section(titulo: "Introdução")[Texto breve da seção introdutória do pôster curto.]\n'
        '#poster-references(([SILVA, A. *Obra de teste*. Brasília: Editora, 2026.], [COSTA, B. *Outra obra*. Recife: UFPE, 2025.]))\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_15437_curto_", suffix=".typ", delete=False) as f:
        f.write(curto_txt)
        curto_src = f.name
    curto_pdf = os.path.join(tmpdir, "nbr15437_curto.pdf")
    try:
        compile_typ(curto_src, curto_pdf)
    finally:
        os.unlink(curto_src)
    with pdfplumber.open(curto_pdf) as pdf:
        assert len(pdf.pages) == 1, f"15437 curto: esperado 1 página, obteve {len(pdf.pages)}"
        w_curto = pdf.pages[0].extract_words()
        w_tit = [w for w in w_curto if w["text"] == "REFERÊNCIAS"][0]
        w_ent = [w for w in w_curto if w["text"] == "SILVA,"][0]
        assert abs(w_tit["x0"] - w_ent["x0"]) < 10.0 and w_tit["top"] < w_ent["top"], \
            f"15437 4.7: título REFERÊNCIAS (x={w_tit['x0']:.1f}, y={w_tit['top']:.1f}) separou-se da 1ª entrada (x={w_ent['x0']:.1f}, y={w_ent['top']:.1f})"

    # 3) Validações negativas
    def _must_fail(body, expected_substr, label):
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_15437_neg_", suffix=".typ", delete=False) as f:
            f.write('#import "/lib.typ": *\n' + body)
            src = f.name
        try:
            res = subprocess.run(["typst", "compile", "--root", ROOT, src, os.path.join(tmpdir, f"{label}.pdf")],
                                 capture_output=True, text=True)
        finally:
            os.unlink(src)
        assert res.returncode != 0 and expected_substr in res.stderr, \
            f"15437 {label}: deveria falhar contendo '{expected_substr}', stderr:\n{res.stderr}"

    _must_fail('#show: poster.with(titulo: "", autores: "A")\nTexto.\n', "título", "sem_titulo")
    _must_fail('#show: poster.with(titulo: "   ", autores: "A")\nTexto.\n', "título", "titulo_espacos")
    _must_fail('#show: poster.with(titulo: "T", autores: ())\nTexto.\n', "autor", "sem_autor")
    _must_fail('#show: poster.with(titulo: "T", autores: ("",))\nTexto.\n', "nome não vazio", "autor_vazio_str")
    _must_fail('#show: poster.with(titulo: "T", autores: ((name: "  "),))\nTexto.\n', "nome não vazio", "autor_vazio_dict")
    _must_fail('#show: poster.with(titulo: "T", autores: "A")\n', "conteúdo", "conteudo_vazio")
    _must_fail('#show: poster.with(titulo: "T", autores: "A")\n#v(1cm)\n\\\n', "conteúdo", "conteudo_so_espaco")
    _must_fail('#show: poster.with(titulo: "T", autores: "A", texto-resumo: [P1.\n\nP2.], palavras-chave: ("a",))\nTexto.\n', "parágrafo", "resumo_2_par")
    resumo_101 = " ".join(["palavra"] * 101) + "."
    _must_fail(f'#show: poster.with(titulo: "T", autores: "A", texto-resumo: [{resumo_101}], palavras-chave: ("a",))\nTexto.\n', "100 palavras", "resumo_101_palavras")
    resumo_negrito_102 = " ".join(["*palavra* texto"] * 51) + "."
    _must_fail(f'#show: poster.with(titulo: "T", autores: "A", texto-resumo: [{resumo_negrito_102}], palavras-chave: ("a",))\nTexto.\n', "100 palavras", "resumo_negrito_102")
    _must_fail('#show: poster.with(titulo: "T", autores: "A", texto-resumo: [Resumo curto.])\nTexto.\n', "palavras-chave", "resumo_sem_kw")

    # 4) Validação de examples/poster-exemplo.typ com pdfplumber
    ex_pdf = os.path.join(tmpdir, "poster_exemplo.pdf")
    compile_typ(os.path.join(ROOT, "examples", "poster-exemplo.typ"), ex_pdf)
    with pdfplumber.open(ex_pdf) as pdf:
        assert len(pdf.pages) == 1, f"poster-exemplo.typ deve caber em 1 página, obteve {len(pdf.pages)}"
        p = pdf.pages[0]
        assert approx(cm(p.width), 90.0, 0.1) and approx(cm(p.height), 120.0, 0.1), "poster-exemplo: 90x120cm"
        check_legibility(p, "poster-exemplo")
        txt = p.extract_text() or ""
        assert "ANÁLISE DE SENTIMENTOS EM REDES SOCIAIS:" in txt and "Palavras-chave:" in txt and "REFERÊNCIAS" in txt, \
            "poster-exemplo: elementos essenciais ausentes"

    print("  [OK] nbr15437_poster.typ (dimensões, estrutura, resumo <=100p, legibilidade, variantes e poster-exemplo)")


def test_normas_auxiliares(tmpdir):
    """Testa as normas auxiliares: NBR 6034 (índice), NBR 12225 (lombada), NBR 6025
    (revisão), NBR 6033 (ordem alfabética), NBR 6032 (abreviações), NBR 5892 (datas),
    NBR ISO 2108 (ISBN), NBR 10525 (ISSN) e IBGE (tabelas)."""
    aux_pdf = os.path.join(tmpdir, "aux_normas.pdf")
    compile_typ(os.path.join(TESTS_DIR, "aux_normas.typ"), aux_pdf)
    with pdfplumber.open(aux_pdf) as pdf:
        full = "\n".join((p.extract_text() or "") for p in pdf.pages)
        # NBR 5892:2019
        for esperado in (
            "4 de abril de 2018", "4 abr. 2018", "04.04.2018",
            "8 h 21 min 32 s", "08:21:32",
            "30 de junho de 1954, às 12 h 21 min 32,3 s",
            "século XX (séc. XX)", "II mil. a.C.", "Acesso em: 15 jan. 2026.",
        ):
            assert esperado in full, f"5892: '{esperado}' ausente no PDF"
        # IBGE sinais convencionais
        assert "0,0" in full and "Sinais convencionais utilizados:" in full, "IBGE: sinais convencionais ausentes"
        # NBR 6025 legenda
        assert "Legenda de Símbolos de Revisão (NBR 6025:2002)" in full, "6025: legenda ausente"
        # NBR 6034 índice: faixas consecutivas, volumes, remissivas ver / ver também, romano+arábico e content sob letra H
        for esperado in ("ÍNDICE DE ASSUNTOS", "Aleitamento, 1-3", "v. 2, 1; v. 3, 2", "Aviação ver Aeronáutica", "ver também Nutrição", "Prefácio, i, 1", "Homo sapiens, i"):
            assert esperado in full, f"6034: '{esperado}' ausente no índice"
        # Verifica que Homo sapiens está sob a letra H, La Rochefoucault sob L, e homógrafos Brasil não fundem
        ix_page = next(p for p in pdf.pages if "ÍNDICE DE ASSUNTOS" in (p.extract_text() or ""))
        ix_txt = ix_page.extract_text() or ""
        assert "\nH\nHomo sapiens, i" in ix_txt or "H\nHomo sapiens, i" in ix_txt, \
            f"6034 6.6: 'Homo sapiens' deveria aparecer sob a letra H:\n{ix_txt}"
        assert "L\nLa Rochefoucault, 1" in ix_txt, \
            f"6033 3.4: 'La Rochefoucault' com chave explícita deveria aparecer sob a letra L:\n{ix_txt}"
        assert ix_txt.count("Brasil, 1") == 3, \
            f"6034 6.6 / 6033 4.2: homógrafos 'Brasil' (entidade, assunto, título) deveriam gerar 3 entradas distintas:\n{ix_txt}"
        # NBR 12225 lombadas: penúltima página = descendente (2x29.7cm), última = horizontal (4x29.7cm)
        p_desc = pdf.pages[-2]
        p_horiz = pdf.pages[-1]
        assert approx(cm(p_desc.width), 2.0, 0.05) and approx(cm(p_desc.height), 29.7, 0.1), \
            f"12225 descendente: dimensões {cm(p_desc.width):.2f}x{cm(p_desc.height):.2f}cm != 2x29.7cm"
        assert approx(cm(p_horiz.width), 4.0, 0.05) and approx(cm(p_horiz.height), 29.7, 0.1), \
            f"12225 horizontal: dimensões {cm(p_horiz.width):.2f}x{cm(p_horiz.height):.2f}cm != 4x29.7cm"

    # Validações negativas das normas auxiliares
    def _must_fail(body, expected_substr, label):
        with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_aux_neg_", suffix=".typ", delete=False) as f:
            f.write('#import "/lib.typ": *\n' + body)
            src = f.name
        try:
            res = subprocess.run(["typst", "compile", "--root", ROOT, src, os.path.join(tmpdir, f"{label}.pdf")],
                                 capture_output=True, text=True)
        finally:
            os.unlink(src)
        assert res.returncode != 0 and expected_substr in res.stderr, \
            f"aux {label}: deveria falhar contendo '{expected_substr}', stderr:\n{res.stderr}"

    _must_fail('#lombada(titulo: "T", orientacao: "vertical")\n', "orientacao", "lombada_orient_invalida")
    _must_fail('#access-date(15, 1, 26)\n', "quatro digitos", "access_date_ano_2dig")
    _must_fail('#display-issn("0317-8472")\n', "ISSN", "display_issn_invalido")
    _must_fail('#issn-meta-tag("0317-847")\n', "ISSN", "issn_meta_invalido")
    _must_fail('#display-isbn("978-85-7777-777-9")\n', "ISBN", "display_isbn_invalido")
    _must_fail('#display-isbn("9780393040029")\n', "hífens oficiais", "display_isbn13_sem_hifen")
    _must_fail('#display-isbn("039304002X")\n', "hífens oficiais", "display_isbn10_sem_hifen")
    _must_fail('#display-isbn("97885-3590-2778")\n', "hífens oficiais", "display_isbn_hifen_errado")
    _must_fail('#ref-isbn("978-85-7777-777-9")\n', "ISBN", "ref_isbn_invalido")
    _must_fail('#idx("Aviação")\n#indice(rotulo-tipo: "DE ASSUNTOS", entradas-ver: (index-see("Aviação", "Aeronáutica"),))\n', "remissiva 'ver'", "indice_ver_com_paginas")
    _must_fail('#idx("A")\n#indice()\n', "função e/ou conteúdo", "indice_titulo_generico")
    _must_fail('#show: review-mode.with(colunas: 3)\nTexto.\n', "colunas", "rev_colunas_invalidas")
    _must_fail('#show: review-mode.with(barra: "meio")\nTexto.\n', "barra", "rev_barra_invalida")
    _must_fail('#barra-atencao(variacao: 8)\n', "1 a 7", "rev_barra_atencao_invalida")

    # NBR 6025:2002 (3.3-3.6): sinais na margem em 1 coluna (direita, esq->dir, linha cheia com 6 marcas,
    # e sinais de construção) e 2 colunas (esq/dir)
    rev1_txt = (
        '#import "/lib.typ": *\n'
        '#show: review-mode.with(colunas: 1, barra: "depois")\n'
        'Linha com #suprimir[a] #inserir[b] #duvida() #mark-italic[c] #see-original() #keep-original[d].\n\n'
        'Linha só sinais: #join-space() #separate() #substituir-letra() #new-paragraph() #descondensar().\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6025_c1_", suffix=".typ", delete=False) as f:
        f.write(rev1_txt)
        rev1_src = f.name
    rev1_pdf = os.path.join(tmpdir, "nbr6025_1col.pdf")
    try:
        compile_typ(rev1_src, rev1_pdf)
    finally:
        os.unlink(rev1_src)
    with pdfplumber.open(rev1_pdf) as pdf:
        p = pdf.pages[0]
        ws = p.extract_words()
        # Linha 1 (6 marcações): "x" até "vale" todos na margem direita e na MESMA altura y (não cai para a linha 2!)
        m_dir = [w for w in ws if cm(w["x0"]) > 17.0]
        w_x = [w for w in m_dir if w["text"] == "x"]
        w_vale = [w for w in m_dir if w["text"] == "vale"]
        assert w_x and w_vale, f"6025 3.4: sinais ausentes na margem direita: {m_dir}"
        assert w_x[0]["x0"] < w_vale[0]["x0"] and abs(w_x[0]["top"] - w_vale[0]["top"]) < 5.0, \
            f"6025 3.6 (R7): 6º sinal ('vale') não pode cair para a linha seguinte: x={w_x[0]}, vale={w_vale[0]}"
        # Linha 2 (sinais de construção: join-space, separate "#", substituir-letra, new-paragraph, descondensar)
        w_hash = [w for w in m_dir if "#" in w["text"]]
        assert w_hash, f"6025 3.3 (N3): sinal '#' (separate) ausente na margem direita: {m_dir}"
        # Verifica também presença de curvas vetoriais na margem direita na altura da linha 2
        y_l2 = w_hash[0]["top"]
        curves_l2 = [c for c in p.curves if cm(c["x0"]) > 17.0 and abs(c["top"] - y_l2) < 12.0]
        assert len(curves_l2) >= 4, f"6025 3.3 (N3): sinais vetoriais ausentes na margem direita da linha 2 (curves={len(curves_l2)})"

    rev2_txt = (
        '#import "/lib.typ": *\n'
        '#show: review-mode.with(colunas: 2, barra: "antes")\n'
        'Texto na coluna esquerda com #inserir[mesq] marcado.\n'
        '#colbreak()\n'
        'Texto na coluna direita com #inserir[mdir] marcado.\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6025_c2_", suffix=".typ", delete=False) as f:
        f.write(rev2_txt)
        rev2_src = f.name
    rev2_pdf = os.path.join(tmpdir, "nbr6025_2col.pdf")
    try:
        compile_typ(rev2_src, rev2_pdf)
    finally:
        os.unlink(rev2_src)
    with pdfplumber.open(rev2_pdf) as pdf:
        ws = pdf.pages[0].extract_words()
        m_esq = [w for w in ws if cm(w["x1"]) < 4.0 and w["text"] == "mesq"]
        m_dir = [w for w in ws if cm(w["x0"]) > 17.0 and w["text"] == "mdir"]
        assert m_esq, f"6025 3.5: correção da coluna esquerda deveria ir para a margem esquerda: {ws}"
        assert m_dir, f"6025 3.5: correção da coluna direita deveria ir para a margem direita: {ws}"

    # N4/N5: múltiplos sem-margem e duas review-legend() seguidas dentro de review-mode()
    # devem convergir sem aviso, não despejar sinais na margem e manter a emissão posterior ativa
    rev_leg_txt = (
        '#import "/lib.typ": *\n'
        '#show: review-mode.with(colunas: 1, barra: "depois")\n'
        'Exemplo 1: #sem-margem[#suprimir[a] #separate()]\n\n'
        'Exemplo 2: #sem-margem[#inserir[b] #join-space()]\n\n'
        'Exemplo 3: #sem-margem[#duvida() #descondensar()]\n\n'
        '#review-legend()\n'
        '#review-legend()\n'
        '#pagebreak()\n'
        'Linha Z #separate() e #inserir[pos] devem emitir na margem.\n'
    )
    with tempfile.NamedTemporaryFile("w", dir=TESTS_DIR, prefix="_tmp_6025_leg_", suffix=".typ", delete=False) as f:
        f.write(rev_leg_txt)
        rev_leg_src = f.name
    rev_leg_pdf = os.path.join(tmpdir, "nbr6025_legenda_em_rev.pdf")
    try:
        compile_typ(rev_leg_src, rev_leg_pdf)
    finally:
        os.unlink(rev_leg_src)
    with pdfplumber.open(rev_leg_pdf) as pdf:
        # Todas as páginas antes da última: nenhum texto ou curva na margem direita (x0 > 17.1cm)
        for pi in range(len(pdf.pages) - 1):
            p = pdf.pages[pi]
            w_marg = [w for w in p.extract_words() if cm(w["x0"]) > 17.1]
            c_marg = [c for c in p.curves if cm(c["x0"]) > 17.1]
            assert w_marg == [] and c_marg == [], \
                f"6025 3.3 (N4/N5): sem-margem/review-legend() na P{pi+1} não pode despejar sinais na margem: words={w_marg}, curves={len(c_marg)}"
        # Última página (após 3 sem-margem + 2 legendas): Linha Z deve emitir '#' e 'pos' na margem direita
        ws_last = pdf.pages[-1].extract_words()
        m_last = [w for w in ws_last if cm(w["x0"]) > 17.0]
        assert any("#" in w["text"] for w in m_last) and any(w["text"] == "pos" for w in m_last), \
            f"6025 3.3 (N5): após 3 sem-margem + 2 review-legend(), Linha Z perdeu sinal na margem: {m_last}"

    print("  [OK] aux_normas.typ (NBR 6034, 12225, 6025, 6033, 6032, 5892, ISO 2108, 10525 e IBGE)")

def test_examples(tmpdir):
    ex_dir = os.path.join(ROOT, "examples")
    for name in sorted(os.listdir(ex_dir)):
        if name.endswith(".typ") and not name.startswith("slides-"):
            compile_typ(os.path.join(ex_dir, name), os.path.join(tmpdir, name + ".pdf"))
    print("  [OK] examples/*.typ (todos os exemplos acadêmicos)")

def main():
    test_csl_sync()
    with tempfile.TemporaryDirectory() as tmpdir:
        test_anverso(tmpdir)
        test_frente_verso(tmpdir)
        test_relatorio_errata(tmpdir)
        test_nbr10520_autordata(tmpdir)
        test_nbr10520_numerico(tmpdir)
        test_nbr6023_referencias(tmpdir)
        test_nbr6024_6027_6028(tmpdir)
        test_nbr6028_paragrafo_unico(tmpdir)
        test_nbr6022_artigo(tmpdir)
        test_nbr15287_projeto(tmpdir)
        test_nbr10719_relatorio(tmpdir)
        test_nbr6029_livro(tmpdir)
        test_nbr6021_periodico(tmpdir)
        test_nbr15437_poster(tmpdir)
        test_normas_auxiliares(tmpdir)
        test_examples(tmpdir)
    print("\nTodos os testes passaram.")

if __name__ == "__main__":
    main()
