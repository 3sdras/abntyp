// Fixture de auditoria da ABNT NBR 6021:2015 (Publicação periódica)
#import "/lib.typ": *

#show: periodical.with(
  titulo: "Revista Brasileira de Normas",
  subtitulo: "Estudos de Documentação",
  titulo-abreviado: "Rev. Bras. Normas",
  issn: "2965-0003",
  volume: 4,
  numero: "2/3",
  ano: 2026,
  mes-inicio: 5,
  mes-fim: 8,
  local: "Brasília",
  instituicao: "Instituto Brasileiro de Exemplo",
  pagina-inicial: 101,
  frente-verso: false,
)

#periodical-cover()

#periodical-second-cover[
  *CONSELHO EDITORIAL*

  Prof. Dr. Carlos Alberto — Presidente
]

#periodical-title-page()

#periodical-title-page-verso(
  ano-copyright: 2026,
  detentor-copyright: "Instituto Brasileiro de Exemplo",
  direitos-reproducao: [Qualquer parte desta publicação pode ser reproduzida, desde que citada a fonte.],
  outros-formatos: [Disponível também em: https://exemplo.org/rbn.],
  alteracoes: [A partir do v. 4, a periodicidade passou a quadrimestral.],
  creditos: [Editora Universitária de Exemplo — Brasília, DF.],
  catalogacao: [Revista Brasileira de Normas. — v. 1, n. 1 (2023)- . — Brasília: IBE, 2023- . ISSN 2965-0003.],
)

#periodical-toc()

#periodical-toc(titulo: "CONTENTS", idioma: "en")

#editorial[
  Apresentamos o fascículo acumulado do volume 4 da Revista Brasileira de Normas.
]

#periodical-article(
  titulo: "Primeiro Artigo de Auditoria",
  subtitulo: "um estudo de caso",
  titulo-en: "First Audit Paper: a case study",
  autores: (
    (name: "Ana Silva", affiliation: "Universidade Federal de Exemplo."),
  ),
  resumo: [Resumo em parágrafo único do primeiro artigo da fixture da NBR 6021.],
  palavras-chave: ("periódico", "normas"),
  submissao: "10 de janeiro de 2026",
  aprovacao: "20 de março de 2026",
)[
  = Introdução

  Texto introdutório do primeiro artigo.

  $ a + b = c $ <eq-a1>

  #pagebreak()

  = Desenvolvimento

  Continuação do primeiro artigo na segunda página.
]

#periodical-article(
  titulo: "Segundo Artigo de Auditoria",
  titulo-en: "Second Audit Paper",
  autores: (
    (name: "Bruno Costa", affiliation: "Instituto de Exemplo."),
    (name: "Carla Dias", affiliation: "Universidade Estadual de Exemplo."),
  ),
  resumo: [Resumo em parágrafo único do segundo artigo da fixture da NBR 6021.],
  palavras-chave: ("editoração", "legenda"),
  submissao: "15 de janeiro de 2026",
  aprovacao: "25 de março de 2026",
)[
  = Introdução

  Texto introdutório do segundo artigo (numeração de seção e equação reinicia em 1).

  $ x^2 + y^2 = z^2 $ <eq-a2>

  #pagebreak()

  = Considerações Finais

  Encerramento do segundo artigo.
]

#author-guidelines[
  Os manuscritos devem seguir a ABNT NBR 6022.
]

#periodical-third-cover[
  *OBJETIVOS DA PUBLICAÇÃO*

  Divulgar pesquisas originais em normalização e documentação.
]

#periodical-back-cover[
  *LANÇAMENTOS DA EDITORA*

  Manual de Editoração Científica, 2026.
]
