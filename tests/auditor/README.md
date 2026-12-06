# Kit do auditor ABNTyp

Ferramentas reaproveitáveis para auditar a conformidade do ABNTyp com as normas ABNT
sem reescrever scripts a cada sessão. Tudo o que o kit gera (Typst, fontes, PDFs,
árvores exportadas) vai para `~/.cache/abntyp-auditor`, **fora do repositório**:
rodar o kit não grava nada nas pastas do usuário.

## Início de sessão (VM do Cowork é zerada a cada sessão)

```bash
cd ~/mnt/ABNTypst                              # raiz do repositório
bash tests/auditor/preparar.sh                 # Typst 0.14.2 (mínimo do pacote) + 0.15.1, fontes, pdfplumber (~30 s)
python3 tests/auditor/rodar_casos.py --suite   # linha de base (suíte + casos-limite, 2 versões)
```

`preparar.sh 0.15.1 0.14.2` instala outras versões; a primeira vira o padrão. O `compiler` mínimo do
pacote é 0.14.0 (typst.toml): não audite em 0.13.

## Ferramentas

| Script | Para quê | Exemplo |
|---|---|---|
| `medir.py` | Medir um `.typ` (compila) ou `.pdf`: linhas com fundo, Δ, Δ/t, x0/x1 em cm; número de página; margens; caracteres (– — -); fontes; `-m refs`: texto com estilo (`«I:…»` itálico, `«B:…»` negrito, espaços como no PDF) | `medir.py examples/tcc-exemplo.typ -p 12 --grep 'Figura\|Fonte'` |
| `rodar_casos.py` | Matriz versões × {anverso, frente-verso} × {paginacao auto, todas} × `pagina-inicial`, com verificações automáticas; referências e chamadas em cada versão; `--raiz` audita uma cópia | `rodar_casos.py --typst 0.14.2` |
| `comparar.py` | Efeitos colaterais entre dois commits (ou commit × pasta de trabalho) em todos os exemplos e testes | `comparar.py --de dc6d640` |
| `sombreamento.py` | Qual definição cada nome de `lib.typ` entrega ao usuário (imports com `*` sombreiam) | `sombreamento.py citar-anos` |
| `fontes.py` | (chamado pelo `preparar.sh`) Liberation Serif/Sans renomeadas para Times New Roman/Arial: mesma métrica, sem fonte reserva | — |
| `casos/casos-limite.typ` | Documento com os casos que já pegaram regressões; parâmetros por `--input` | `medir.py tests/auditor/casos/casos-limite.typ --input frente-verso=true -m cabecalho` |
| `casos/referencias-6023.typ` + `.bib` | 21 obras e 7 chamadas que pegaram defeitos na auditoria da 6023 (e regressões da 10520) | `medir.py tests/auditor/casos/referencias-6023.typ -m refs --grep 'COSTA'` |

Todos aceitam `-h`. Para usar outra versão: `--typst 0.15.1` (`medir.py`, `rodar_casos.py`)
ou o caminho do binário (`comparar.py --typst ~/.cache/abntyp-auditor/bin/typst-0.15.1`).

## Referências calibradas

- `fundo` = `bottom` do pdfplumber = linha de base + descendente (~2,6 pt em 12 pt).
  Diferenças de `fundo` entre linhas **do mesmo corpo** são exatas.
- Δ/t (Δ dividido pelo corpo): **1,150** espaço simples; **1,725** espaço 1,5;
  **3,450** uma linha de 1,5 em branco. Em 12 pt: 13,8 / 20,7 / 41,4 pt; em 10 pt: 11,5 pt simples.
- Página A4 = 21,00 × 29,70 cm. Número de página: 10 pt, x1 = 19,00 cm (anverso);
  em frente-verso, páginas pares com x0 = 2,00 cm. Topo do número ≈ 1,8 cm.
- O Typst deixa hífen e pontuação "pendurados" além da margem direita (até ~0,1 cm):
  não é desvio de margem.
