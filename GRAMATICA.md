# Gramatica do lumina-parser (etapa 1: expressoes e atribuicoes)

Parser em OFS (`lib/lumina_parse.ofs`) do subconjunto de expressoes e atribuicoes do Lumina.
Pipeline: `lumina_lex.lex` (copia de `../lumina-lex-vm/lib/lumina_lex.ofs`) -> tokens -> `lumina_parse.analisa` -> arvore.
Referencia: `../Lumina/lumina/parser/expressions.py` (expressoes), `statements.py` (atribuicoes), `ast/`.

## Escopo desta etapa

Entra: literais, identificadores, parenteses, tuplas, listas, operadores unarios e binarios com a
precedencia do Python, comparacoes encadeadas, chamadas (posicionais e nomeadas), `|>`, acesso a campo,
chamada de metodo, `?.`, indice, fatia, `?` (propagacao), `as`, atribuicao, atribuicao composta e `:=`.

Fora desta etapa (ver "O que nao cobre"): declaracoes, `let`/`mut`/`const`, `fn`, `struct`, `if`,
`while`, `for`, `match`, `return`, blocos com indentacao, `$"..."`, lambdas, literal de struct `Nome { ... }`,
`comptime`, `quote:` e unquote com `~@`.

## Forma da saida

Uma linha por instrucao, em S-expressao canonica. A mesma forma e produzida pelo parser Python
(`tests/dump_ast.py`), e os testes comparam as duas. Valores escalares saem como texto cru; strings
saem com os escapes do lexer (`\\`, `\n`, `\t`, `\r`); bool sai como `True`/`False`; ausencia (fatia
sem limite) sai como `None`. Listas saem entre colchetes, separadas por espaco.

| No | Forma | Origem no Python |
|---|---|---|
| numero | `(Num 42)` | `NumberExpr` |
| bool | `(Bool True)` | `BoolExpr` |
| string | `(Str "texto")` | `StringExpr` |
| none / nil | `(None)` / `(Nil)` | `NoneExpr` / `NilExpr` |
| identificador | `(Var x linha coluna)` | `VariableExpr` |
| lista / tupla | `(Arr [e ...])` / `(Tuple [e ...])` | `ArrayExpr` / `TupleExpr` |
| unario | `(Un op e)` (`-`, `+`, `not`, `~`) | `UnaryExpr` |
| binario | `(Bin op e d)` | `BinaryExpr` |
| comparacao encadeada | `(Chain [op1 op2] [e1 e2 e3])` | `ChainedComparisonExpr` |
| endereco / deref / `?` | `(Addr e)` / `(Deref e)` / `(Prop e)` | `AddressOfExpr` / `DerefExpr` / `PropagateExpr` |
| cast | `(Cast e Tipo)` | `CastExpr` |
| chamada | `(Call False callee [pos] [(kw nome e)])` | `CallExpr` |
| metodo | `(Call True (Member nome False obj) [obj pos...] [kw])` | `CallExpr(is_method=True)` |
| campo | `(Member nome True\|False obj)` (True = `?.`) | `MemberExpr` |
| indice | `(Index e i)` | `IndexExpr` |
| fatia | `(Slice e inicio\|None fim\|None)` | `SliceExpr` |
| atribuicao | `(Assign alvo valor)` | `AssignStmt` |
| composta | `(AugAssign op alvo valor)` | `CompoundAssignStmt` |
| declaracao `:=` | `(VarDecl nome valor)` | `VarDecl` (walrus) |

Expressao sozinha numa linha sai como o proprio no (ex.: `(Var x 1 1)`).

## Gramatica (EBNF do subconjunto)

