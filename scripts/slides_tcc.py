"""Gera apresentacao/slides_tcc.pptx (storytelling em inicio, meio e fim). Uso: python scripts/slides_tcc.py"""
import math
import os
import re

from PIL import Image
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "apresentacao", "img")
OUT = os.path.join(ROOT, "apresentacao", "slides_tcc.pptx")
FONT = "Calibri"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
ACCENT = RGBColor(0xD9, 0x82, 0x2B)
TEAL = RGBColor(0x2E, 0x7D, 0x7A)
RED = RGBColor(0xB0, 0x3A, 0x2E)
BLUE = RGBColor(0x2E, 0x6D, 0xA4)
TEXT = RGBColor(0x26, 0x26, 0x26)
GREY = RGBColor(0x6B, 0x6B, 0x6B)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
SAND = RGBColor(0xFB, 0xEE, 0xDD)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xC9, 0xD2, 0xDD)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
LAYOUT_TITLE, LAYOUT_BLANK = prs.slide_layouts[5], prs.slide_layouts[6]
warnings: list[str] = []
state = {"n": 0}


def plain(t: str) -> str:
    return t.replace("**", "")


def runs(p, text, size, color=TEXT, bold=False, italic=False):
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        strong = part.startswith("**") and part.endswith("**")
        r = p.add_run()
        r.text = part[2:-2] if strong else part
        r.font.size, r.font.name, r.font.italic = Pt(size), FONT, italic
        r.font.bold = bold or strong
        r.font.color.rgb = color


def need_height(texts, size, width_in, gap_pt=0.0, indent_in=0.0):
    cpl = max(1.0, (width_in - indent_in) * 72 / (size * 0.5))
    lines = sum(max(1, math.ceil(len(plain(t)) / cpl)) for t in texts)
    return (lines * size * 1.2 + gap_pt * len(texts)) / 72


def check(label, texts, size, w, h, gap_pt=0.0, indent_in=0.0):
    need = need_height(texts, size, w, gap_pt, indent_in)
    if need > h + 0.05:
        warnings.append(f"slide {state['n']}: {label} precisa de {need:.2f} in e tem {h:.2f} in")


def textbox(slide, x, y, w, h, text, size=18, color=TEXT, bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    runs(p, text, size, color, bold, italic)
    check(text[:30], [text], size, w, h)
    return tb


def bullets(slide, items, x, y, w, h, size=20, color=TEXT, gap=9):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.3))))
        pPr.set("indent", str(-int(Inches(0.3))))
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
        runs(p, text, size, color)
    check("lista", items, size, w, h, gap, 0.3)
    return tb


def shape(slide, kind, x, y, w, h, fill=LIGHT, line=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def box(slide, x, y, w, h, fill=LIGHT, line=None, rounded=True):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, x, y, w, h, fill, line)
    if rounded:
        s.adjustments[0] = 0.06
    return s


def callout(slide, x, y, w, h, big, small, color=NAVY, big_size=30, small_size=14, fill=LIGHT):
    box(slide, x, y, w, h, fill)
    shape(slide, MSO_SHAPE.RECTANGLE, x, y + 0.12, 0.07, h - 0.24, color)
    textbox(slide, x + 0.25, y + 0.12, w - 0.4, big_size * 1.25 / 72, big, big_size, color, True)
    textbox(slide, x + 0.25, y + 0.2 + big_size * 1.25 / 72, w - 0.4, h - 0.3 - big_size * 1.25 / 72, small, small_size, TEXT)


def picture(slide, name, x, y, w, h, align="center"):
    path = os.path.join(IMG, name)
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    slide.shapes.add_picture(path, Inches(px), Inches(y), Inches(pw), Inches(ph))
    return pw, ph


def table(slide, rows, x, y, col_w, row_h, size=14, header=True, fills=None, first_bold=True):
    n, m = len(rows), len(rows[0])
    gt = slide.shapes.add_table(n, m, Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * n))
    tbl = gt.table
    tbl._tbl.tblPr.set("bandRow", "0")
    tbl._tbl.tblPr.set("firstRow", "1" if header else "0")
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.09)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            head = header and i == 0
            p = c.text_frame.paragraphs[0]
            c.text_frame.word_wrap = True
            runs(p, val, size, WHITE if head else TEXT, bold=head or (first_bold and j == 0))
            c.fill.solid()
            base = NAVY if head else (LIGHT if i % 2 == 0 else WHITE)
            c.fill.fore_color.rgb = (fills or {}).get((i, j), base)
    return gt