- Aviso "unknown font family: times" é esperado (nome reserva na lista de fontes).

## O que `rodar_casos.py` verifica

| ID | Verificação | Base |
|---|---|---|
| `papel` | A4 | NBR 14724 5.1 |
| `pag-*` | Contagem a partir da folha de rosto (`pagina-inicial`); nada numerado antes da 1ª página visível (`auto`: 1ª seção; `todas`: folha de rosto); posição do número | NBR 14724 5.3 |
| `margem` | Texto dentro das margens do lado correspondente ao número (anverso 3/2 cm; verso 2/3 cm) | NBR 14724 5.1 |
| `entrelinha-*` | Parágrafo em 1,5; nota de rodapé em simples | NBR 14724 5.2 |
| `fig-*` | Título acima, em simples, começando na borda da ilustração e sem ultrapassá-la; título, ilustração e Fonte na mesma página; Fonte alinhada à ilustração | NBR 14724 5.8 + decisão de projeto (commit c036dff) |
| `tab-*` | Tabela de várias páginas: (continua)/(continuação)/(conclusão), cabeçalho repetido, Fonte na última página | NBR 14724 5.9 → normas tabulares do IBGE |
| `fig-fonte-nota`, `ordem-numeracao` | **ATENÇÃO** (pede julgamento): espaçamento Fonte→Nota; flutuante numerado fora da ordem de leitura | — |

### Referências e chamadas (`casos/referencias-6023.typ`, uma compilação por versão)

| ID | Nível | Verificação | Base |
|---|---|---|---|
| `latim-italico` | FALHA | *et al.*, *S. l.*, *s. n.* em itálico na lista, nas chamadas e nas funções `ref-*` | exemplos da 6023 (todas as ocorrências do PDF oficial em itálico); 10520 |
| `espaco-duplo`, `colchetes`, `s-l-ponto` | FALHA | sem espaço duplo; `[` e `]` em mesmo número; `S. l.` com ponto | 6023 8.4.4, 8.5.6 |
| `chamada-vazia` | FALHA | nada de `(… ; )`, `; ;`, `, )` | — |
| `evento-sem-nome`, `relatorio-instituicao` | FALHA | `@inproceedings` sem evento não gera `In: <ano>`; `@report` não põe a instituição antes do título | 6023 7.4, 7.8 |
| `10520-6.1.7` | FALHA | `#citar-anos()` dá `(Souza, 2001, 2002)`: autor uma vez, datas separadas por vírgula | 10520 6.1.7 |
| `10520-6.1.7-csl` | ATENÇÃO | `@a @b` do mesmo autor dá `(Souza, 2001; Souza, 2002)`: limitação aceita (ver Decisões) | 10520 6.1.7 |
| `10520-6.1.8` | FALHA | autores diferentes na mesma chamada separados por `; ` | 10520 6.1.8 |
| `10520-6.1.6`, `-grupo` | FALHA | letras a, b na ordem da lista e dentro da chamada; o caso cita Zebra **antes** de Abelha | 10520 6.1.6 ("conforme a lista de referências") |
| `2025-doi`, `2025-e-localizacao`, `2025-suplemento` | FALHA | `DOI: 10…` com dois-pontos; `eid = {e03304}` → `v. 52, e03304, 2018.` (zero preservado, sem prefixo); suplemento após a data | 6023:2025 7.2.2, 7.7.4, 7.7.6 |
| `artigo-type`, `tese-tipo` | FALHA | `type` de `@article` não vaza para o lugar da página; tese mostra `Tese (Doutorado em …) – Instituição` | 6023:2025 7.1.2 |
| `data-provavel-*` | FALHA | `date = {2020?}` → `[2020?]` na lista e na chamada | 6023 8.6.1.3 |
| `s-d-forma`, `s-d-ausente` | FALHA | data ausente sai exatamente *[s. d.]* (itálico, com espaço), na lista e na chamada | decisão do usuário (ver Decisões) |
| `6023-9.1-titulo` | ATENÇÃO | mesmo autor e ano: título em ordem alfabética. Conflita com 6.1.6 enquanto o Typst der letras pela ordem de citação | 6023 9.1 |
| `data-aproximada`, `year-incerto` | ATENÇÃO | `2019~` deveria dar `[ca. 2019]`; `year = {2020?}` perde o `?` | 6023 8.6.1.3 |
| `6023-8.1.4-sem-autor` | ATENÇÃO | obra sem autor: 1ª palavra do título em maiúsculas (é "deve"; o CSL não consegue; contorno documentado: o usuário escreve em MAIÚSCULAS no `.bib`) | 6023 6.7, 8.1.4 |

