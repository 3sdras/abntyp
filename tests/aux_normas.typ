// Fixture de auditoria das normas auxiliares ABNT + IBGE:
// NBR 6034:2004 (Índice), NBR 12225:2004 (Lombada), NBR 6025:2002 (Revisão),
// NBR 6033:1989 (Ordem alfabética), NBR 6032:1989 (Abreviação de títulos),
// NBR 5892:2019 (Datas e horas), NBR ISO 2108:2006 (ISBN), NBR 10525:2005 (ISSN),
// IBGE 1993 (Tabelas).
#import "/lib.typ": *

// === 1. NBR 6033:1989 (Ordem alfabética) ===
#{
  // 3.1.3 acentos, 3.3 siglas, 3.4 artigos, 3.5 numerais/ordinais, 4.1 palavra por palavra
  let ordenado = sort-alphabetically(("Zebra", "Álvaro", "asa", "ASA", "8º", "8.", "8", "8th", "9", "A casa", "O gato", "Monteiro", "Monte Alegre"))
  assert.eq(ordenado, ("8", "8.", "8º", "8th", "9", "Álvaro", "ASA", "asa", "A casa", "O gato", "Monte Alegre", "Monteiro", "Zebra"))
  assert.eq(remove-initial-article("L'enfant créateur"), "enfant créateur")
  assert.eq(remove-initial-article("La Fontaine, Jean de"), "La Fontaine, Jean de")
  // 4.2 entradas homógrafas: autor pessoal < entidade < assunto < título
  let hom = sort-homographs((
    make-entry("Brasil, país do futuro", entry-type: entry-types.title),
    make-entry("Brasil - História", entry-type: entry-types.subject),
    make-entry("Brasil, Ministério da Fazenda", entry-type: entry-types.author-entity),
    make-entry("Brasil, Vitor", entry-type: entry-types.author-person),
  )).map(e => e.text)
  assert.eq(hom, ("Brasil, Vitor", "Brasil, Ministério da Fazenda", "Brasil - História", "Brasil, país do futuro"))
}

// === 2. NBR 6032:1989 (Abreviação de títulos) ===
#{
  for (orig, esp) in abbreviation-examples {
    assert.eq(abbreviate-title(orig), esp)
  }
  // 2.2.1 título de 1 palavra (com ou sem artigo) não abrevia
  assert.eq(abbreviate-title("Américas"), "Américas")
  assert.eq(abbreviate-title("O Jornal"), "O Jornal")
  // 2.1.5 plural com traço-de-união sem ponto
  assert.eq(abbreviate-plural("Acad."), "Acad-s")
  // 2.1.7 palavra composta
  assert.eq(abbreviate-compound("médico-sanitárias"), "méd.-sanit.")
}

// === 3. NBR 5892:2019 (Datas e horas) ===
#{
  assert.eq(get-month-abbrev(5), "maio")
  assert.eq(get-month-abbrev(4), "abr.")
  assert.eq(format-weekday(4, 10, 1582), "quinta-feira") // juliano
  assert.eq(format-weekday(15, 10, 1582), "sexta-feira") // gregoriano
  assert.eq(to-roman(20), "XX")
}

// === 4. NBR ISO 2108:2006 (ISBN) & NBR 10525:2005 (ISSN) ===
#{
  assert(validate-isbn("978-0-11-000222-4"))
  assert(not validate-isbn("978-0-11-000222-5"))
  assert(not validate-isbn("123-0-11-000222-4")) // prefixo inválido
  assert(validate-isbn10("0-393-04002-X"))
  assert(not validate-isbn10("0-39X-04002-0")) // X no meio -> false, não panic
  assert.eq(isbn10-to-isbn13("0-393-04002-X"), "9780393040029")
  assert(validate-issn("0317-8471"))
  assert(validate-issn("1050-124X"))
  assert(not validate-issn("0317-8472"))
  assert(not validate-issn("123X-5678")) // X no meio -> false, não panic
  assert.eq(display-issn("1050124x"), "ISSN 1050-124X")
}

// === 5. Saída visual: 5892 + IBGE + 6025 + 6034 + 12225 ===
#set page(paper: "a4", margin: (top: 3cm, bottom: 2cm, left: 3cm, right: 2cm))
#set text(size: 12pt)

= Datas, Identificadores e Tabela IBGE

Data mista: #format-date-mixed(4, 4, 2018) | Resumida: #format-date-short(4, 4, 2018) | Numérica: #format-date-numeric(4, 4, 2018). \
Hora: #format-time-abbrev(8, 21, second: 32) | Digital: #format-time-digital(8, 21, second: 32). \
Detalhe: #format-date-time(30, 6, 1954, 12, 21, second: 32.3). \
Século: #format-century(20) (#format-century(20, abbreviated: true)) | Milênio: #format-millennium(2, bc: true, abbreviated: true). \
Acesso: #access-date(15, 1, 2026)

#idx("Aleitamento")
#idx("Idade Média", volume: 2)
#idx("Monografia", subtermo: "definição")

#tabela(
  columns: (1fr, auto, auto),
  [*Região*], [*2025*], [*2026*],
  [Norte], [10], [#sinal-convencional("zero")],
  [Sul], [#sinal-convencional("nao-disponivel")], [#sinal-convencional("arredondado-positivo", casas: 1)],
)
#nota-sinais("zero", "nao-disponivel", "arredondado-positivo")

#pagebreak()
#idx("Aleitamento")
#idx("Idade Média", volume: 3)
#review-legend()

#pagebreak()
#idx("Aleitamento")
#indice(
  rotulo-tipo: "DE ASSUNTOS",
  nota: [Índice elaborado conforme ABNT NBR 6034:2004.],
  entradas-ver: (index-see("Aviação", "Aeronáutica"),),
  entradas-ver-tambem: (index-see-also("Aleitamento", "Nutrição"),),
  canto: "letras",
)

#lombada(
  autor: ("Silva, Ana", "Costa, Bruno"),
  titulo: "Manual de Normas Auxiliares",
  volume: 2,
  fasciculo: 3,
  ano: 2026,
  orientacao: "descendente",
)

#lombada(
  autor: ("Silva, Ana", "Costa, Bruno"),
  titulo: "Manual Horizontal",
  volume: 1,
  ano: 2026,
  orientacao: "horizontal",
  largura-lombada: 4cm,
)
