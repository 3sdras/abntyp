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
  assert.eq(remove-initial-article("La Rochefoucault", keep-articles-in-names: true), "La Rochefoucault")
  assert.eq(remove-initial-article("Le Monde"), "Monde")
  assert.eq(remove-initial-article("El País"), "País")
  assert.eq(remove-initial-article("Il Gattopardo"), "Gattopardo")
  assert.eq(remove-initial-article("Die Zeit"), "Zeit")
  assert.eq(remove-initial-article("The Radio City Music Hall"), "Radio City Music Hall")
  // 3.5.1 sequências numéricas + romanos iniciais precedem letras; siglas (3.3) e "I Love Lucy" não viram números
  assert.eq(
    sort-alphabetically(("A é a primeira letra", "10 ways to become rich", "III séculos de literatura", "3 morreram na guerra", "1, 2, 3", "1 + 1 = 1", "1 + 1", "1: 0")),
    ("1: 0", "1 + 1", "1 + 1 = 1", "1, 2, 3", "3 morreram na guerra", "III séculos de literatura", "10 ways to become rich", "A é a primeira letra"),
  )
  assert.eq(sort-initial("III séculos de literatura"), "0-9")
  assert.eq(sort-initial("CD Player"), "C")
  assert.eq(sort-initial("CV Lattes"), "C")
  assert.eq(sort-initial("DC Comics"), "D")
  assert.eq(sort-initial("MIX Rádio"), "M")
  assert.eq(sort-initial("I Love Lucy"), "I")
  assert.eq(
    sort-alphabetically(("MIX Rádio", "I Love Lucy", "DC Comics", "CV Lattes", "CD Player", "Aba")),
    ("Aba", "CD Player", "CV Lattes", "DC Comics", "I Love Lucy", "MIX Rádio"),
  )
  // 2.4 / 3.2.1 / 4.3.1 / 4.3.2 / 4.5 entradas complexas
  assert.eq(
    sort-alphabetically(("DeAndrea", "De Kleine Aard", "DE Andrea", "De, S.C.")),
    ("De, S.C.", "DE Andrea", "De Kleine Aard", "DeAndrea"),
  )
  assert.eq(
    sort-alphabetically(("Henry, John, pseud.", "Henry, John", "Henry VIII")),
    ("Henry VIII", "Henry, John", "Henry, John, pseud."),
  )
  assert.eq(
    sort-alphabetically(("Charles, The Great", "Charles II", "Charles, 1928")),
    ("Charles, 1928", "Charles II", "Charles, The Great"),
  )
  assert.eq(
    sort-alphabetically(("Pio, Ana", "Pio XII", "Pio X", "Pio IX")),
    ("Pio IX", "Pio X", "Pio XII", "Pio, Ana"),
  )
  assert.eq(
    sort-alphabetically(("Carlos, Ana", "Carlos V", "Luís, João", "Luís XV")),
    ("Carlos V", "Carlos, Ana", "Luís XV", "Luís, João"),
  )
  // 3.6.1 apóstrofo e símbolos internos são ignorados (não separam palavras)
  assert.eq(
    sort-alphabetically(("Davis", "D'Ávila", "Dalton")),
    ("Dalton", "D'Ávila", "Davis"),
  )
  assert.eq(
    sort-alphabetically(("Ocampo", "O'Brien", "Obama")),
    ("Obama", "O'Brien", "Ocampo"),
  )
  assert.eq(
    sort-alphabetically(("Smith, Graham O.", "Smith, Graham, Solicitor", "Smith, Graham, 1942")),
    ("Smith, Graham, 1942", "Smith, Graham, Solicitor", "Smith, Graham O."),
  )
  assert.eq(
    sort-alphabetically(("Caça submarina", "Caça. Material de", "Caça (animais)", "Caça - Brasil", "Caça - Bibliografia", "Caça")),
    ("Caça", "Caça - Bibliografia", "Caça - Brasil", "Caça (animais)", "Caça. Material de", "Caça submarina"),
  )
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
  assert(not validate-isbn("978a0b11c000222d4")) // letras soltas no meio
  assert(validate-isbn10("0-393-04002-X"))
  assert(not validate-isbn10("0-39X-04002-0")) // X no meio -> false, não panic
  assert.eq(isbn10-to-isbn13("0-393-04002-X"), "9780393040029")
  assert.eq(isbn10-to-isbn13("03930X002X"), none)
  assert.eq(display-isbn("0-393-04002-X"), "ISBN-10 0-393-04002-X; ISBN-13 978-0-393-04002-9")
  assert.eq(display-isbn("0 393 04002 X"), "ISBN-10 0-393-04002-X; ISBN-13 978-0-393-04002-9")
  assert.eq(format-isbn("9780393040029"), "978-0-3930-4002-9")
  assert(validate-issn("0317-8471"))
  assert(validate-issn("1050-124X"))
  assert(not validate-issn("0317-8472"))
  assert(not validate-issn("123X-5678")) // X no meio -> false, não panic
  assert(not validate-issn("0317a8471")) // letra solta no meio
  assert.eq(display-issn("1050124x"), "ISSN 1050-124X")
}

// === 5. Saída visual: 5892 + IBGE + 6025 + 6034 + 12225 ===
#set page(paper: "a4", margin: (top: 3cm, bottom: 2cm, left: 3cm, right: 2cm), numbering: "i")
#set text(size: 12pt)

// Página romana "i" (para testar 6034 3.5: não fundir "i" com "1")
Prefácio preliminar.
#idx("Prefácio")
#idx([_Homo sapiens_])

#pagebreak()
#set page(numbering: "1")
#counter(page).update(1)

= Datas, Identificadores e Tabela IBGE

Data mista: #format-date-mixed(4, 4, 2018) | Resumida: #format-date-short(4, 4, 2018) | Numérica: #format-date-numeric(4, 4, 2018). \
Hora: #format-time-abbrev(8, 21, second: 32) | Digital: #format-time-digital(8, 21, second: 32). \
Detalhe: #format-date-time(30, 6, 1954, 12, 21, second: 32.3). \
Século: #format-century(20) (#format-century(20, abbreviated: true)) | Milênio: #format-millennium(2, bc: true, abbreviated: true). \
Acesso: #access-date(15, 1, 2026)

#idx("Prefácio")
#idx("Aleitamento")
#idx("Idade Média", volume: 2)
#idx("Monografia", subtermo: "definição")
// Homógrafos no índice (6034 6.6 + 6033 4.2): entidade, assunto e título separados
#idx("Brasil", categoria: "titulo")
#idx("Brasil", categoria: "assunto")
#idx("Brasil", categoria: "entidade")
// Chave explícita para manter artigo de nome próprio (6033 3.4)
#idx("La Rochefoucault", chave: "La Rochefoucault")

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
Página 2 do documento.

#pagebreak()
#idx("Aleitamento")
#indice(
  rotulo-tipo: "DE ASSUNTOS",
  nota: [Índice elaborado conforme ABNT NBR 6034:2004.],
  entradas-ver: (index-see("Aviação", "Aeronáutica"),),
  entradas-ver-tambem: (index-see-also("Aleitamento", "Nutrição"),),
  canto: "letras",
)

#review-legend()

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