Quando uma decisão sair, promova a ATENÇÃO correspondente a FALHA (com o valor decidido).

### Decisões e limitações conhecidas (leia antes de propor mudança em citação/referência)

Cada sessão do auditor começa sem memória das anteriores. O que já foi decidido fica aqui,
para não ser "corrigido" de novo.

| Tema | Decisão | Por quê | Desde |
|---|---|---|---|
| `collapse="year"` nos 4 CSL | **Removido de propósito.** Não reintroduzir | No hayagriva, `cite-group-delimiter=", "` vale também entre autores diferentes: `(Costa, 2010, Moura, 2009)` quebra a 10520 6.1.8. Sem o delimitador, sai `(Souza, 2001; 2002)` (errado), e obra sem data no grupo gera chamada vazia `(Aznar, 1957, )` | 664caf7 |
| 10520 6.1.7 (mesmo autor, anos diferentes) | Atendida por `#citar-anos(<a>, <b>)`; `@a @b` fica como limitação | consequência da linha acima | auditoria 10520 |
| Ordem por título, mesmo autor e ano (6023 9.1) | **Não aplicada** (chave de título revertida) | O Typst dá as letras a/b pela ordem de citação, não pela lista; com a chave, a lista mostra 2010b antes de 2010a e viola a 10520 6.1.6 ("conforme a lista"), que salta mais aos olhos | bedbe7d |
| Título sem autor (6023 8.1.4) | Contorno: 1ª palavra em MAIÚSCULAS no `.bib` | CSL 1.0 não põe só a 1ª palavra (com artigo/monossílabo, 8.2.1) em maiúsculas | documentado em `bibliography.typ` |
| Data provável | Só `date = {2020?}` funciona; `year = {2020?}` perde o `?`; `date = {2019~}` sai `[2019?]` em vez de `[ca. 2019]` | `is-uncertain-date` do hayagriva não distingue aproximado de incerto | 664caf7 |
| `[s. d.]` | **Mantido** como marcador visível, em itálico; a documentação orienta `date = {1993?}` | Decisão do usuário (2026-12-06): forma mais difundida no Brasil. A 6023:2018/2020 não o prevê (8.6.1.3 exige ano estimado), e o CSL não pode inventar um ano | 2026-12-06 |
| Edição da norma | Auditoria refeita contra a **6023:2025** (texto por OCR em `ABNT/NBR-6023-2025.md`). Mudou e afeta o ABNTyp: `DOI:` com dois-pontos, e-localização, suplemento após a data. Não afeta: ISSN complementar, cidade de evento opcional, jurisprudência (manual). Anexo B: *ca.*, *et al.*, *s. l.*, *s. n.* em itálico; saiu `Supl.` | 2026-12-06 |
| e-localização | `eid = {e03304}` no `.bib`: `abnt-bibliography()` reescreve `eid` → `type` (CSL `genre`, literal) só em `@article`, neutralizando um `type` prévio. Limitação: a reescrita é textual; `, type =`/`, eid =` **dentro do valor** de outro campo é alterado | hayagriva descarta `eid` e tira zeros de `pages`/`number` | 2026-12-06 |
| Versão mínima | `compiler = "0.14.0"` | No 0.13 o hayagriva não repassa `type` → `genre`: sumiam a e-localização e o tipo de tese (7.1.2) | 2026-12-06 |