def new_slide(kicker, title, notes="", footer=True):
    s = prs.slides.add_slide(LAYOUT_TITLE)
    state["n"] += 1
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.68), Inches(12.1), Inches(0.9)
    tf = t.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    runs(p, title, 28, NAVY, True)
    if len(title) > 60:
        warnings.append(f"slide {state['n']}: título com {len(title)} caracteres")
    textbox(s, 0.6, 0.3, 9, 0.3, kicker.upper(), 12, ACCENT, True)
    shape(s, MSO_SHAPE.RECTANGLE, 0.6, 1.58, 12.1, 0.02, LINE)
    if footer:
        textbox(s, 0.6, 7.06, 8, 0.25, "Dependência da forma do cartão em repetição espaçada · Gabriel C. Ávila", 10, GREY)
        textbox(s, 11.9, 7.06, 0.8, 0.25, str(state["n"]), 10, GREY, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def column(slide, x, y, w, h, heading, items, size=15, color=NAVY):
    box(slide, x, y, w, h, LIGHT)
    textbox(slide, x + 0.25, y + 0.2, w - 0.5, 0.4, heading, 18, color, True)
    bullets(slide, items, x + 0.25, y + 0.8, w - 0.5, h - 0.95, size, TEXT, 8)


# ---------------------------------------------------------------- 1. título
s = prs.slides.add_slide(LAYOUT_BLANK)
state["n"] += 1
shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.45, 7.5, NAVY)
shape(s, MSO_SHAPE.RECTANGLE, 0.45, 0, 0.08, 7.5, ACCENT)
textbox(s, 1.1, 1.5, 11.2, 1.9, "Dependência da forma do cartão em repetição espaçada", 42, NAVY, True)
textbox(s, 1.1, 3.45, 11.2, 0.9, "Uma medida com variantes geradas por modelos de linguagem", 26, GREY)
textbox(s, 1.1, 4.9, 11.2, 0.4, "Gabriel Carvalho Ávila", 22, TEXT, True)
textbox(s, 1.1, 5.35, 11.2, 0.4, "Orientador: Prof. Dr. André Inácio Reis", 18, TEXT)
textbox(s, 1.1, 6.2, 11.2, 0.4, "Instituto de Informática · UFRGS · Ciência da Computação · Dezembro de 2026", 14, GREY)
s.notes_slide.notes_text_frame.text = (
    "Bom dia. Vou contar a história de um problema que quem estuda com Anki conhece bem, mas que ninguém tinha medido: "
    "o quanto a gente acerta um cartão pela cara dele, e não pelo conteúdo."
)

