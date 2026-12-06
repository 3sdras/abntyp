#import "/lib.typ": *
#show: normas-abnt.with(fonte: "Times New Roman")

= Testes NBR 6023

A1: @semNada e @semLocal.

A2: @seteAutores.

A3: @costaZebra e @costaAbelha (citando Zebra antes de Abelha).

A4: @dataIncerta.

N2: @aznar1957@cartaSemData@neves2011.

N3: @eventoSemNome.

N4: @relatorioInst.

D1/D2 (NBR 6023:2025): @moura2018, @artigoComType e @artigoTypeEEid.

#referencias(read("nbr6023_referencias.bib"))

#ref-livro(autor: "Lima, João", titulo: "Livro manual sem dados", ano: 2024)
#ref-artigo(autor: "Lima, João", titulo: "Artigo manual", revista: "Revista", ano: 2024)