Antes de propor mudança em CSL: rode `rodar_casos.py` também numa cópia com a proposta
(`--raiz`) e confira as verificações **vizinhas**, não só a que a proposta corrige.
Para validar a verificação de uma proposta: `rsync -a --exclude .git ~/mnt/ABNTypst/ ~/copia/`,
altere a cópia e rode `rodar_casos.py --raiz ~/copia`. As verificações foram conferidas
contra o commit 989f478 (dispara as 10 FALHAs) e contra uma cópia com `collapse="year"`
restaurado (passa 6.1.7 e reabre `chamada-vazia`).

Para um caso novo: acrescente um trecho com um texto `MARCA-...` em `casos-limite.typ`
e a verificação correspondente em `verificar()`. Confira que a verificação **falha**
quando deveria (troque o valor esperado e rode), para não criar um teste que sempre passa.

## Método da auditoria (resumo)

1. **Norma**: o texto está nos documentos do Projeto. Só as páginas de EXEMPLO precisam
   ser vistas como imagem: copie o PDF para o contêiner (`device_stage_files`) e rasterize
   **uma página por vez**, 80–100 dpi (`pdftoppm -f N -l N -r 90 -png`). Atenção ao
   caractere exato (– U+2013 vs. — U+2014: `medir.py -m chars`); se a norma for
   inconsistente, prevalece o texto normativo.
2. **Força normativa**: separe "deve" / "recomenda-se" / "pode". Opcional não é não conformidade.
3. **Código**: leia os módulos de `src/` envolvidos na norma; para saber o que o usuário
   recebe de fato, `sombreamento.py <nome>`.
4. **Meça, não confie na leitura do código**: `medir.py` com `--grep`/`-p`.
5. **Casos-limite**: `rodar_casos.py` (todas as versões instaladas).
6. **Escopo cruzado**: `comparar.py --de <commit-anterior>` antes de aceitar qualquer mudança.
7. **Propostas**: teste numa cópia (`rsync -a --exclude .git ~/mnt/ABNTypst/ ~/copia/`),
   nunca na pasta do usuário. Nada é gravado nas pastas do usuário sem pedido explícito.
8. **Fim**: `rodar_casos.py --suite` sem falhas nas versões instaladas.

Cuidados na VM: `git` na pasta montada não consegue apagar arquivos de trava. Para
consultas, use `GIT_OPTIONAL_LOCKS=0 git status`; não rode `commit`, `checkout`,
`stash` ou `reset` ali sem permissão de exclusão.

## Economia de cota

- Uma norma por chat; se a auditoria for longa, divida (leitura da norma → lista de
  requisitos; confronto com o código; revisão do commit da outra IA) e abra cada parte
  num chat novo a partir do resumo da anterior.
- Saídas curtas: sempre `--grep`, `-p` ou `--max`; nunca despeje o PDF inteiro.
- Não reescreva ferramentas que já estão aqui; se faltar algo, estenda o kit.
- Imagens só das páginas de exemplo, uma por vez e em baixa resolução.

## Prompt para abrir uma auditoria

```markdown
# Auditoria — ABNT NBR [número:ano]
Repositório: ~/Downloads/2026/ABNTypst (git, branch main). Texto da norma: documento
"[nome]" do Projeto; PDF original em ~/Downloads/2026/ABNT (só para ver exemplos).
Você é o auditor independente; outra IA implementa. Siga tests/auditor/README.md
(kit, método, referências calibradas, economia de cota).
[OPCIONAL: relatório da outra IA + hash do commit.]

Tarefa: confrontar a implementação com a norma, partindo da premissa de que há erros.
Prioridade: requisitos "deve"; depois "recomenda-se"; "pode" só se sobrar margem.

Resposta: veredito; tabela de achados (ID, gravidade, seção, problema, evidência
MEDIDA); o que está conforme (com medida); correções propostas e testadas; o que
depende de outra norma ou de decisão minha (separando fato de juízo de valor).
```