# ---------------------------------------------------------------- 2. contexto geral
s = new_slide(
    "Início · o contexto",
    "Estudo ativo com repetição espaçada",
    "Antes do problema, o contexto em poucas palavras. Quem estuda com flashcards tenta lembrar a resposta, em vez de só reler: é o estudo ativo. "
    "E revisa cada item em intervalos que crescem quando acerta: é a repetição espaçada. O Anki é um programa livre de flashcards que faz esse agendamento. "
    "Depois de cada revisão a pessoa diz como foi, com quatro botões, e o Anki define a próxima data.",
)
column(s, 0.6, 1.85, 3.95, 3.3, "Estudo ativo", [
    "Tentar lembrar a resposta, em vez de só reler",
    "Lembrar dá trabalho, e é isso que fortalece a memória",
], 17, TEAL)
column(s, 4.7, 1.85, 3.95, 3.3, "Repetição espaçada", [
    "Rever cada item em intervalos que **crescem** quando você acerta",
    "O que é difícil volta logo; o que já se sabe volta só meses depois",
], 17, ACCENT)
column(s, 8.8, 1.85, 3.9, 3.3, "Anki", [
    "Programa livre de **flashcards** que agenda as revisões",
    "Cartão **Básico** (pergunta e resposta) ou **Cloze** (texto com lacunas)",
], 17, NAVY)
box(s, 0.6, 5.45, 12.1, 1.3, SAND)
textbox(s, 0.9, 5.55, 5.3, 1.1, "Depois de cada revisão você diz como foi, e o Anki define a próxima data:", 18, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
for i, (label, color) in enumerate([("Again", RED), ("Hard", ACCENT), ("Good", TEAL), ("Easy", BLUE)]):
    px = 6.55 + i * 1.5
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, px, 5.85, 1.35, 0.55, color)
    textbox(s, px, 5.85, 1.35, 0.55, label, 16, WHITE, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 3. gancho
s = new_slide(
    "Início · o problema",
    "Você sabe a resposta ou conhece a cara do cartão?",
    "Começo com uma cena. Imagine um cartão que você já acertou vinte vezes. À esquerda, o cartão de sempre; à direita, o mesmo conteúdo com outra forma. "
    "Se você acerta o da esquerda e erra o da direita, o que foi que você aprendeu? Essa é a pergunta do trabalho.",
)
textbox(s, 0.9, 1.85, 5.5, 0.35, "Um cartão que você acertou 20 vezes", 16, GREY, True)
box(s, 0.9, 2.3, 5.5, 3.25, WHITE, LINE)
textbox(s, 1.2, 2.45, 4.9, 0.4, "Revolução Industrial", 20, NAVY, True, align=PP_ALIGN.CENTER)
ph = shape(s, MSO_SHAPE.RECTANGLE, 2.75, 2.95, 2.2, 0.85, RGBColor(0xD9, 0xE2, 0xEC), RGBColor(0x8A, 0x9B, 0xAB))
textbox(s, 2.75, 3.22, 2.2, 0.3, "imagem", 12, GREY, align=PP_ALIGN.CENTER)
bullets(s, ["País de origem: [...]", "Fonte de energia: [...]", "Setor pioneiro: [...]"], 1.3, 4.05, 4.7, 1.4, 20, TEXT, 4)
textbox(s, 7.0, 1.85, 5.5, 0.35, "O mesmo conteúdo, outra forma", 16, GREY, True)
box(s, 7.0, 2.3, 5.4, 3.25, WHITE, ACCENT)
bullets(
    s,
    ["Em que país começou a Revolução Industrial? [...]", "Que fonte de energia a impulsionou? [...]", "Qual setor foi o pioneiro? [...]"],
    7.3, 2.65, 4.8, 2.7, 19, TEXT, 12,
)
textbox(s, 6.45, 3.65, 0.5, 0.5, "≠", 30, ACCENT, True, align=PP_ALIGN.CENTER)
textbox(s, 0.9, 5.95, 11.5, 0.8, "Se você acerta o da esquerda e erra o da direita, o que foi que você aprendeu?", 24, NAVY, True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 3. contexto
s = new_slide(
    "Início · o contexto",
    "Para o agendador, acertar é acertar",
    "O Anki mostra cada cartão em intervalos que crescem a cada acerto. O agendador olha só o histórico de respostas. "
    "Para ele, acertar é acertar, tanto faz se você sabe o conteúdo ou só reconhece o cartão. Os valores do gráfico são ilustrativos.",
)
bullets(
    s,
    [
        "O Anki mostra cada cartão em intervalos que **crescem a cada acerto**",
        "O agendador decide só pelo **histórico de respostas**, não pelo texto do cartão",
        "Para ele, acertar é acertar: saber o conteúdo ou reconhecer a cara do cartão vale o mesmo",
    ],
    0.6, 1.95, 6.2, 4.5, 23, TEXT, 16,
)
textbox(s, 7.4, 1.95, 5.3, 0.3, "Intervalo até a próxima revisão (ilustrativo)", 14, GREY, italic=True)
heights = [0.35, 0.6, 0.95, 1.45, 2.1, 3.0]
labels = ["1 dia", "3 dias", "8 dias", "3 sem.", "2 meses", "5 meses"]
for i, (hh, lb) in enumerate(zip(heights, labels)):
    bx = 7.5 + i * 0.88
    shape(s, MSO_SHAPE.RECTANGLE, bx, 6.0 - hh, 0.68, hh, TEAL)
    textbox(s, bx - 0.1, 6.08, 0.88, 0.25, lb, 12, GREY, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 4. problema
s = new_slide(
    "Início · o problema",
    "O problema: o acerto vira reflexo à aparência do cartão",
    "Depois de dezenas de revisões a gente decora o formato, as primeiras palavras, onde ficam as lacunas. A comunidade do Anki chama isso de pattern matching, "
    "e a teoria da memória prevê que a recordação dependa das pistas do teste. Dei um nome ao fenômeno e uma forma de medi-lo.",
)
bullets(
    s,
    [
        "Depois de dezenas de revisões, a pessoa conhece o formato, as primeiras palavras e a posição das lacunas",
        "A comunidade do Anki chama isso de **pattern matching**",
        "A teoria prevê: o que se recorda depende das pistas do teste (Tulving e Thomson, 1973)",
        "O agendador não percebe a diferença: um acerto vale o mesmo nos dois casos",
    ],
    0.6, 1.9, 12.1, 3.5, 22, TEXT, 14,
)
box(s, 0.6, 5.35, 12.1, 1.3, SAND)
textbox(s, 0.9, 5.5, 11.5, 1.0, "**Dependência da forma do cartão (DFC)**: a queda de acerto quando o enunciado muda e o conteúdo exigido continua o mesmo", 24, NAVY, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 5. pergunta
s = new_slide(
    "Início · a pergunta",
    "Pergunta de pesquisa",
    "A pergunta é comparativa: os cartões que a pessoa acerta sempre perdem mais acerto, quando a forma muda, do que os outros? "
    "Resumo do que fiz: uma ferramenta, um estudo e um resultado. Não vou entrar em números agora; eles voltam nos resultados.",
)
box(s, 0.6, 1.9, 12.1, 1.75, NAVY)
textbox(
    s, 0.95, 2.05, 11.4, 1.45,
    "Cartões que o usuário acerta de modo consistente (**suspeitos**) perdem mais acerto, quando o enunciado muda, do que os demais (**controles**)?",
    26, WHITE, anchor=MSO_ANCHOR.MIDDLE,
)
column(s, 0.6, 4.0, 3.95, 2.7, "Ferramenta", ["DFC Probe: gera, valida, mostra e registra variantes dentro do Anki"], 17)
column(s, 4.7, 4.0, 3.95, 2.7, "Estudo", ["Um participante, 20 dias de revisão, 1.009 eventos válidos"], 17)
column(s, 8.8, 4.0, 3.9, 2.7, "Resultado", ["Variantes válidas e efeito na direção prevista, ainda inconclusivo pelo critério fixado"], 17)

# ---------------------------------------------------------------- 6. conceito: variante
s = new_slide(
    "Meio · conceitos",
    "Variante de mundo fechado",
    "Uma variante é o mesmo cartão com outra forma. 'Mundo fechado' quer dizer que a resposta esperada é a do cartão e está no texto dele: o modelo só reorganiza. "
    "Cada tipo muda uma dimensão da forma, e isso me deixa saber o que mudou quando o acerto cai.",
)
bullets(
    s,
    [
        "Mesmo assunto, **mesma resposta esperada**, outra forma",
        "A resposta está no próprio cartão: o modelo só reorganiza o que ele diz",
        "Cada tipo muda **uma dimensão**: palavras, ordem, palavras iniciais, formato ou imagem",
    ],
    0.6, 1.95, 5.3, 4.5, 21, TEXT, 14,
)
picture(s, "variantes-exemplo.png", 6.2, 1.9, 6.6, 4.4)
textbox(s, 6.2, 6.4, 6.6, 0.3, "Ficha de exemplo (inventada) e as cinco variantes", 12, GREY, italic=True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 7. conceito: DiD
s = new_slide(
    "Meio · conceitos",
    "Suspeitos, controles e diferença de diferenças",
    "O suspeito é o cartão que a pessoa acerta de modo consistente; o controle é o resto. Em cada revisão eu sorteio original ou variante. "
    "A diferença de diferenças tira do caminho a dificuldade da variante: se ela só fosse mais difícil, suspeitos e controles subiriam juntos.",
)
bullets(
    s,
    [
        "**Suspeito**: 5 ou mais respostas, nenhum lapso e última resposta Good ou Easy",
        "**Controle**: todos os outros cartões",
        "A cada revisão, sorteio 50/50: original ou variante",
        "**DiD** = (variante − original nos suspeitos) − (variante − original nos controles)",
        "Se a variante só fosse mais difícil, os dois grupos subiriam juntos e a DiD seria zero",
    ],
    0.6, 1.9, 6.4, 4.9, 19, TEXT, 11,
)
picture(s, "did-ilustracao.png", 7.3, 2.0, 5.5, 3.7)
textbox(s, 7.3, 5.8, 5.5, 0.3, "Ilustração com valores inventados", 12, GREY, italic=True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 8. trabalhos anteriores
s = new_slide(
    "Meio · trabalhos anteriores",
    "O que já existe e o que falta",
    "Há teoria que prevê o fenômeno, há trabalhos que geram variantes de problemas com IA e há ferramentas do Anki que reescrevem cartões. "
    "O que não encontrei foi alguém conferindo o que o modelo gera, registrando o que foi mostrado e medindo a diferença de acerto.",
)
column(s, 0.6, 1.85, 3.95, 3.75, "Teoria da memória", [
    "Especificidade da codificação (Tulving e Thomson)",
    "Novatos se guiam por traços de superfície (Chi et al.)",
    "A prática de recuperação transfere, menos para itens rearranjados (Pan e Rickard)",
], 15)
column(s, 4.7, 1.85, 3.95, 3.75, "Variantes geradas por IA", [
    "Versões de problemas de física geradas por LLM (Chen et al.; Liu et al.)",
    "Elas diferem em dificuldade e precisam de validação",
    "Questões de recuperação por LLM (An et al.)",
], 15)
column(s, 8.8, 1.85, 3.9, 3.75, "Ferramentas do Anki", [
    "Dynamic Cards: reescreve o cartão a cada revisão",
    "Reformulator: reescreve cartões em lote",
    "Tipos de nota com versões escritas à mão",
], 15)
box(s, 0.6, 5.8, 12.1, 0.85, NAVY)
textbox(s, 0.9, 5.85, 11.5, 0.75, "O que falta: conferir o que o modelo gera, registrar o que foi mostrado e medir a diferença de acerto", 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
textbox(s, 0.6, 6.72, 12.1, 0.25, "Sobre as ferramentas: descrições públicas, consultadas em novembro de 2026.", 11, GREY, italic=True)

# ---------------------------------------------------------------- 9. proposta: visão geral
s = new_slide(
    "Meio · a proposta",
    "DFC Probe: da nota do Anki ao evento registrado",
    "O DFC Probe tem três momentos. Antes da coleta, gero, valido e audito as variantes. Durante, o add-on sorteia e registra a cada revisão. "
    "Depois, a análise compara suspeitos e controles. Sem o add-on não haveria como mostrar a variante no meio da revisão nem sortear de forma reproduzível.",
)
picture(s, "fluxo-geral.png", 1.6, 1.8, 10.1, 4.5)
textbox(s, 0.6, 6.4, 12.1, 0.4, "**Antes:** gerar, validar e auditar · **Durante:** sortear e registrar · **Depois:** analisar", 19, NAVY, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 10. proposta: geração e validação
s = new_slide(
    "Meio · a proposta",
    "Variantes que passam por três filtros",
    "O modelo gera até quatro variantes por nota, só com o que o cartão diz. Depois um segundo modelo, o juiz, e regras lexicais conferem resposta, vazamento e redação. "
    "No fim, eu mesmo auditei cem variantes. À direita está uma saída real do gerador para um cartão inventado.",
)
steps = [
    ("1", "Geração", "Um LLM gera até 4 variantes por nota, só com o que o cartão diz"),
    ("2", "Validação", "Um segundo modelo (juiz) e regras lexicais conferem resposta, vazamento e redação"),
    ("3", "Auditoria", "Uma pessoa revisa 100 variantes, estratificadas por tipo"),
]
for i, (n, head, body) in enumerate(steps):
    y = 1.9 + i * 1.6
    box(s, 0.6, y, 5.5, 1.4, LIGHT)
    shape(s, MSO_SHAPE.OVAL, 0.8, y + 0.4, 0.6, 0.6, ACCENT)
    textbox(s, 0.8, y + 0.5, 0.6, 0.4, n, 20, WHITE, True, align=PP_ALIGN.CENTER)
    textbox(s, 1.65, y + 0.15, 4.2, 0.35, head, 18, NAVY, True)
    textbox(s, 1.65, y + 0.52, 4.3, 0.85, body, 14, TEXT)
textbox(s, 6.5, 1.85, 6.2, 0.3, "Exemplo de saída do gerador (cartão inventado)", 14, GREY, italic=True)
rows = [
    ["Original", "Qual organela celular é responsável pela produção de ATP na respiração celular aeróbia?"],
    ["paraphrase", "Que estrutura da célula realiza a síntese de ATP durante o processo de respiração aeróbia?"],
    ["reorder", "Durante a respiração celular aeróbia, a síntese de ATP ocorre em qual organela celular?"],
    ["reformat", "Na respiração celular aeróbia, a organela responsável pela geração de ATP é a: [lacuna]."],
    ["cue_swap", "Identifique a organela celular encarregada de produzir ATP no decorrer da respiração aeróbia."],
]
table(s, rows, 6.5, 2.25, [1.4, 4.8], 0.8, 13, header=False)

# ---------------------------------------------------------------- 11. proposta: add-on
s = new_slide(
    "Meio · a proposta",
    "Em cada revisão, o add-on decide o que mostrar",
    "A cada pergunta mostrada, o add-on verifica se o cartão é elegível e se a última revisão foi em outro dia. Se for, sorteia 50/50 com uma semente que fica registrada. "
    "O texto da variante aparece nos dois lados, e desfazer com Ctrl+Z mantém a mesma variante. Nenhuma nota é alterada.",
)
picture(s, "fluxo-exposicao.png", 0.6, 1.8, 5.6, 4.9)
bullets(
    s,
    [
        "Sorteio 50/50 com **semente guardada**: dá para refazê-lo e conferir",
        "O texto da variante aparece **nos dois lados** do cartão, com o template real do Anki",
        "Ctrl+Z mantém a variante: desfazer não serve para sortear de novo",
        "**Nenhuma nota é alterada**; qualquer erro devolve o cartão original",
        "Cada revisão vira um evento: braço, variante, resposta e estado do cartão",
    ],
    6.7, 1.95, 6.0, 4.8, 19, TEXT, 12,
)

# ---------------------------------------------------------------- 12. diferenciais
s = new_slide(
    "Meio · a proposta",
    "O que a ferramenta tem de diferente",
    "Comparei com o Dynamic Cards e o Reformulator pelas descrições públicas, sem testá-los. A diferença que importa para o trabalho é conferir o conteúdo, "
    "registrar o que foi mostrado e medir. Para quem usa fora do estudo, há ainda a geração em lote com prévia de custo e o fato de não alterar as notas. "
    "O Dynamic Cards é mais maduro como produto e gera durante o uso; a minha ferramenta exige gerar antes e ainda não está publicada.",
)
rows = [
    ["", "Dynamic Cards", "Reformulator", "DFC Probe"],
    ["Como gera", "Uma reescrita por revisão", "Scripts em lote", "Lote por baralho ou por cartão"],
    ["Confere o conteúdo", "Repete se o Cloze sai inválido", "Preserva lacunas e mídia", "Juiz, regras e auditoria humana"],
    ["Altera as notas", "Guarda em cache", "Sim, no lugar", "Não"],
    ["Registra o que mostrou", "Não consta", "Não consta", "Sim, com semente"],
    ["Mede o efeito", "Não consta", "Não consta", "Sim (DiD)"],
]
fills = {(i, 3): SAND for i in range(1, 6)}
fills[(0, 3)] = ACCENT
table(s, rows, 0.6, 1.9, [2.9, 3.0, 3.0, 3.2], 0.62, 15, fills=fills)
textbox(s, 0.6, 5.8, 12.1, 0.7, "Além disso: variantes para um **baralho inteiro**, com prévia do custo, e para um **cartão que já existe**", 19, NAVY, align=PP_ALIGN.CENTER)
textbox(s, 0.6, 6.6, 12.1, 0.3, "Fonte: descrições públicas do AnkiWeb e do GitHub, consultadas em novembro de 2026. As outras ferramentas não foram testadas.", 11, GREY, italic=True)

# ---------------------------------------------------------------- 13. uso livre
s = new_slide(
    "Meio · a proposta",
    "Variantes nos próprios cartões, fora do estudo",
    "Além do estudo, o add-on tem um modo livre: o usuário gera variantes para um baralho inteiro, vê a prévia do custo e confirma. "
    "As variantes ficam num banco pessoal e aparecem nas revisões com a chance que ele escolher. Foi testado com testes automáticos e num Anki isolado, mas ainda não com usuários.",
)
picture(s, "tela-configurar.png", 0.6, 1.85, 3.2, 3.85, align="left")
picture(s, "tela-lote.png", 4.0, 1.85, 3.2, 3.3, align="left")
bullets(
    s,
    [
        "Gera para um **baralho inteiro**, com prévia de quantas notas e de quanto vai custar (≈ US$ 0,003 por nota)",
        "Ou para um **cartão que você já tem**, sob demanda",
        "Você escolhe a chance, os baralhos, os tipos e se só os suspeitos entram",
        "As variantes ficam num banco pessoal: as notas **ficam intactas**",
        "A tecla x descarta uma variante ruim",
    ],
    7.7, 1.9, 5.0, 4.4, 18, TEXT, 11,
)
textbox(s, 0.6, 6.45, 12.1, 0.3, "Testado com testes automáticos e num Anki isolado; ainda não avaliado com usuários.", 13, GREY, italic=True)

# ---------------------------------------------------------------- 14. estudo
s = new_slide(
    "Meio · o estudo",
    "Como o estudo foi feito",
    "Um participante, estudante de vestibular, com coleção madura. Gerei variantes para 2.295 notas dele e ele estudou cerca de 40 cartões por dia durante 20 dias. "
    "Antes do primeiro sorteio, congelei hipóteses, definições e limiares num protocolo. Parei ao chegar a mil eventos válidos, como previsto.",
)
bullets(
    s,
    [
        "**1 participante**, estudante de vestibular, com coleção madura (≈ 28.900 notas)",
        "**2.295 notas** e **10.162 variantes** geradas e validadas",
        "Sessões diárias de ≈ 40 cartões, durante **20 dias**",
        "**1.009 eventos válidos** em 990 notas (630 de suspeitos e 379 de controles)",
        "Hipóteses, definições e limiares fixados em protocolo **antes do primeiro sorteio**",
    ],
    0.6, 1.9, 7.3, 4.9, 21, TEXT, 13,
)
callout(s, 8.4, 1.9, 4.3, 1.45, "10 pp", "DiD que consideramos relevante, fixada antes dos dados", ACCENT)
callout(s, 8.4, 3.55, 4.3, 1.45, "85%", "mínimo de variantes válidas na auditoria (H1)", TEAL)
callout(s, 8.4, 5.2, 4.3, 1.45, "≈ 1.000", "eventos válidos para encerrar a coleta", NAVY)

# ---------------------------------------------------------------- 15. resultados: ferramenta
s = new_slide(
    "Fim · resultados",
    "A ferramenta e as variantes funcionaram",
    "Primeiro resultado: a parte técnica funcionou. Noventa e quatro de cem variantes auditadas eram válidas, acima dos 85% que eu tinha fixado. "
    "O sorteio de todas as exposições foi refeito pela semente e coincidiu, e o participante marcou só 0,4% das variantes como ruins.",
)
callout(s, 0.6, 1.9, 2.95, 2.0, "94 de 100", "variantes válidas na auditoria (IC 95%: 87,5 a 97,2%)", TEAL, 28, 14)
callout(s, 3.7, 1.9, 2.95, 2.0, "10.162", "variantes para 2.295 notas, ≈ US$ 7,6 no total", NAVY, 28, 14)
callout(s, 0.6, 4.1, 2.95, 2.0, "1.054 de 1.054", "sorteios refeitos pela semente e iguais", TEAL, 24, 14)
callout(s, 3.7, 4.1, 2.95, 2.0, "0,4%", "variantes marcadas como ruins pelo participante", NAVY, 28, 14)
picture(s, "validacao-tipos.png", 6.9, 1.95, 5.9, 3.5)
textbox(s, 6.9, 5.55, 5.9, 0.6, "Variantes válidas por tipo: validação automática (azul) e auditoria humana (laranja)", 12, GREY, italic=True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 16. resultados: células
s = new_slide(
    "Fim · resultados",
    "Só nos suspeitos a variante aumenta a falha",
    "Esse é o resultado central. Nos suspeitos, a falha foi de 3,5% no original para 8,9% na variante, um aumento de 5,4 pontos percentuais com intervalo que exclui o zero. "
    "Nos controles, ficou praticamente igual, 6,2% e 6,5%.",
)
picture(s, "resultado-celulas.png", 0.6, 1.85, 6.4, 4.85)
callout(s, 7.4, 1.9, 5.3, 1.7, "3,5% → 8,9%", "Suspeitos: +5,4 pp (IC 95%: 1,6 a 9,3)", RED, 30, 16)
callout(s, 7.4, 3.8, 5.3, 1.7, "6,2% → 6,5%", "Controles: +0,5 pp (IC 95%: −4,4 a 5,4)", BLUE, 30, 16)
textbox(s, 7.4, 5.75, 5.3, 0.9, "Falhas por eventos: suspeitos 12/339 → 26/291; controles 12/194 → 12/185", 14, GREY)

# ---------------------------------------------------------------- 17. resultados: DiD
s = new_slide(
    "Fim · resultados",
    "A diferença de diferenças: +5,0 pp, na direção prevista",
    "A diferença de diferenças deu mais cinco pontos percentuais, com intervalo de menos 1,3 a 11,2. Pelo critério que fixei antes dos dados, isso é inconclusivo: "
    "o intervalo inclui o zero e o limite superior passa de 10. A amostra só distinguiria de zero diferenças a partir de 9 pontos. "
    "O padrão se mantém em todas as sensibilidades e escalas.",
)
picture(s, "resultado-did.png", 0.6, 1.8, 7.3, 5.05, align="left")
bullets(
    s,
    [
        "**DiD = +5,0 pp** (IC 95%: −1,3 a 11,2)",
        "Pelo critério pré-registrado: **inconclusivo**, porque o IC inclui 0 e o limite superior passa de 10 pp",
        "A amostra só distinguiria de zero diferenças a partir de **9 pp**",
        "Mesma direção em todas as sensibilidades (+4,1 a +5,3 pp) e em outras escalas",
    ],
    8.3, 1.95, 4.4, 4.8, 18, TEXT, 12,
)

# ---------------------------------------------------------------- 18. interpretar
s = new_slide(
    "Fim · resultados",
    "Como interpretar os resultados",
    "O padrão previsto apareceu: só os suspeitos pioram. A dificuldade da variante não explica, porque os controles ficaram iguais. "
    "O limite é a precisão: foram só 62 falhas. E apareceu uma pista exploratória, a variante sem imagem, que merece um estudo próprio.",
)
bullets(
    s,
    [
        "O padrão previsto apareceu: **só os suspeitos pioram** com a variante (+5,4 pp)",
        "A dificuldade da variante não explica: os controles ficaram iguais (+0,5 pp)",
        "Poucas falhas (62 em 1.009 eventos) limitam a precisão; detectar 5 pp pediria ≈ 3.300 eventos",
    ],
    0.6, 1.95, 7.2, 4.5, 22, TEXT, 16,
)
box(s, 8.2, 1.95, 4.5, 4.3, SAND)
textbox(s, 8.5, 2.15, 3.9, 0.35, "PISTA PARA O PRÓXIMO ESTUDO", 13, ACCENT, True)
textbox(s, 8.5, 2.6, 3.9, 0.9, "+14,2 pp", 44, NAVY, True)
textbox(s, 8.5, 3.65, 3.9, 2.4, "na variante **sem imagem** (IC 95%: 2,5 a 25,9; 93 exposições). A imagem pode fazer parte da forma em que o cartão é lembrado. É um recorte exploratório.", 16, TEXT)

# ---------------------------------------------------------------- 19. provam
s = new_slide(
    "Fim · o que os resultados provam",
    "O que os resultados provam, e o que não provam",
    "Sou direto sobre os limites. Os resultados provam que a medida funciona e dão uma estimativa com intervalo, em direção compatível com a hipótese. "
    "Não provam que a diferença é maior que zero, nem que vale para outras pessoas, nem que variar cartões melhora a aprendizagem.",
)
column(s, 0.6, 1.9, 5.95, 3.75, "Provam", [
    "A DFC pode ser medida com variantes de mundo fechado geradas por LLM",
    "O método funciona em uso real: 94% de variantes válidas e registro íntegro",
    "Há uma estimativa com intervalo de confiança, em direção compatível com a hipótese",
], 18, TEAL)
column(s, 6.75, 1.9, 5.95, 3.75, "Não provam", [
    "Que a DiD é maior que zero: o intervalo inclui 0",
    "Que o efeito vale para outras pessoas ou para a rotina natural de estudo",
    "Que variar os cartões melhora a aprendizagem",
], 18, RED)
box(s, 0.6, 5.85, 12.1, 0.85, NAVY)
textbox(s, 0.9, 5.9, 11.5, 0.75, "Em uma frase: a medida funciona, e o primeiro resultado aponta na direção da hipótese", 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 20. conclusão
s = new_slide(
    "Fim · conclusão",
    "Conclusão",
    "Fecho com três coisas: o que é novo, o que deu certo e o que fica para o futuro. Os pontos fracos do resultado viram o plano do próximo estudo: "
    "uma amostra maior, mais participantes e um teste direcionado da imagem.",
)
column(s, 0.6, 1.9, 3.95, 3.75, "O que é novo", [
    "Uma medida da DFC com variantes geradas e validadas por LLM",
    "O DFC Probe: gera, valida, mostra e registra, em lote ou por cartão",
], 16)
column(s, 4.7, 1.9, 3.95, 3.75, "O que deu certo", [
    "94% de variantes válidas, a ≈ US$ 0,003 por nota",
    "Efeito na direção prevista nos suspeitos (+5,4 pp)",
    "Pré-registro e análise reproduzível",
], 16, TEAL)
column(s, 8.8, 1.9, 3.9, 3.75, "Trabalhos futuros", [
    "Amostra maior (≈ 3.300 eventos) e mais participantes",
    "Testar a variante sem imagem",
    "Rotação de variantes nos cartões com alta DFC",
    "Avaliar o uso livre com usuários",
], 16, ACCENT)
box(s, 0.6, 5.85, 12.1, 0.85, NAVY)
textbox(s, 0.9, 5.9, 11.5, 0.75, "Próximo passo: uma amostra maior diz se a diferença de ≈ 5 pp se confirma", 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 21. fecho
s = prs.slides.add_slide(LAYOUT_BLANK)
state["n"] += 1
shape(s, MSO_SHAPE.RECTANGLE, 0, 0, 0.45, 7.5, NAVY)
shape(s, MSO_SHAPE.RECTANGLE, 0.45, 0, 0.08, 7.5, ACCENT)
textbox(s, 1.1, 1.4, 11.2, 0.4, "FIM", 14, ACCENT, True)
textbox(s, 1.1, 1.9, 11.2, 1.0, "Agora existe um jeito de medir", 42, NAVY, True)
textbox(s, 1.1, 3.2, 11.0, 1.6, "Um cartão acertado 20 vezes pode depender só da sua forma. O DFC Probe gera a variante, mostra na hora certa e registra o que aconteceu.", 24, TEXT)
textbox(s, 1.1, 5.2, 11.2, 0.5, "Obrigado! Perguntas?", 30, NAVY, True)
textbox(s, 1.1, 6.2, 11.2, 0.4, "github.com/gabrielcarvalhoavila/tcc-dfc-anki", 16, GREY)
s.notes_slide.notes_text_frame.text = (
    "Volto ao cartão do começo. Acertá-lo vinte vezes não garante que o conteúdo foi aprendido; agora há um jeito de medir isso, com uma ferramenta que gera a variante, "
    "mostra na hora certa e registra o que aconteceu. Obrigado, e fico à disposição para perguntas."
)

# ---------------------------------------------------------------- apêndice
s = new_slide("Apêndice", "Hipóteses e resultado", "Slide de reserva: resultado por hipótese.")
rows = [
    ["", "Hipótese", "Resultado"],
    ["H1", "A maioria das variantes é válida", "Atendida: 94% (limiar 85%)"],
    ["H2", "A penalidade é maior nos suspeitos", "Inconclusiva, na direção prevista: +5,0 pp (IC −1,3 a 11,2)"],
    ["H3", "Sinais baratos preveem a falha da variante", "Não apoiada: AUC 0,45 contra 0,47 do baseline"],
    ["H5", "O custo para o usuário é aceitável", "Atendida: +0,5 pp nos controles; 0,4% de variantes ruins"],
]
table(s, rows, 0.6, 1.9, [1.0, 5.0, 6.1], 0.8, 17)
textbox(s, 0.6, 6.15, 12.1, 0.4, "H4 (rotação de variantes) ficou fora do escopo.", 15, GREY, italic=True)

s = new_slide("Apêndice", "Robustez da DiD a outras escalas", "Slide de reserva: a mesma interação em outras escalas e com a falha anterior como covariável.")
rows = [
    ["Escala", "Covariáveis do protocolo", "Com falha anterior"],
    ["DiD em pp (logística)", "+4,96 (−1,31 a 11,23)", "+5,18 (−1,09 a 11,46)"],
    ["DiD em pp (modelo linear)", "+4,93 (−1,37 a 11,22)", "+5,02 (−1,27 a 11,31)"],
    ["Razão de chances", "2,50 (0,83 a 7,56)", "2,60 (0,86 a 7,89)"],
    ["Razão de riscos", "2,36 (0,85 a 6,58)", "2,45 (0,88 a 6,84)"],
]
table(s, rows, 0.6, 1.9, [4.1, 4.0, 4.0], 0.75, 17)
textbox(s, 0.6, 5.95, 12.1, 0.7, "Sensibilidades pré-registradas (variante ruim, outras definições de suspeito, sem respostas refeitas, entre outras): DiD de +4,1 a +5,3 pp, sempre com o IC incluindo o zero.", 15, GREY)

s = new_slide("Apêndice", "DiD por tipo de variante (exploratório)", "Slide de reserva: cada linha compara os eventos originais com as variantes de um tipo; as linhas não são independentes.")
rows = [
    ["Tipo", "Dimensão da forma", "Eventos", "DiD (pp)", "IC 95%"],
    ["cue_swap", "palavras iniciais", "631", "+7,8", "−1,8 a 17,5"],
    ["paraphrase", "palavras", "624", "−3,0", "−18,7 a 12,7"],
    ["pergunta", "formato", "635", "+8,1", "−1,6 a 17,8"],
    ["reorder", "ordem", "625", "−3,6", "−16,0 a 8,8"],
    ["sem_imagem", "imagem", "626", "+14,2", "2,5 a 25,9"],
]
table(s, rows, 0.6, 1.9, [2.6, 3.2, 1.8, 1.8, 2.7], 0.68, 17)

s = new_slide("Apêndice", "Custo para o usuário e sinais de candidato", "Slide de reserva: H5 e H3.")
bullets(
    s,
    [
        "**Falhas extras**: 3,6 por 100 exposições a variantes (IC 95%: 0,6 a 6,6)",
        "**Tempo por cartão**: mediana de 10,8 s no original e 14,4 s na variante (≈ +5 s, IC −0,5 a 11,0)",
        "**Variantes ruins**: 2 de 478 exibidas (0,4%; limite de 15%)",
        "**H3**: o escore (tempo até revelar, prefixo identificador, histórico) teve AUC 0,45 (IC 0,35 a 0,55), sem superar o baseline com só o número de revisões (0,47)",
        "Custo de gerar: ≈ US$ 0,003 por nota",
    ],
    0.6, 1.95, 12.1, 4.7, 21, TEXT, 14,
)

s = new_slide("Apêndice", "Por que comparar com controles?", "Slide de reserva: explica versões isomórficas e dificuldade homogênea.")
bullets(
    s,
    [
        "**Versões isomórficas**: versões do mesmo problema que testam o mesmo conceito com os mesmos passos, mas com outros valores ou outro contexto",
        "Mesmo assim, o acerto varia de 5 a 10 pontos percentuais entre elas (Chen et al., 2023)",
        "Em 27% dos conjuntos de versões geradas por LLM, a dificuldade não era parecida (Liu et al., 2026)",
        "Por isso a medida compara suspeitos com **controles que recebem as mesmas variantes**, e não só o original com a variante",
    ],
    0.6, 1.95, 12.1, 4.7, 21, TEXT, 14,
)

s = new_slide("Apêndice", "Limitações e cuidados", "Slide de reserva.")
bullets(
    s,
    [
        "Um participante, em sessões dedicadas: não vale para a rotina natural nem para a população de usuários",
        "O estudo usou uma cópia da coleção; o histórico dela pode diferir do original e atenuar a DiD",
        "Auditoria por um só avaliador, sem medida de concordância",
        "Autoavaliação do acerto: quem decorou o cartão pode achar que sabe",
        "Fichas Cloze em português; análises por tipo são exploratórias, com intervalos largos",
    ],
    0.6, 1.95, 12.1, 4.7, 21, TEXT, 14,
)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("salvo:", OUT, "| slides:", state["n"] + 0 if False else len(prs.slides))
for w in warnings:
    print("AVISO", w)
