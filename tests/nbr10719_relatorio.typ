// Teste de conformidade: ABNT NBR 10719:2015 (Relatório técnico e/ou científico)
#import "../lib.typ": *

#show: relatorio.with(
  titulo: "Avaliação técnica de conformidade normativa",
  subtitulo: "estudo experimental em Typst",
  numero-relatorio: 42,
  codigo-relatorio: report-code(codigo-instituicao: "UFG", categoria: "RT", ano: 2026, assunto: "ABNT", sequencia: 7),
  instituicao: "Universidade Federal de Exemplo",
  endereco-instituicao: "Av. Esperança, s/n — Goiânia, GO",
  titulo-projeto: "Projeto de Normalização Digital",
  autores: ((name: "Ana Auditora", qualification: "Engenheira de Software"),),
  classificacao: "OSTENSIVO",
  issn: "12345679",
  local: "Goiânia",
  ano: 2026,
  volume: 1,
  titulo-volume: "Resultados preliminares",
  arquivo-bibliografia: read("nbr6023_referencias.bib"),
)

#report-cover()
#report-title-page()
#report-title-page-verso(
  equipe-tecnica: ((funcao: "Coordenação", nome: "Prof. Dr. João Silva"),),
  dados-catalogacao: [AUDITORA, Ana. Avaliação técnica. Goiânia: UFG, 2026.],
)
#agradecimentos-relatorio[Agradecemos à equipe técnica.]
#resumo-relatorio(
  [Este relatório apresenta os resultados da avaliação de conformidade conforme a ABNT NBR 10719:2015 em parágrafo único.],
  palavras-chave: ("relatório técnico", [_Aedes aegypti_.]),
)
#sumario()

= Introdução

Texto introdutório com citação @costaAbelha e nota explicativa#footnote[Nota de rodapé do relatório.].

#citacao-longa[
  Citação direta com mais de três linhas para verificar tamanho menor uniforme de 10 pt, recuo de 4 cm da margem esquerda e espaçamento simples conforme a NBR 10719 e a NBR 10520.
]

$ F = m a $ <eq:newton>

#container(
  titulo: [Fluxo de testes do relatório],
  fonte: [Elaborado pela autora (2026).],
  nota: [Nota explicativa da figura.],
)[
  #rect(width: 8cm, height: 2cm, fill: luma(220))
]

#referencias-relatorio()

#apendice("A", "Dados brutos")
Texto do apêndice.

#formulario-identificacao(
  titulo: "Avaliação técnica de conformidade normativa",
  subtitulo: "estudo experimental em Typst",
  classificacao: "OSTENSIVO",
  numero-relatorio: 42,
  tipo-relatorio: "Relatório técnico",
  data: "2026",
  autores: ("Ana Auditora",),
  palavras-chave: ("relatório técnico", [_Aedes aegypti_.]),
)
