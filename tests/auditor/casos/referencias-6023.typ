// Casos do auditor para referências (NBR 6023:2020) e chamadas autor-data
// (NBR 10520:2023). Verificado por rodar_casos.py (verificar_refs); ver ../README.md.
// Os textos "MARCA-..." são localizados pelo script: não os altere sem ajustá-lo.
// Página A4 de altura livre: todo o resultado cabe numa página, sem quebras.
#import "/lib.typ": *
#set page(width: 21cm, height: auto, margin: 2cm)
#set text(font: "Times New Roman", size: 12pt, lang: "pt", region: "BR")

// Zebra é citada ANTES de Abelha: testa letras × ordem da lista (10520 6.1.6; 6023 9.1)
MARCA-CIT-ORDEM Primeiro @zz. Depois @aa.

MARCA-CIT-JUNTOS @zz @aa

// Mesmo autor, anos diferentes, chamada simultânea (10520 6.1.7): o caminho do
// ABNTyp é #citar-anos(); o CSL sozinho dá (Souza, 2001; Souza, 2002), limitação aceita
MARCA-CIT-ANOS @semlocal @semeditora

MARCA-CIT-CITARANOS #citar-anos(<semlocal>, <semeditora>)

// Autores diferentes na mesma chamada (10520 6.1.8): sempre ponto e vírgula.
// Pega a volta de collapse="year" com cite-group-delimiter=", " (bug do hayagriva)
MARCA-CIT-AUTORES @quatro @semlocal @artsl @semloced

// Sobrenome igual, prenomes diferentes, uma obra sem data: nada de chamada vazia
MARCA-CIT-AZNAR @carta2 @carta3

MARCA-CIT-INCERTA @provavel

MARCA-CIT-ETAL @quatro @sete

MARCA-CIT-SEMDATA @semdata

#abnt-bibliography(read("referencias-6023.bib", encoding: none), completa: true)

MARCA-MANUAL

#ref-livro(autor: "Lima, João", titulo: "Livro manual sem dados", ano: 2024)
#ref-artigo(autor: "Lima, João", titulo: "Artigo manual", revista: "Revista", ano: 2024)
#ref-online(autor: "Lima, João", titulo: "Online manual")
