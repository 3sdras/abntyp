// Teste de conformidade: ABNT NBR 6022:2018 (Artigo em publicação periódica)
#import "../lib.typ": *

#show: artigo.with(
  titulo: "Conformidade normativa de artigos científicos",
  subtitulo: "estudo de caso com Typst",
  titulo-en: "Normative compliance of scientific articles: a Typst case study",
  autores: (
    (name: "Ana Silva", affiliation: "Doutora em Ciência da Informação, UFG. E-mail: ana@ufg.br"),
    (name: "Bruno Costa", affiliation: "Mestre em Computação, USP. E-mail: bruno@usp.br"),
  ),
  resumo: [Este artigo verifica os requisitos de apresentação da ABNT NBR 6022:2018, incluindo ordem dos elementos pré-textuais, sistema de chamada próprio para afiliação dos autores, tamanho uniforme menor e numeração de equações.],
  palavras-chave: ("artigo científico", [_Aedes aegypti_.]),
  resumo-en: [This article verifies the presentation requirements of ABNT NBR 6022:2018, including pre-textual elements order, distinct author affiliation callout symbols, uniform smaller font size, and equation numbering.],
  palavras-chave-en: ("scientific article", "ABNT"),
  submissao: "10 de março de 2026.",
  aprovacao: datetime(year: 2026, month: 4, day: 20),
  doi: "https://doi.org/10.5555/nbr6022.2026.01",
  arquivo-bibliografia: read("nbr6023_referencias.bib"),
  apendices: [
    #apendice("A", "Instrumento de coleta")
    Texto do apêndice.
  ],
  anexos: [
    #anexo("A", "Documento externo")
    Texto do anexo.
  ],
  agradecimentos: [Agradecemos aos revisores pelas contribuições.],
)

= Introdução

Texto introdutório com citação @costaAbelha e nota explicativa do corpo#footnote[Primeira nota do corpo do artigo, que deve começar em 1.].

#citacao-longa[
  Citação direta com mais de três linhas para verificar tamanho menor uniforme de 10 pt, recuo de 4 cm da margem esquerda e espaçamento simples conforme a NBR 6022 e a NBR 10520.
]

$ x^2 + y^2 = z^2 $ <eq:pitagoras>

Conforme a @eq:pitagoras, a equação recebe numeração arábica entre parênteses à direita.

#container(
  titulo: [Fluxograma simplificado do processo],
  fonte: [Elaborado pelos autores (2026).],
  nota: [Nota explicativa da figura.],
)[
  #rect(width: 8cm, height: 2cm, fill: luma(220))
]

= Considerações finais

Encerramento do artigo.
