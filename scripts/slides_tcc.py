"""Gera apresentacao/slides_tcc.pptx no modelo do INF/UFRGS (storytelling em inicio, meio e fim).

Usa apresentacao/template-inf-ufrgs.pptx (o .ppt do instituto convertido). Uso: python scripts/slides_tcc.py
"""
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
APRES = os.path.join(ROOT, "apresentacao")
IMG = os.path.join(APRES, "img")
TEMPLATE = os.path.join(APRES, "template-inf-ufrgs.pptx")
OUT = os.path.join(APRES, "slides_tcc.pptx")

# Paleta do manual de identidade do INF: preto, cinza 666666 e vermelho.
INK = RGBColor(0x14, 0x14, 0x14)
RED = RGBColor(0xDA, 0x25, 0x1D)
GREY = RGBColor(0x66, 0x66, 0x66)
DGREY = RGBColor(0x40, 0x40, 0x40)
TEXT = RGBColor(0x26, 0x26, 0x26)
LIGHT = RGBColor(0xF2, 0xF2, 0xF2)
PINK = RGBColor(0xFB, 0xE9, 0xE7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xD0, 0xD0, 0xD0)
BAND = RGBColor(0xBF, 0xBF, 0xBF)
BLUE = RGBColor(0x2E, 0x6D, 0xA4)  # só para casar com a cor dos controles nas figuras

# O conteudo foi desenhado em 13,33 x 7,5 pol.; o modelo do INF e 10 x 7,5 (4:3), com faixa preta no topo
# (ate 0,95 pol.) e logos nos cantos de baixo (a partir de 6,1 pol.). X, W, Y e H convertem as coordenadas.
K = 9.0 / 12.1
FS = 0.82


def X(x):
    return 0.5 + (x - 0.6) * K


def W(w):
    return w * K


def Y(y):
    return 1.2 + (y - 1.85) * 0.97


def H(h):
    return h * 0.97


def fs(size):
    return max(10.5, round(size * FS, 1))


prs = Presentation(TEMPLATE)
warnings: list[str] = []
state = {"n": 1}


def delete_slide(slide):
    lst = prs.slides._sldIdLst
    for sld in list(lst):
        if prs.part.related_part(sld.rId) is slide.part:
            prs.part.drop_rel(sld.rId)
            lst.remove(sld)


def move_to_end(slide):
    lst = prs.slides._sldIdLst
    for sld in list(lst):
        if prs.part.related_part(sld.rId) is slide.part:
            lst.remove(sld)
            lst.append(sld)


def plain(t: str) -> str:
    return t.replace("**", "")


def runs(p, text, size, color=TEXT, bold=False, italic=False):
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        strong = part.startswith("**") and part.endswith("**")
        r = p.add_run()
        r.text = part[2:-2] if strong else part
        r.font.size, r.font.italic = Pt(size), italic
        r.font.bold = bold or strong
        r.font.color.rgb = color


def need_height(texts, size, width_in, gap_pt=0.0, indent_in=0.0):
    cpl = max(1.0, (width_in - indent_in) * 72 / (size * 0.53))
    lines = sum(max(1, math.ceil(len(plain(t)) / cpl)) for t in texts)
    return (lines * size * 1.2 + gap_pt * len(texts)) / 72


def check(label, texts, size, w, h, gap_pt=0.0, indent_in=0.0):
    need = need_height(texts, size, w, gap_pt, indent_in)
    if need > h + 0.05:
        warnings.append(f"slide {state['n']}: {label} precisa de {need:.2f} in e tem {h:.2f} in")


def _tb(slide, x, y, w, h, text, size, color=TEXT, bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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


def textbox(slide, x, y, w, h, text, size=18, color=TEXT, bold=False, italic=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    return _tb(slide, X(x), Y(y), W(w), H(h), text, fs(size), color, bold, italic, align, anchor)


def bullets(slide, items, x, y, w, h, size=20, color=TEXT, gap=9):
    x, y, w, h, size, gap = X(x), Y(y), W(w), H(h), fs(size), gap * 0.85
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.25))))
        pPr.set("indent", str(-int(Inches(0.25))))
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
        runs(p, text, size, color)
    check("lista", items, size, w, h, gap, 0.25)
    return tb


