"""
glyph_dsl.py
AI_Memory_Core | Glyphic Codex DSL Parser
==========================================

Implements the EBNF grammar from LIB-CODEX-003. Parses glyph
expressions into an AST and translates them into Python function-call
form for downstream dispatch.

LOCAL ONLY — pure parsing, no execution, no I/O.

Advances the Codex: ONTOLOGY → LIBRARY_DSL.

Grammar (EBNF):
    pipeline = chain , { "→" , chain } ;
    chain    = group | parallel | atom ;
    parallel = group , "|" , group ;
    group    = atom | "(" , pipeline , ")" ;
    atom     = glyph , [ "(" , pipeline , ")" ] ;
    glyph    = any single recognized glyph ;

Operators:
    →   sequential chain
    |   parallel branches
    ( ) grouping / nesting
    ↔   mirrored pair (semantic, not parsed structurally)

doc_id: GLYPH-DSL-001
zone:   GREEN
deps:   glyph_codex (GLYPH_TO_FUNCTION map)
"""

from __future__ import annotations
from typing import List, Optional, Union
from dataclasses import dataclass, field

from .glyph_codex import GLYPH_TO_FUNCTION


# ── AST NODE TYPES ──────────────────────────────────────────────────
@dataclass
class Atom:
    glyph:  str
    arg:    Optional["Pipeline"] = None         # for 🔄(📊) etc.

    def to_function(self) -> str:
        fn = GLYPH_TO_FUNCTION.get(self.glyph, f"unknown({self.glyph!r})")
        if self.arg is not None:
            return f"{fn[:-2] if fn.endswith('()') else fn}({self.arg.to_function()})"
        return fn


@dataclass
class Parallel:
    left:  "Group"
    right: "Group"

    def to_function(self) -> str:
        return f"parallel({self.left.to_function()}, {self.right.to_function()})"


@dataclass
class Group:
    inner: Union[Atom, "Pipeline", Parallel]

    def to_function(self) -> str:
        return self.inner.to_function()


@dataclass
class Pipeline:
    chains: List[Union[Atom, Group, Parallel]] = field(default_factory=list)

    def to_function(self) -> str:
        if len(self.chains) == 1:
            return self.chains[0].to_function()
        return " → ".join(c.to_function() for c in self.chains)


# ── TOKENIZER ───────────────────────────────────────────────────────
# Operators and structural characters
OPERATORS = {"→", "|", "(", ")", "↔"}
WHITESPACE = {" ", "\t", "\n", "\r"}


def tokenize(source: str) -> List[str]:
    """Split source into glyph tokens + operators. Skips whitespace."""
    tokens: List[str] = []
    i = 0
    while i < len(source):
        ch = source[i]
        if ch in WHITESPACE:
            i += 1
            continue
        if ch in OPERATORS:
            tokens.append(ch)
            i += 1
            continue
        # Variation selector handling: combine emoji with following VS-16 / ZWJ
        glyph = ch
        j = i + 1
        while j < len(source) and source[j] in ("️", "‍"):
            glyph += source[j]
            j += 1
            # ZWJ-joined emoji: include the next char too
            if source[j - 1] == "‍" and j < len(source):
                glyph += source[j]
                j += 1
        tokens.append(glyph)
        i = j
    return tokens


# ── PARSER ──────────────────────────────────────────────────────────
class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens: List[str]):
        self.tokens = tokens
        self.pos    = 0

    def peek(self) -> Optional[str]:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self) -> str:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse_pipeline(self) -> Pipeline:
        """pipeline = chain , { ("→" | implicit) , chain } ;
        Implicit sequential: when next token is a glyph (not an operator
        and not a closing paren), treat as if "→" appeared. This handles
        bare-concat form like 💠🔺🌀🧊."""
        chains = [self.parse_chain()]
        while True:
            nxt = self.peek()
            if nxt == "→":
                self.consume()
                chains.append(self.parse_chain())
            elif nxt is not None and nxt not in {"|", ")", "↔"}:
                # implicit sequential
                chains.append(self.parse_chain())
            else:
                break
        return Pipeline(chains)

    def parse_chain(self):
        """chain = group | parallel | atom ;"""
        left = self.parse_group_or_atom()
        if self.peek() == "|":
            self.consume()
            right = self.parse_group_or_atom()
            return Parallel(
                left=left if isinstance(left, Group) else Group(left),
                right=right if isinstance(right, Group) else Group(right),
            )
        return left

    def parse_group_or_atom(self):
        if self.peek() == "(":
            self.consume()
            pipe = self.parse_pipeline()
            if self.peek() != ")":
                raise ParseError(f"Expected ')' at pos {self.pos}")
            self.consume()
            return Group(pipe)
        return self.parse_atom()

    def parse_atom(self) -> Atom:
        """atom = glyph , [ "(" , pipeline , ")" ] ;"""
        if self.pos >= len(self.tokens):
            raise ParseError("Unexpected end of input")
        glyph = self.consume()
        if glyph in OPERATORS:
            raise ParseError(f"Unexpected operator '{glyph}' at pos {self.pos}")
        # Optional argument
        if self.peek() == "(":
            self.consume()
            arg = self.parse_pipeline()
            if self.peek() != ")":
                raise ParseError(f"Expected ')' at pos {self.pos}")
            self.consume()
            return Atom(glyph=glyph, arg=arg)
        return Atom(glyph=glyph)


def parse(source: str) -> Pipeline:
    """Parse a glyph-DSL source string into a Pipeline AST."""
    tokens = tokenize(source)
    if not tokens:
        return Pipeline([])
    parser = Parser(tokens)
    pipe   = parser.parse_pipeline()
    if parser.pos < len(parser.tokens):
        raise ParseError(
            f"Unconsumed tokens after parse: {parser.tokens[parser.pos:]}"
        )
    return pipe


def translate(source: str) -> str:
    """One-shot: glyph DSL source → Python function-call form."""
    return parse(source).to_function()


# ── INTROSPECTION / DEMO ────────────────────────────────────────────
if __name__ == "__main__":
    samples = [
        "📥 → ⚙️ → 📤",
        "📥 → 💾 → 🔗 → 📤",
        "❓ → 🔄(📊) → 💬",
        "(📥 🔗 💾) | ⚙️ → ✅",
        "💠🔺🌀🧊",
        "🥥 → ⭕ → 🔸 → 🧊(🌀)",
    ]
    for s in samples:
        print(f"  IN : {s}")
        try:
            out = translate(s)
            print(f"  OUT: {out}")
        except ParseError as e:
            print(f"  ERR: {e}")
        print()
