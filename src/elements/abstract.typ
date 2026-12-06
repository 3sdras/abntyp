// Resumo e Abstract conforme NBR 6028:2021

#import "../core/metadata.typ"
#import "../core/spacing.typ": abnt-leading, abnt-top-edge, abnt-bottom-edge
#import "../core/page.typ": abre-anverso, abnt-fator-titulo

/// Cria página de resumo conforme ABNT (NBR 6028:2021)
/// - titulo: "RESUMO" ou "ABSTRACT" (sempre exibido em caixa alta e negrito, NBR 6024 4.1 h)
/// - conteudo: texto do resumo em parágrafo único (150–500 palavras para trabalhos
///   acadêmicos e relatórios; 100–250 para artigos; 50–100 para demais documentos — 4.1.8)
/// - palavras-chave: lista de palavras-chave; saem separadas por ponto e vírgula
///   e finalizadas por ponto (NBR 6028:2021 4.1.7)
/// - rotulo-palavras-chave: "Palavras-chave" ou "Keywords"
/// - referencia: referência bibliográfica opcional logo abaixo do título (NBR 6028:2021
///   4.1.5 e 4.1.6; obrigatória quando o resumo não estiver contido no documento)
#let abstract-page(
  titulo: "RESUMO",
  conteudo: none,
  palavras-chave: (),
  rotulo-palavras-chave: "Palavras-chave",
  referencia: none,
) = {
  abre-anverso()

  context {
    let k = abnt-fator-titulo.get()
    let vao = 2 * k * 1.15em - (abnt-top-edge - abnt-bottom-edge)

    // Título centralizado, negrito, caixa alta (NBR 6024:2012 4.1 h)
    block(sticky: true, above: 0pt, below: vao, width: 100%, align(center)[
      #text(weight: "bold", size: 12pt, upper(titulo))
    ])

    // Referência logo após o título (NBR 6028:2021 4.1.5, 4.1.6)
    if referencia != none {
      block(above: 0pt, below: vao, width: 100%)[
        #set par(
          leading: abnt-leading(1),
          spacing: abnt-leading(1),
          first-line-indent: 0pt,
          justify: false,
        )
        #referencia
      ]
    }

    // Texto do resumo: parágrafo único seguindo o padrão gráfico do documento (NBR 6028:2021 3.2, 4.1.2)
    set par(
      leading: abnt-leading(k),
      spacing: abnt-leading(k),
      first-line-indent: 0pt,
      justify: true,
    )

    conteudo

    // Palavras-chave (NBR 6028:2021 4.1.7)
    let kw-list = (palavras-chave,).flatten()
    if kw-list.len() > 0 {
      let texto-kw = kw-list.join("; ")
      let final = if type(texto-kw) == str and texto-kw.ends-with(".") { "" } else { "." }
      block(above: vao, below: 0pt, width: 100%)[
        #set par(first-line-indent: 0pt)
        *#rotulo-palavras-chave:* #texto-kw#final
      ]
    }
  }

  pagebreak()
}

/// Resumo em português (NBR 6028:2021 4.1)
#let resumo(conteudo, palavras-chave: none, referencia: none) = {
  context {
    let kw = metadata._resolve(palavras-chave, "palavras-chave", fallback: ())
    abstract-page(
      titulo: "RESUMO",
      conteudo: conteudo,
      palavras-chave: kw,
      rotulo-palavras-chave: "Palavras-chave",
      referencia: referencia,
    )
  }
}

/// Abstract em inglês (NBR 6028:2021 4.1)
#let resumo-en(conteudo, palavras-chave: none, referencia: none) = {
  context {
    let kw = metadata._resolve(palavras-chave, "palavras-chave-en", fallback: ())
    abstract-page(
      titulo: "ABSTRACT",
      conteudo: conteudo,
      palavras-chave: kw,
      rotulo-palavras-chave: "Keywords",
      referencia: referencia,
    )
  }
}

/// Resumo em língua estrangeira (genérico, NBR 6028:2021 4.1)
#let foreign-abstract(
  titulo: "ABSTRACT",
  conteudo: none,
  palavras-chave: (),
  rotulo-palavras-chave: "Keywords",
  referencia: none,
) = {
  abstract-page(
    titulo: titulo,
    conteudo: conteudo,
    palavras-chave: palavras-chave,
    rotulo-palavras-chave: rotulo-palavras-chave,
    referencia: referencia,
  )
}

/// Resenha conforme NBR 6028:2021 4.2
/// - conteudo: texto conciso sem enumeração de tópicos (sem limite de palavras, 4.2.2)
/// - referencia: referência do documento ou objeto analisado (obrigatória quando
///   publicada separadamente, 4.2.4)
/// - autor: nome do autor da resenha (outrem que não o autor da obra, 4.2.3)
/// - titulo: título da seção (padrão "RESENHA")
#let resenha(
  conteudo,
  referencia: none,
  autor: none,
  titulo: "RESENHA",
) = {
  context {
    let k = abnt-fator-titulo.get()
    let vao = 2 * k * 1.15em - (abnt-top-edge - abnt-bottom-edge)

    block(sticky: true, above: 0pt, below: vao, width: 100%, align(center)[
      #text(weight: "bold", size: 12pt, upper(titulo))
    ])

    if referencia != none {
      block(above: 0pt, below: vao, width: 100%)[
        #set par(
          leading: abnt-leading(1),
          spacing: abnt-leading(1),
          first-line-indent: 0pt,
          justify: false,
        )
        #referencia
      ]
    }

    set par(
      leading: abnt-leading(k),
      spacing: abnt-leading(k),
      justify: true,
    )

    conteudo

    if autor != none {
      block(above: vao, below: 0pt, width: 100%, align(right, autor))
    }
  }
}

/// Recensão (análise crítica, descritiva e/ou comparativa) conforme NBR 6028:2021 4.2
#let recensao(
  conteudo,
  referencia: none,
  autor: none,
  titulo: "RECENSÃO",
) = resenha(conteudo, referencia: referencia, autor: autor, titulo: titulo)