def _shape(slide, kind, x, y, w, h, fill, line=None):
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


def shape(slide, kind, x, y, w, h, fill=LIGHT, line=None):
    return _shape(slide, kind, X(x), Y(y), W(w), H(h), fill, line)


def box(slide, x, y, w, h, fill=LIGHT, line=None, rounded=True):
    s = shape(slide, MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, x, y, w, h, fill, line)
    if rounded:
        s.adjustments[0] = 0.06
    return s


def callout(slide, x, y, w, h, big, small, color=INK, big_size=30, small_size=14, fill=LIGHT):
    box(slide, x, y, w, h, fill)
    shape(slide, MSO_SHAPE.RECTANGLE, x, y + 0.12, 0.07, h - 0.24, color)
    bh = fs(big_size) * 1.3 / 72 / 0.97
    textbox(slide, x + 0.25, y + 0.12, w - 0.4, bh, big, big_size, color, True)
    textbox(slide, x + 0.25, y + 0.2 + bh, w - 0.4, h - 0.3 - bh, small, small_size, TEXT)


def picture(slide, name, x, y, w, h, align="center"):
    path = os.path.join(IMG, name)
    iw, ih = Image.open(path).size
    bx, by, bw, bh = X(x), Y(y), W(w), H(h)
    scale = min(bw / iw, bh / ih)
    pw, ph = iw * scale, ih * scale
    px = bx + (bw - pw) / 2 if align == "center" else bx
    slide.shapes.add_picture(path, Inches(px), Inches(by), Inches(pw), Inches(ph))
    return pw, ph


def table(slide, rows, x, y, col_w, row_h, size=14, header=True, fills=None, first_bold=True):
    n, m = len(rows), len(rows[0])
    cw = [W(c) for c in col_w]
    rh = H(row_h)
    gt = slide.shapes.add_table(n, m, Inches(X(x)), Inches(Y(y)), Inches(sum(cw)), Inches(rh * n))
    tbl = gt.table
    tbl._tbl.tblPr.set("bandRow", "0")
    tbl._tbl.tblPr.set("firstRow", "1" if header else "0")
    for j, w in enumerate(cw):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(rh)
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.07)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            head = header and i == 0
            p = c.text_frame.paragraphs[0]
            c.text_frame.word_wrap = True
            runs(p, val, fs(size), WHITE if head else TEXT, bold=head or (first_bold and j == 0))
            c.fill.solid()
            base = INK if head else (LIGHT if i % 2 == 0 else WHITE)
            c.fill.fore_color.rgb = (fills or {}).get((i, j), base)
    return gt


def title_size(title):
    return 24 if len(title) <= 40 else (20 if len(title) <= 52 else 18)


def new_slide(kicker, title, notes=""):
    s = prs.slides.add_slide(prs.slide_layouts[1])
    state["n"] += 1
    body = s.placeholders[1]
    body._element.getparent().remove(body._element)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.8), Inches(0.12), Inches(7.3), Inches(0.72)
    tf = t.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run()
    r.text = title
    r.font.size = Pt(title_size(title))
    if len(title) > 80:
        warnings.append(f"slide {state['n']}: título com {len(title)} caracteres")
    _tb(s, 8.2, 0.36, 1.55, 0.3, kicker.split("·")[0].strip().upper(), 11, BAND, True, align=PP_ALIGN.RIGHT)
    _tb(s, 4.5, 7.08, 1.0, 0.25, str(state["n"]), 10, GREY, align=PP_ALIGN.CENTER)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def column(slide, x, y, w, h, heading, items, size=15, color=INK):
    box(slide, x, y, w, h, LIGHT)
    textbox(slide, x + 0.25, y + 0.2, w - 0.5, 0.4, heading, 18, color, True)
    bullets(slide, items, x + 0.25, y + 0.8, w - 0.5, h - 0.95, size, TEXT, 8)


def set_text(shape_, text, size=None, align=None, font=None):
    tf = shape_.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    for extra in tf.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    p.runs[0].text = text
    if size:
        p.runs[0].font.size = Pt(size)
    if font:
        p.runs[0].font.name = font
    if align is not None:
        p.alignment = align


def by_name(slide, name):
    return next(sh for sh in slide.shapes if sh.name == name)


