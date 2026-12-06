// Sumário conforme NBR 6027:2012

#import "../core/page.typ": abre-anverso
#import "../core/spacing.typ": abnt-leading, abnt-top-edge, abnt-bottom-edge
#import "../core/sorting.typ": sort-key

// Vão exato de 1 espaço de 1,5 entre título pré-textual e conteúdo (41,4pt em 12pt)
#let _vao-titulo-pre = 2 * 1.5 * 1.15em - (abnt-top-edge - abnt-bottom-edge)

// Show rules para formatar entradas do sumário conforme NBR 6027/6024 e NBR 14724 5.2.
// Compartilhado entre abnt-outline() e sumario().
// Indicativos alinhados à esquerda; os títulos (inclusive os sem indicativo, como
// REFERÊNCIAS) começam todos na margem do título do indicativo mais extenso (6027 5.1 e 5.2).
// `profundidade`: só os indicativos até esse nível entram no cálculo da coluna.
// `espacamento`: "1.5" (padrão conforme NBR 14724:2024 5.2) ou "simples".
#let _abnt-outline-rules(body, profundidade: none, espacamento: "1.5") = context {
  let indicativos = query(heading).filter(t => (
    t.numbering != none and (profundidade == none or t.level <= profundidade)
  ))
  let largura = calc.max(0pt, ..indicativos.map(t => measure(text(weight: "bold")[
    #numbering(t.numbering, ..counter(heading).at(t.location()))#h(0.25em)
  ]).width))

  // Espaçamento 1,5 por padrão (NBR 14724:2024 5.2: sumário não é exceção);
  // "simples" disponível como opção para sumários extensos.
  let fator = if espacamento == "simples" { 1 } else { 1.5 }
  set par(leading: abnt-leading(fator), spacing: abnt-leading(fator))

  show outline.entry: it => {
    let el = it.element
    if el.func() == figure {
      // Parte: "Parte 1: Título", sem coluna de indicativo
      v(0.5em)
      block(link(el.location())[
        #text(weight: "bold")[#it.prefix():#h(0.5em)#upper(it.body())]
        #box(width: 1fr, it.fill)
        #it.page()
      ])
    } else {
      // Nível 1: MAIÚSCULAS + negrito; 2: MAIÚSCULAS; 3: negrito; 4: regular; 5: itálico
      let n = it.level
      let estilo(x) = text(
        weight: if n in (1, 3) { "bold" } else { "regular" },
        style: if n == 5 { "italic" } else { "normal" },
        x,
      )
      let esp-entrada = abnt-leading(fator)
      block(
        above: if n == 1 { esp-entrada + 0.5em } else { esp-entrada },
        below: esp-entrada,
        link(el.location(), grid(
          columns: (largura, 1fr),
          estilo(it.prefix()),
          [
            #estilo(if n in (1, 2) { upper(it.body()) } else { it.body() })
            #box(width: 1fr, it.fill)
            #it.page()
          ],
        )),
      )
    }
  }

  body
}

// Legenda das listas (ilustrações, tabelas, quadros): "Figura 1 — Título ..... página"
// (NBR 14724:2024 4.2.1.9, 4.2.1.10, 5.8: número de ordem, travessão e título).
#let _abnt-lista-rules(body) = {
  show outline.entry: it => it.indented([#it.prefix() —], it.inner())
  body
}

/// Configura sumário conforme ABNT
/// - Título "SUMARIO" centralizado, negrito
/// - Indicativos de seção alinhados à esquerda
/// - Entradas espelham a formatação dos headings (NBR 6027/6024)
/// - Páginas ligadas por linha pontilhada
#let abnt-outline(espacamento: "1.5") = {
  abre-anverso()

  // Título
  block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
    #text(weight: "bold", size: 12pt, "SUMÁRIO")
  ])

  show: _abnt-outline-rules.with(espacamento: espacamento)

  outline(
    title: none,
    target: selector(heading).or(figure.where(kind: "parte")),
    indent: 0pt,
  )
}

/// Sumário customizado com mais controle
/// - espacamento: "1.5" (padrão, NBR 14724:2024 5.2) ou "simples"
#let sumario(
  titulo: "SUMÁRIO",
  profundidade: 3,
  espacamento: "1.5",
) = {
  abre-anverso()

  block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
    #text(weight: "bold", size: 12pt, titulo)
  ])

  show: _abnt-outline-rules.with(profundidade: profundidade, espacamento: espacamento)

  outline(
    title: none,
    target: selector(heading).or(figure.where(kind: "parte")),
    depth: profundidade,
    indent: 0pt,
  )

  pagebreak()
}

