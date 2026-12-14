// Ajustes do texto que o CSL/hayagriva gera e que a NBR 6023 e a NBR 10520
// pedem de outro jeito. Aplicados às citações (`show cite`) e à lista de
// referências (`abnt-bibliography`).

// "and others" do .bib: o hayagriva o trata como um autor chamado "others"
// ("SILVA, J.; OTHERS." / "(Silva; Others, 2020)"). A NBR 6023 8.1.1.2 e a
// NBR 10520 6.1.2 pedem "et al." depois do primeiro autor.
#let _re-et-al-lista = regex("; OTHERS\.?")
#let _re-et-al-chamada = regex("[\p{L}'\-]+(?:; [^;()]+?)*; Others\b|[\p{L}'\-]+(?:, [\p{L}'\-]+)* e Others\b")

// Intervalo de meses ("jan./abr. 2014", NBR 6023 8.11.3): o hayagriva só guarda
// uma data. Convenção do abntyp: a data no .bib é o mês inicial e o campo
// `note` traz "mês final: abr.".
#let _re-meses = regex("(\p{Ll}+\.?) (\d{4}[a-z]?)\. mês final: (\p{Ll}+\.?)\.?")

// Endereço com trecho longo sem "/" ("...Mant.pdf&Expires=...&Signature=McL...")
// não tem onde quebrar e passa da margem: dentro de links, trecho sem "/" de
// 24 ou mais caracteres ganha pontos de quebra invisíveis a cada 12.
#let _re-trecho-longo = regex("[^\s/\u{200b}]{24,}")

#let ajustes-abnt(body) = {
  show link: it => {
    show _re-trecho-longo: t => t.text.clusters().chunks(12).map(c => c.join()).join(sym.zws)
    it
  }
  show _re-et-al-lista: [ #emph[et al.]]
  show _re-et-al-chamada: it => {
    let primeiro = it.text.split(regex("[;,]| e Others")).first().trim()
    [#primeiro #emph[et al.]]
  }
  show _re-meses: it => {
    let c = it.text.match(_re-meses).captures
    c.at(0) + "/" + c.at(2) + " " + c.at(1) + "."
  }
  body
}