```
programa   = { NEWLINE } { instrucao NEWLINE? } EOF        (a instrucao deve terminar em NEWLINE ou EOF)
instrucao  = IDENT ":=" expr
           | expr [ "=" expr | op_comp expr ]
op_comp    = "+=" | "-=" | "*=" | "/=" | "&=" | "|=" | "^="

expr       = logico { "|>" IDENT }                          (vira Call com o lado esquerdo como 1o argumento)
logico     = bor { ("&&" | "||" | "and" | "or") bor }
bor        = bxor { "|" bxor }                              (para antes de "|>")
bxor       = band { "^" band }
band       = cmp { "&" cmp }                                (para antes de "&&")
cmp        = shift { cmp_op shift }                         (1 operador: Bin; 2 ou mais: Chain)
cmp_op     = "==" | "!=" | "<" | ">" | "<=" | ">=" | "in"
shift      = rng { ("<<" | ">>") rng }
rng        = soma { ".." soma }
soma       = termo { ("+" | "-") termo }
termo      = fator { ("*" | "/" | "%") fator }
fator      = ("-" | "+" | "not" | "~") fator
           | "&" fator
           | "*" fator posfixo
           | "~@" -> erro (so vale dentro de quote)
           | "[" [ expr { "," expr } ] "]"                  (sem posfixo)
           | ( NUMBER | FLOAT | STRING | "true" | "false" | "none" | "nil" | IDENT [ "(" args ")" ] | "(" tupla_ou_expr ")" ) posfixo
tupla_ou_expr = expr [ "," { expr "," } [ expr ] ]        (virgula final aceita: (a,) e tupla de 1; (a,,) e erro)
args       = [ arg { "," arg } ]    arg = IDENT ":" expr (nomeado) | expr (posicional; erro depois de nomeado)
posfixo    = { "[" indice | "." IDENT [ "(" args ")" ] | "?." IDENT [ "(" args ")" ] } [ "?" ] [ "as" IDENT ]
indice     = limite "]" | limite ".." [limite] "]" | ".." [limite] "]"
limite     = soma { cmp_op_simples soma }                    (sem "in")
```

## Diferencas e quirks herdados da referencia (mantidos de proposito)

- Lista literal nao aceita sufixo: `[1, 2][0]` e erro (o Python retorna `ArrayExpr` sem `parse_postfix`).
- Virgula final em lista nao e aceita: `[1,]` e erro. Em tupla, `(a,)` e aceita.
- `~` fora de quote e o NOT bit a bit unario, sem sufixo, igual ao `parse_tilde` do Python.
- `a b` em uma linha e erro (a instrucao precisa terminar em NEWLINE ou EOF); o Python aceita
  essa linha so porque o parser ja consome o NEWLINE opcional, e a mesma checagem e feita nos dois lados.
- `&&` e `||` viram `Bin` com o texto do operador (`&&`), e `and`/`or` com o texto da palavra.
- Comentarios (`#`, `/* */`) sao removidos antes do parse, nos dois lados.

## Erros

Formato: `ERRO<TAB>mensagem<TAB>linha<TAB>coluna`, e a analise para na primeira ocorrencia (as instrucoes
anteriores ja validas continuam na saida). Erro de lexing aparece sozinho, como no lexer.
A posicao e a do token atual no momento da falha, como no `consume()` do Python. As mensagens nao sao
iguais as do Python; os testes comparam tag, linha e coluna.

## O que nao cobre (honesto)

- Instrucoes de bloco e declaracao: `let`, `mut`, `const`, `fn`, `struct`, `enum`, `impl`, `trait`,
  `import`, `extern`, `if`, `while`, `for`, `match`, `switch`, `return`, `break`, `continue`, `defer`,
  `assert`, `test`, `bench`, `type`. Um `let` cai em "Token inesperado" na posicao dele.
- Lambdas `fn(...) => ...`, `match` como expressao, `comptime`, `quote:`, `$"..."`, literal de mapa.
- Literal de struct `Nome { campo: valor }`: o parser trata `Nome` como identificador e falha no `{`.
  O Python so faz isso fora de contexto `no_struct_literal` (condicoes de `if`/`while`).
- Indentacao: qualquer `INDENT`/`DEDENT` no meio de uma expressao e erro.
- Os limites do lexer valem aqui: identificadores ASCII mais bytes >= 128, e sem byte NUL no fonte.
- Nao ha checagem semantica (tipos, nomes definidos, aridade). O parser so produz a arvore.
- Nao ha recuperacao de erro: a primeira falha para a analise.
- Alem do corpus de `tests/casos`, nao ha teste contra os exemplos completos do Lumina, que usam
  as construcoes acima.

## Como rodar

```bash
bash tests/run.sh                       # paridade com o Python (usa ../Lumina)
bash tests/run.sh /caminho/para/Lumina
LEX_FILE=arquivo.lm /usr/bin/ofs run tools/ast_dump.ofs
```