def light_text(slide, x, y, w, h, text, size, color=WHITE, bold=False, align=PP_ALIGN.LEFT):
    tb = _tb(slide, x, y, w, h, text, size, color, bold, align=align)
    for r in tb.text_frame.paragraphs[0].runs:
        r.font.name = "Arial"
    return tb


# ------------------------------------------------ slides do modelo: abertura, encerramento (o exemplo de conteudo sai)
s_open, s_sample, s_end = prs.slides[0], prs.slides[1], prs.slides[2]
for sl in (s_open, s_end):
    drop = by_name(sl, "Text Box 5")  # "Título do capítulo", escondido atrás da imagem do modelo
    drop._element.getparent().remove(drop._element)

# ---------------------------------------------------------------- 1. título
set_text(by_name(s_open, "Text Box 13"), "Dependência da forma do cartão em repetição espaçada", 32, PP_ALIGN.RIGHT)
big = by_name(s_open, "Text Box 13")
big.top, big.height = Inches(1.55), Inches(2.0)
big.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
light_text(s_open, 1.2, 3.7, 7.97, 0.8, "Uma medida com variantes geradas por modelos de linguagem", 17, BAND, align=PP_ALIGN.RIGHT)
set_text(by_name(s_open, "Text Box 8"), "Gabriel Carvalho Ávila", 18, font="Arial")
by_name(s_open, "Text Box 8").top = Inches(4.52)
light_text(s_open, 4.06, 4.95, 5.4, 0.3, "Orientador: Prof. Dr. André Inácio Reis", 14, WHITE)
light_text(s_open, 4.06, 5.3, 5.4, 0.3, "Ciência da Computação · Dezembro de 2026", 13, BAND)
s_open.notes_slide.notes_text_frame.text = (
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
], 17, DGREY)
column(s, 4.7, 1.85, 3.95, 3.3, "Repetição espaçada", [
    "Rever cada item em intervalos que **crescem** quando você acerta",
    "O que é difícil volta logo; o que já se sabe volta só meses depois",
], 17, RED)
column(s, 8.8, 1.85, 3.9, 3.3, "Anki", [
    "Programa livre de **flashcards** que agenda as revisões",
    "Cartão **Básico** (pergunta e resposta) ou **Cloze** (texto com lacunas)",
], 17, INK)
box(s, 0.6, 5.45, 12.1, 1.3, PINK)
textbox(s, 0.9, 5.55, 5.3, 1.1, "Depois de cada revisão você diz como foi, e o Anki define a próxima data:", 18, INK, True, anchor=MSO_ANCHOR.MIDDLE)
for i, (label, color) in enumerate([("Again", RED), ("Hard", GREY), ("Good", DGREY), ("Easy", INK)]):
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
textbox(s, 1.2, 2.45, 4.9, 0.4, "Revolução Industrial", 20, INK, True, align=PP_ALIGN.CENTER)
shape(s, MSO_SHAPE.RECTANGLE, 2.75, 2.95, 2.2, 0.85, RGBColor(0xE3, 0xE3, 0xE3), RGBColor(0xA0, 0xA0, 0xA0))
textbox(s, 2.75, 3.22, 2.2, 0.3, "imagem", 12, GREY, align=PP_ALIGN.CENTER)
bullets(s, ["País de origem: [...]", "Fonte de energia: [...]", "Setor pioneiro: [...]"], 1.3, 4.05, 4.7, 1.4, 20, TEXT, 4)
textbox(s, 7.0, 1.85, 5.5, 0.35, "O mesmo conteúdo, outra forma", 16, GREY, True)
box(s, 7.0, 2.3, 5.4, 3.25, WHITE, RED)
bullets(
    s,
    ["Em que país começou a Revolução Industrial? [...]", "Que fonte de energia a impulsionou? [...]", "Qual setor foi o pioneiro? [...]"],
    7.3, 2.65, 4.8, 2.7, 19, TEXT, 12,
)
textbox(s, 6.45, 3.65, 0.5, 0.5, "≠", 30, RED, True, align=PP_ALIGN.CENTER)
textbox(s, 0.9, 5.95, 11.5, 0.8, "Se você acerta o da esquerda e erra o da direita, o que foi que você aprendeu?", 24, INK, True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 4. agendador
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
    shape(s, MSO_SHAPE.RECTANGLE, bx, 6.0 - hh, 0.68, hh, DGREY if i < 5 else RED)
    textbox(s, bx - 0.1, 6.08, 0.88, 0.25, lb, 12, GREY, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 5. problema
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
box(s, 0.6, 5.35, 12.1, 1.3, PINK)
textbox(s, 0.9, 5.5, 11.5, 1.0, "**Dependência da forma do cartão (DFC)**: a queda de acerto quando o enunciado muda e o conteúdo exigido continua o mesmo", 24, INK, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 6. pergunta
s = new_slide(
    "Início · a pergunta",
    "Pergunta de pesquisa",
    "A pergunta é comparativa: os cartões que a pessoa acerta sempre perdem mais acerto, quando a forma muda, do que os outros? "
    "Resumo do que fiz: uma ferramenta, um estudo e um resultado. Não vou entrar em números agora; eles voltam nos resultados.",
)
box(s, 0.6, 1.9, 12.1, 1.75, INK)
textbox(
    s, 0.95, 2.05, 11.4, 1.45,
    "Cartões que o usuário acerta de modo consistente (**suspeitos**) perdem mais acerto, quando o enunciado muda, do que os demais (**controles**)?",
    26, WHITE, anchor=MSO_ANCHOR.MIDDLE,
)
column(s, 0.6, 4.0, 3.95, 2.7, "Ferramenta", ["DFC Probe: gera, valida, mostra e registra variantes dentro do Anki"], 17)
column(s, 4.7, 4.0, 3.95, 2.7, "Estudo", ["Um participante, 20 dias de revisão, 1.009 eventos válidos"], 17)
column(s, 8.8, 4.0, 3.9, 2.7, "Resultado", ["Variantes válidas e efeito na direção prevista, ainda inconclusivo pelo critério fixado"], 17)

# ---------------------------------------------------------------- 7. variante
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
    0.6, 1.95, 5.0, 4.5, 21, TEXT, 14,
)
picture(s, "variantes-exemplo.png", 5.9, 1.9, 6.9, 4.4)
textbox(s, 5.9, 6.4, 6.9, 0.3, "Ficha de exemplo (inventada) e as cinco variantes", 12, GREY, italic=True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 8. DiD
s = new_slide(
    "Meio · conceitos",
    "Suspeitos, controles e diferença de diferenças",
    "O suspeito é o cartão que a pessoa acerta de modo consistente; o controle é o resto. Em cada revisão eu sorteio original ou variante. "
    "A diferença de diferenças tira do caminho a dificuldade da variante: se ela só fosse mais difícil, suspeitos e controles subiriam juntos. "
    "Se perguntarem por que comparar com controles: versões do mesmo problema, mesmo com o mesmo conceito, diferem de 5 a 10 pontos percentuais em dificuldade (Chen et al.), "
    "e em 27% dos conjuntos gerados por LLM a dificuldade não era parecida (Liu et al.).",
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

# ---------------------------------------------------------------- 9. DFC Probe
s = new_slide(
    "Meio · a proposta",
    "DFC Probe: da nota do Anki ao evento registrado",
    "O DFC Probe tem três momentos. Antes da coleta, gero, valido e audito as variantes. Durante, o add-on sorteia e registra a cada revisão. "
    "Depois, a análise compara suspeitos e controles. Sem o add-on não haveria como mostrar a variante no meio da revisão nem sortear de forma reproduzível. "
    "Se perguntarem sobre ferramentas parecidas (Dynamic Cards, Reformulator): elas reescrevem cartões; pelas descrições públicas, não conferem o conteúdo com um segundo modelo "
    "nem registram qual versão foi mostrada, e eu não as testei. O Dynamic Cards é mais maduro como produto; o DFC Probe exige gerar antes e ainda não está publicado.",
)
picture(s, "fluxo-geral.png", 0.9, 1.8, 11.5, 4.4)
textbox(s, 0.6, 6.3, 12.1, 0.4, "**Antes** gerar e validar · **Durante** sortear e registrar · **Depois** analisar", 17, INK, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 10. filtros
s = new_slide(
    "Meio · a proposta",
    "Variantes que passam por três filtros",
    "O modelo gera até quatro variantes por nota, só com o que o cartão diz. Depois um segundo modelo, o juiz, e regras lexicais conferem resposta, vazamento e redação. "
    "No fim, eu mesmo auditei cem variantes. Abaixo está uma saída real do gerador para um cartão inventado.",
)
steps = [
    ("1", "Geração", "Um LLM gera até 4 variantes por nota, só com o que o cartão diz"),
    ("2", "Validação", "Um segundo modelo (juiz) e regras lexicais conferem resposta, vazamento e redação"),
    ("3", "Auditoria", "Uma pessoa revisa 100 variantes, estratificadas por tipo"),
]
for i, (n, head, body) in enumerate(steps):
    y = 1.9 + i * 0.95
    box(s, 0.6, y, 12.1, 0.8, LIGHT)
    d = H(0.5)
    _shape(s, MSO_SHAPE.OVAL, X(0.8), Y(y) + (H(0.8) - d) / 2, d, d, RED)
    _tb(s, X(0.8), Y(y) + (H(0.8) - d) / 2, d, d, n, fs(18), WHITE, True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 1.6, y + 0.1, 2.0, 0.6, head, 18, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 3.5, y + 0.08, 9.0, 0.64, body, 16, TEXT, anchor=MSO_ANCHOR.MIDDLE)
textbox(s, 0.6, 4.85, 12.1, 0.3, "Exemplo de saída do gerador (cartão inventado)", 14, GREY, italic=True)
rows = [
    ["Original", "Qual organela celular é responsável pela produção de ATP na respiração celular aeróbia?"],
    ["paraphrase", "Que estrutura da célula realiza a síntese de ATP durante o processo de respiração aeróbia?"],
    ["reorder", "Durante a respiração celular aeróbia, a síntese de ATP ocorre em qual organela celular?"],
    ["reformat", "Na respiração celular aeróbia, a organela responsável pela geração de ATP é a: [lacuna]."],
    ["cue_swap", "Identifique a organela celular encarregada de produzir ATP no decorrer da respiração aeróbia."],
]
table(s, rows, 0.6, 5.2, [1.7, 10.4], 0.34, 12, header=False)

# ---------------------------------------------------------------- 11. add-on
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
    6.5, 1.95, 6.2, 4.8, 19, TEXT, 12,
)

# ---------------------------------------------------------------- 12. uso livre
s = new_slide(
    "Meio · a proposta",
    "Variantes nos próprios cartões, fora do estudo",
    "Além do estudo, o add-on tem um modo livre: o usuário gera variantes para um baralho inteiro, vê a prévia do custo e confirma. "
    "As variantes ficam num banco pessoal e aparecem nas revisões com a chance que ele escolher.",
)
picture(s, "tela-configurar.png", 0.6, 1.85, 3.3, 3.85, align="left")
picture(s, "tela-lote.png", 4.1, 1.85, 3.3, 3.3, align="left")
bullets(
    s,
    [
        "Gera para um **baralho inteiro**, com prévia de quantas notas e de quanto vai custar (≈ US$ 0,003 por nota)",
        "Ou para um **cartão que você já tem**, sob demanda",
        "Você escolhe a chance, os baralhos, os tipos e se só os suspeitos entram",
        "As variantes ficam num banco pessoal: as notas **ficam intactas**",
        "A tecla x descarta uma variante ruim",
    ],
    7.7, 1.9, 5.0, 4.4, 17, TEXT, 11,
)

# ---------------------------------------------------------------- 13. estudo
s = new_slide(
    "Meio · o estudo",
    "Como o estudo foi feito",
    "Um participante, estudante de vestibular, com coleção madura. Gerei variantes para 2.295 notas dele e ele estudou cerca de 50 cartões por dia durante 20 dias. "
    "Antes do primeiro sorteio, congelei hipóteses, definições e limiares num protocolo. Parei ao chegar a mil eventos válidos, como previsto.",
)
bullets(
    s,
    [
        "**1 participante**, estudante de vestibular, com coleção madura (≈ 28.900 notas)",
        "**2.295 notas** e **10.162 variantes** geradas e validadas",
        "Sessões diárias de ≈ 50 cartões, durante **20 dias**",
        "**1.009 eventos válidos** em 990 notas (630 de suspeitos e 379 de controles)",
        "Hipóteses, definições e limiares fixados em protocolo **antes do primeiro sorteio**",
    ],
    0.6, 1.9, 7.3, 4.9, 21, TEXT, 13,
)
callout(s, 8.4, 1.9, 4.3, 1.45, "10 pp", "DiD que consideramos relevante, fixada antes dos dados", RED)
callout(s, 8.4, 3.55, 4.3, 1.45, "85%", "mínimo de variantes válidas na auditoria (H1)", DGREY)
callout(s, 8.4, 5.2, 4.3, 1.45, "≈ 1.000", "eventos válidos para encerrar a coleta", INK)

# ---------------------------------------------------------------- 14. resultados: ferramenta
s = new_slide(
    "Fim · resultados",
    "A ferramenta e as variantes funcionaram",
    "Primeiro resultado: a parte técnica funcionou. Noventa e quatro de cem variantes auditadas eram válidas, acima dos 85% que eu tinha fixado. "
    "O sorteio de todas as exposições foi refeito pela semente e coincidiu, e o participante marcou só 0,4% das variantes como ruins.",
)
callout(s, 0.6, 1.9, 2.95, 2.0, "94 de 100", "variantes válidas na auditoria (IC 95%: 87,5 a 97,2%)", RED, 28, 14)
callout(s, 3.7, 1.9, 2.95, 2.0, "10.162", "variantes para 2.295 notas, ≈ US$ 7,6 no total", INK, 28, 14)
callout(s, 0.6, 4.1, 2.95, 2.0, "1.054 de 1.054", "sorteios refeitos pela semente e iguais", DGREY, 20, 14)
callout(s, 3.7, 4.1, 2.95, 2.0, "0,4%", "variantes marcadas como ruins pelo participante", INK, 28, 14)
picture(s, "validacao-tipos.png", 6.9, 1.95, 5.9, 3.5)
textbox(s, 6.9, 5.55, 5.9, 0.6, "Variantes válidas por tipo: validação automática (azul) e auditoria humana (laranja)", 12, GREY, italic=True, align=PP_ALIGN.CENTER)

# ---------------------------------------------------------------- 15. resultados: células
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

# ---------------------------------------------------------------- 16. resultados: DiD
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

# ---------------------------------------------------------------- 17. interpretar
s = new_slide(
    "Fim · resultados",
    "Como interpretar os resultados",
    "O padrão previsto apareceu: o efeito da variante não é só dificuldade. A dificuldade da variante não explica, porque os controles ficaram iguais. "
    "O limite é a precisão: foram só 62 respostas erradas, o botão Again, em 1.009 revisões. Com tão poucos erros, a estimativa tem margem grande. "
    "Eu vi mais cinco pontos, mas a margem de erro ainda inclui o zero; ver um valor não é o mesmo que confirmá-lo. "
    "A amostra só distinguiria de zero diferenças a partir de 9 pontos; confirmar cinco pontos pediria cerca de três vezes mais revisões. "
    "E apareceu uma pista exploratória, a variante sem imagem, que merece um estudo próprio.",
)
bullets(
    s,
    [
        "O padrão previsto apareceu: **só os suspeitos pioram** com a variante (+5,4 pp)",
        "A dificuldade da variante não explica: os controles ficaram iguais (+0,5 pp)",
        "Foram poucos erros: **62 respostas Again em 1.009 revisões**. Vimos +5,0 pp, mas a margem de erro (−1,3 a 11,2) ainda inclui o zero",
        "**Confirmar** um efeito de 5 pp pediria ≈ 3 vezes mais revisões (≈ 3.300)",
    ],
    0.6, 1.95, 7.2, 4.5, 21, TEXT, 14,
)
box(s, 8.2, 1.95, 4.5, 4.3, PINK)
textbox(s, 8.5, 2.15, 3.9, 0.35, "PISTA PARA O PRÓXIMO ESTUDO", 13, RED, True)
textbox(s, 8.5, 2.6, 3.9, 0.9, "+14,2 pp", 44, INK, True)
textbox(s, 8.5, 3.65, 3.9, 2.4, "na variante **sem imagem** (IC 95%: 2,5 a 25,9; 93 exposições). A imagem pode fazer parte da forma em que o cartão é lembrado. É um recorte exploratório.", 16, TEXT)

# ---------------------------------------------------------------- 18. provam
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
], 18, DGREY)
column(s, 6.75, 1.9, 5.95, 3.75, "Não provam", [
    "Que a DiD é maior que zero: o intervalo inclui 0",
    "Que o efeito vale para outras pessoas ou para a rotina natural de estudo",
    "Que variar os cartões melhora a aprendizagem",
], 18, RED)
box(s, 0.6, 5.85, 12.1, 0.85, INK)
textbox(s, 0.9, 5.9, 11.5, 0.75, "Em uma frase: a medida funciona, e o primeiro resultado aponta na direção da hipótese", 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 19. conclusão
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
], 16, DGREY)
column(s, 8.8, 1.9, 3.9, 3.75, "Trabalhos futuros", [
    "Amostra maior (≈ 3.300 eventos) e mais participantes",
    "Testar a variante sem imagem",
    "Rotação de variantes nos cartões com alta DFC",
    "Avaliar o uso livre com usuários",
], 16, RED)
box(s, 0.6, 5.85, 12.1, 0.85, INK)
textbox(s, 0.9, 5.9, 11.5, 0.75, "Próximo passo: uma amostra maior diz se a diferença de ≈ 5 pp se confirma", 20, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 20. encerramento (slide do modelo)
state["n"] += 1
move_to_end(s_end)
set_text(by_name(s_end, "Text Box 8"), "Agora existe um jeito de medir", 34, PP_ALIGN.RIGHT)
big = by_name(s_end, "Text Box 8")
big.top, big.height = Inches(1.55), Inches(1.4)
big.text_frame.vertical_anchor = MSO_ANCHOR.BOTTOM
light_text(s_end, 1.2, 3.1, 7.97, 1.2, "Um cartão acertado 20 vezes pode depender só da sua forma. O DFC Probe gera a variante, mostra na hora certa e registra o que aconteceu.", 16, BAND, align=PP_ALIGN.RIGHT)
ob = by_name(s_end, "Text Box 6")
set_text(ob, "Obrigado! Perguntas?", 26, font="Arial")
ob.width = Inches(5.5)
light_text(s_end, 4.06, 5.35, 5.5, 0.3, "github.com/gabrielcarvalhoavila/tcc-dfc-anki", 13, BAND)
s_end.notes_slide.notes_text_frame.text = (
    "Volto ao cartão do começo. Acertá-lo vinte vezes não garante que o conteúdo foi aprendido; agora há um jeito de medir isso, com uma ferramenta que gera a variante, "
    "mostra na hora certa e registra o que aconteceu. Obrigado, e fico à disposição para perguntas."
)

# ---------------------------------------------------------------- reserva (ocultos: não aparecem na apresentação)
s = new_slide("Apêndice", "Reserva: resultado por hipótese", "Slide oculto de reserva. Para mostrar: clique com o botão direito no slide e desmarque 'Ocultar slide'.")
rows = [
    ["", "Hipótese", "Resultado"],
    ["H1", "A maioria das variantes é válida", "Atendida: 94% (limiar 85%)"],
    ["H2", "A penalidade é maior nos suspeitos", "Inconclusiva, na direção prevista: +5,0 pp (IC −1,3 a 11,2)"],
    ["H3", "Sinais baratos preveem a falha da variante", "Não apoiada: AUC 0,45 contra 0,47 do baseline"],
    ["H5", "O custo para o usuário é aceitável", "Atendida: +0,5 pp nos controles; 0,4% de variantes ruins"],
]
table(s, rows, 0.6, 1.9, [1.0, 5.0, 6.1], 0.8, 17)
textbox(s, 0.6, 6.3, 12.1, 0.6, "Robustez: a DiD fica entre +4,1 e +5,3 pp em todas as sensibilidades e escalas, sempre com o IC incluindo o zero. H4 (rotação de variantes) ficou fora do escopo.", 15, GREY)
s._element.set("show", "0")

s = new_slide("Apêndice", "Reserva: limitações e cuidados", "Slide oculto de reserva.")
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
s._element.set("show", "0")

delete_slide(s_sample)  # só no fim: apagar antes faria os novos slides repetirem o nome de arquivo do slide 3
prs.save(OUT)
print("salvo:", OUT, "| slides:", len(prs.slides), "(2 ocultos)")
for w in warnings:
    print("AVISO", w)
