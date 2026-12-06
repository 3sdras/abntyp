#!/usr/bin/env python3
"""Suíte de regressão geométrica e estrutural do ABNTyp (NBR 14724:2024)."""
import os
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
        test_examples(tmpdir)
    print("\nTodos os testes passaram.")

if __name__ == "__main__":
    main()
