# Imprime a arvore do parser Python do Lumina no mesmo formato de lib/lumina_parse.ofs (analisa).
# Uso: python3 -I tests/dump_ast.py RAIZ_DO_LUMINA ARQUIVO.lm
# Erro de lexing ou de parse vira "ERRO<TAB>mensagem<TAB>linha<TAB>coluna" e a analise para.
import sys

raiz, caminho = sys.argv[1], sys.argv[2]
sys.path.insert(0, raiz)
from lumina.lexer.lexer import Lexer  # noqa: E402
from lumina.lexer.tokens import TokenType  # noqa: E402
from lumina.errors import LuminaError  # noqa: E402
from lumina.parser.parser import Parser  # noqa: E402
from lumina.ast.expressions import (  # noqa: E402
    NumberExpr, BoolExpr, StringExpr, NoneExpr, NilExpr, VariableExpr, ArrayExpr,
    TupleExpr, UnaryExpr, BinaryExpr, ChainedComparisonExpr, AddressOfExpr, DerefExpr,
    PropagateExpr, CallExpr, MemberExpr, IndexExpr, SliceExpr, CastExpr,
)
from lumina.ast.statements import AssignStmt, CompoundAssignStmt, VarDecl  # noqa: E402


def esc(v):
    return v.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")


def lista(itens):
    return "[" + " ".join(d(i) for i in itens) + "]"


def d(n):
    if n is None:
        return "None"
    if isinstance(n, NumberExpr):
        return f"(Num {n.value})"
    if isinstance(n, BoolExpr):
        return f"(Bool {'True' if n.value else 'False'})"
    if isinstance(n, StringExpr):
        return f'(Str "{esc(n.value)}")'
    if isinstance(n, NoneExpr):
        return "(None)"
    if isinstance(n, NilExpr):
        return "(Nil)"
    if isinstance(n, VariableExpr):
        return f"(Var {n.name} {n.line} {n.col})"
    if isinstance(n, ArrayExpr):
        return f"(Arr {lista(n.elements)})"
    if isinstance(n, TupleExpr):
        return f"(Tuple {lista(n.elements)})"
    if isinstance(n, UnaryExpr):
        return f"(Un {n.op} {d(n.val)})"
    if isinstance(n, BinaryExpr):
        return f"(Bin {n.op} {d(n.left)} {d(n.right)})"
    if isinstance(n, ChainedComparisonExpr):
        return f"(Chain [{' '.join(n.ops)}] {lista(n.operands)})"
    if isinstance(n, AddressOfExpr):
        return f"(Addr {d(n.val)})"
    if isinstance(n, DerefExpr):
        return f"(Deref {d(n.val)})"
    if isinstance(n, PropagateExpr):
        return f"(Prop {d(n.val)})"
    if isinstance(n, CastExpr):
        return f"(Cast {d(n.expr)} {n.target_type})"
    if isinstance(n, CallExpr):
        pos = n.args
        if n.is_method:
            pos = n.args  # o receptor ja e o primeiro argumento (como no parser)
        kws = "[" + " ".join(f"(kw {nome} {d(e)})" for nome, e in n.kwargs) + "]"
        return f"(Call {'True' if n.is_method else 'False'} {d(n.callee)} {lista(pos)} {kws})"
    if isinstance(n, MemberExpr):
        return f"(Member {n.member} {'True' if n.is_safe else 'False'} {d(n.obj)})"
    if isinstance(n, IndexExpr):
        return f"(Index {d(n.array)} {d(n.index)})"
    if isinstance(n, SliceExpr):
        return f"(Slice {d(n.array)} {d(n.start)} {d(n.end)})"
    if isinstance(n, AssignStmt):
        return f"(Assign {d(n.target)} {d(n.value)})"
    if isinstance(n, CompoundAssignStmt):
        return f"(AugAssign {n.op} {d(n.target)} {d(n.value)})"
    if isinstance(n, VarDecl):
        return f"(VarDecl {n.name} {d(n.value)})"
    raise SystemExit(f"no-subset: {type(n).__name__}")


def main():
    with open(caminho, encoding="utf-8", newline="") as f:
        src = f.read()
    lx = Lexer(src, caminho)
    try:
        toks = lx.tokenize()
    except SyntaxError as e:
        lx_msg = str(e).split(": ", 1)[-1]
        sys.stdout.write(f"ERRO\t{esc(lx_msg)}\t{lx.line}\t{lx.col}\n")
        return
    toks = [t for t in toks if t.type != TokenType.COMMENT]
    p = Parser(toks, caminho, src)
    try:
        while True:
            while p.current_token() and p.current_token().type == TokenType.NEWLINE:
                p.pos += 1
            atual = p.current_token()
            if atual is None or atual.type == TokenType.EOF:
                break
            node = p.parse_statement()
            cur = p.current_token()
            prev = p.tokens[p.pos - 1]
            if not (prev.type == TokenType.NEWLINE or cur.type == TokenType.EOF):
                raise LuminaError("Esperado fim de linha", caminho, cur.line, cur.col)
            sys.stdout.write(d(node) + "\n")
    except LuminaError as e:
        sys.stdout.write(f"ERRO\t{esc(e.message)}\t{e.line}\t{e.col}\n")


main()