/// Lista de ilustrações
/// - tipo: tipo (kind) das ilustrações listadas; padrão `image` (figuras). Aceita o
///   tipo de um `container(tipo: ...)`, uma lista deles, ou `"todas"` para listar
///   todos os tipos de ilustração (figuras, quadros, gráficos, mapas… — exclui tabelas
///   e partes). A NBR 14724 4.2.1.9 recomenda lista própria para cada tipo:
///   `#lista-ilustracoes(tipo: "grafico", titulo: "LISTA DE GRÁFICOS")`
/// - titulo: título da lista
#let lista-ilustracoes(tipo: image, titulo: "LISTA DE ILUSTRAÇÕES") = {
  let tipos = if tipo == "todas" { none } else if type(tipo) == array { tipo } else { (tipo,) }

  // Lista sem itens não sai (4.2.1.9: a lista é opcional)
  context {
    let alvo = if tipos == none {
      let kinds = query(figure)
        .map(f => f.kind)
        .filter(k => k != table and k != "parte" and k != raw)
        .dedup()
      if kinds.len() == 0 { none } else {
        kinds.map(k => selector(figure.where(kind: k))).reduce((a, b) => a.or(b))
      }
    } else {
      tipos
        .map(k => selector(figure.where(kind: if k == "imagem" { image } else if k == "tabela" { table } else { k })))
        .reduce((a, b) => a.or(b))
    }

    if alvo != none and query(alvo).len() > 0 {
      abre-anverso()

      block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
        #text(weight: "bold", size: 12pt, titulo)
      ])

      show: _abnt-lista-rules
      outline(
        title: none,
        target: alvo,
      )

      pagebreak()
    }
  }
}

/// Lista de tabelas
#let lista-tabelas() = {
  let alvo = figure.where(kind: table)

  // Lista sem itens não sai
  context if query(alvo).len() > 0 {
    abre-anverso()

    block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
      #text(weight: "bold", size: 12pt, "LISTA DE TABELAS")
    ])

    show: _abnt-lista-rules
    outline(
      title: none,
      target: alvo,
    )

    pagebreak()
  }
}

/// Lista de quadros
#let lista-quadros() = {
  let alvo = figure.where(kind: "quadro")

  // Lista sem itens não sai
  context if query(alvo).len() > 0 {
    abre-anverso()

    block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
      #text(weight: "bold", size: 12pt, "LISTA DE QUADROS")
    ])

    show: _abnt-lista-rules
    outline(
      title: none,
      target: alvo,
    )

    pagebreak()
  }
}

/// Lista de abreviaturas e siglas
/// - itens: dicionário de sigla -> significado (impresso em ordem alfabética, NBR 14724 4.2.1.11);
///   sem itens, a lista não sai
/// - titulo: título da lista. A norma recomenda uma lista própria para cada tipo
///   (NBR 14724 4.2.1.11): `#lista-siglas(titulo: "LISTA DE SIGLAS", (...))` e
///   `#lista-siglas(titulo: "LISTA DE ABREVIATURAS", (...))`
#let lista-siglas(itens, titulo: "LISTA DE ABREVIATURAS E SIGLAS") = {
  if itens.len() == 0 { return }

  abre-anverso()

  block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
    #text(weight: "bold", size: 12pt, titulo)
  ])

  set par(first-line-indent: 0pt)

  grid(
    columns: (auto, 1fr),
    column-gutter: 1.5em,
    row-gutter: abnt-leading(1.5),
    ..itens.pairs()
      .sorted(key: p => sort-key(p.at(0), ignore-articles: false))
      .map(((sigla, significado)) => (sigla, significado))
      .flatten(),
  )

  pagebreak()
}

/// Lista de símbolos (NBR 14724:2024 4.2.1.12)
/// - itens: dicionário `("α": "Nível de significância")` OU array de pares
///   `(([$d_(a b)$], [Distância euclidiana]), ([$O(n)$], [Ordem de um algoritmo]))`
///   (aceita `content` matemático nos símbolos; preserva a ordem de apresentação no texto).
#let lista-simbolos(itens) = {
  if itens.len() == 0 { return }

  abre-anverso()

  block(sticky: true, above: 0pt, below: _vao-titulo-pre, width: 100%, align(center)[
    #text(weight: "bold", size: 12pt, "LISTA DE SÍMBOLOS")
  ])

  set par(first-line-indent: 0pt)

  let pares = if type(itens) == dictionary { itens.pairs() } else { itens }

  grid(
    columns: (auto, 1fr),
    column-gutter: 1.5em,
    row-gutter: abnt-leading(1.5),
    ..pares
      .map(((simbolo, significado)) => (simbolo, significado))
      .flatten(),
  )

  pagebreak()
}

// Aliases curtos
#let siglas = lista-siglas
#let simbolos = lista-simbolos
