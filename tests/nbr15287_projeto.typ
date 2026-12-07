// Teste de conformidade: ABNT NBR 15287:2025 (Projeto de pesquisa)
#import "../lib.typ": *

#show: projeto-pesquisa.with(
  titulo: "Auditoria normativa de projetos de pesquisa",
  subtitulo: "verificação automática com Typst",
  autor: "Maria Auditora",
  instituicao: "Universidade Federal de Exemplo",
  local: "Goiânia",
  ano: 2026,
  volume: 2,
  pagina-inicial: 21,
  tipo-projeto: "Projeto de pesquisa apresentado ao Programa de Pós-Graduação como requisito de qualificação.",
  orientador: "Prof. Dr. João Silva",
  coorientador: "Profa. Dra. Ana Costa",
  arquivo-bibliografia: read("nbr6023_referencias.bib"),
  glossario: glossario-projeto((
    "Typst": "Sistema moderno de composição tipográfica.",
    "ABNT": "Associação Brasileira de Normas Técnicas.",
  )),
  apendices: [
    #apendice("A", "Questionário do projeto")
    Texto do apêndice.
  ],
  anexos: [
    #anexo("A", "Documento de referência")
    Texto do anexo.
  ],
)

#project-cover()
#project-title-page()
#sumario()

= Introdução

Texto introdutório com citação @costaAbelha e nota explicativa#footnote[Nota de rodapé do projeto.].

#citacao-longa[
  Citação direta com mais de três linhas para verificar tamanho menor uniforme de 10 pt, recuo de 4 cm da margem esquerda e espaçamento simples conforme a NBR 15287 e a NBR 10520.
]

$ E = m c^2 $ <eq:einstein>

#container(
  titulo: [Esquema do método proposto],
  fonte: [Elaborado pela autora (2026).],
  nota: [Nota explicativa da ilustração.],
)[
  #rect(width: 8cm, height: 2cm, fill: luma(220))
]

#cronograma-simples(
  atividades: ("Revisão", "Execução"),
  periodos: ("M1", "M2"),
  marcacoes: ((true, false), (false, true)),
)

#recursos(itens: ("Servidor", "Licença"))
