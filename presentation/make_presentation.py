#!/usr/bin/env python3
"""
Build the 16:9 PDF presentation for the CBARCHI MCO1 project.

Run from the project root:
    python3 presentation/make_presentation.py

Output:
    Presentation_ALCARAZ-DIWA-TAGLE.pdf
"""

import os
import re

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, Image, NextPageTemplate, PageBreak,
    PageTemplate, Paragraph, Spacer, Table,
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = os.path.join(ROOT, "results")
OUTPUT = os.path.join(ROOT, "Presentation_ALCARAZ-DIWA-TAGLE.pdf")

# ---------------------------------------------------------------------------
# Fonts and colours
# ---------------------------------------------------------------------------

FONT_DIR = "/usr/share/fonts/TTF"
pdfmetrics.registerFont(TTFont("DejaVu", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Mono", os.path.join(FONT_DIR, "DejaVuSansMono.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-MonoBold", os.path.join(FONT_DIR, "DejaVuSansMono-Bold.ttf")))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold",
                              italic="DejaVu", boldItalic="DejaVu-Bold")
pdfmetrics.registerFontFamily("DejaVu-Mono", normal="DejaVu-Mono",
                              bold="DejaVu-MonoBold", italic="DejaVu-Mono",
                              boldItalic="DejaVu-MonoBold")

NAVY = HexColor("#102a43")
NAVY2 = HexColor("#1b4f72")
BLUE = HexColor("#1b4f72")
ORANGE = HexColor("#d35400")
PURPLE = HexColor("#7d3c98")
GRAY = HexColor("#627d98")
MUTED = HexColor("#829ab1")
LIGHT = HexColor("#f5f7fa")
BORDER = HexColor("#d9e2ec")
TEXT = HexColor("#243b53")
GREEN = HexColor("#1e8449")
CODE_BG = HexColor("#f7f9fb")

PAGE_W, PAGE_H = 960, 540
MARGIN_X = 46
FRAME_Y = 44
FRAME_H = 446

# ---------------------------------------------------------------------------
# Paragraph styles
# ---------------------------------------------------------------------------

def style(name, **kw):
    base = dict(fontName="DejaVu", fontSize=12, leading=16.5, textColor=TEXT,
                spaceAfter=0, spaceBefore=0)
    base.update(kw)
    return ParagraphStyle(name, **base)


S_KICKER = style("kicker", fontName="DejaVu-Bold", fontSize=9, leading=11,
                 textColor=ORANGE, spaceAfter=4)
S_TITLE = style("title", fontName="DejaVu-Bold", fontSize=23, leading=27,
                textColor=NAVY, spaceAfter=10)
S_BODY = style("body", fontSize=11.8, leading=16.4)
S_BODY_SMALL = style("body_small", fontSize=10.6, leading=14.4)
S_BULLET = style("bullet", fontSize=11.8, leading=16.2, leftIndent=15,
                 bulletIndent=1, spaceAfter=5)
S_BULLET2 = style("bullet2", fontSize=10.8, leading=14.6, leftIndent=31,
                  bulletIndent=16, textColor=HexColor("#334e68"), spaceAfter=3)
S_CAPTION = style("caption", fontSize=9.4, leading=12.6, textColor=GRAY)
S_TABLE_HEAD = style("thead", fontName="DejaVu-Bold", fontSize=10.2,
                     leading=12.5, textColor=white)
S_TABLE_BODY = style("tbody", fontSize=10.2, leading=12.8)
S_TABLE_BODY_B = style("tbody_b", fontName="DejaVu-Bold", fontSize=10.2,
                       leading=12.8)
S_CARD_VALUE = style("cardv", fontName="DejaVu-Bold", fontSize=22, leading=24,
                     alignment=TA_CENTER)
S_CARD_LABEL = style("cardl", fontSize=8.9, leading=11, alignment=TA_CENTER,
                     textColor=GRAY)


# ---------------------------------------------------------------------------
# Code blocks with light syntax highlighting
# ---------------------------------------------------------------------------

KEYWORDS = {
    "c": ["void", "const", "long", "for", "if", "return", "extern", "static",
          "int", "uint8_t", "size_t", "struct"],
    "asm": ["section", "bits", "default", "rel", "global", "mov", "movzx",
            "add", "sub", "dec", "and", "inc", "cmp", "test", "jle", "jl",
            "jne", "jz", "jmp", "push", "pop", "ret", "xor", "lea", "byte",
            "qword", "dword"],
    "py": ["def", "for", "if", "in", "return", "import", "with", "as", "range",
           "zip", "None", "True", "False", "bytearray", "len", "sum"],
}
KW_SETS = {k: set(v) for k, v in KEYWORDS.items()}
_TOK_RE = {k: re.compile(r"(\b(?:" + "|".join(v) + r")\b"
                         r"|\b0x[0-9a-fA-F]+\b|\b\d+\b)")
           for k, v in KEYWORDS.items()}
_NUM_RE = re.compile(r"^(?:0x[0-9a-fA-F]+|\d+)$")


def _escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def tokenize_line(line, lang):
    """Return [(text, colour, bold), ...] for one source line."""
    marker = {"asm": ";", "c": "//", "py": "#"}[lang]
    idx = line.find(marker)
    if idx >= 0:
        code, comment = line[:idx], line[idx:]
    else:
        code, comment = line, ""

    out = []
    for piece in _TOK_RE[lang].split(code):
        if not piece:
            continue
        if piece in KW_SETS[lang]:
            out.append((piece, BLUE, True))
        elif _NUM_RE.match(piece):
            out.append((piece, PURPLE, False))
        else:
            out.append((piece, TEXT, False))
    if comment:
        out.append((comment, HexColor("#8a9ba8"), False))
    return out


class CodeBlock(Flowable):
    """A fixed-width code block drawn directly on the canvas."""

    def __init__(self, code, lang, width, font_size=8.8, accent=BLUE):
        super().__init__()
        self.lines = code.strip("\n").split("\n")
        self.lang = lang
        self.width = width
        self.accent = accent
        self.pad_x = 10
        self.pad_y = 8

        self.font_size = font_size
        avail = width - self.pad_x - 8
        longest = max(stringWidth(l, "DejaVu-Mono", font_size)
                      for l in self.lines)
        if longest > avail:
            self.font_size = max(5.8, font_size * avail / longest)
        self.leading = self.font_size * 1.34
        self.height = len(self.lines) * self.leading + 2 * self.pad_y

    def wrap(self, avail_width, avail_height):
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(CODE_BG)
        c.roundRect(0, 0, self.width, self.height, 3, fill=1, stroke=0)
        c.setFillColor(self.accent)
        c.rect(0, 0, 3, self.height, fill=1, stroke=0)

        y = self.height - self.pad_y - self.font_size * 0.82
        for line in self.lines:
            x = self.pad_x
            for text, color, bold in tokenize_line(line, self.lang):
                fname = "DejaVu-MonoBold" if bold else "DejaVu-Mono"
                c.setFont(fname, self.font_size)
                c.setFillColor(color)
                c.drawString(x, y, text)
                x += stringWidth(text, fname, self.font_size)
            y -= self.leading
        c.restoreState()


def code_block(code, lang, width, font_size=8.8, accent=BLUE):
    return CodeBlock(code, lang, width, font_size, accent)


# ---------------------------------------------------------------------------
# Small building blocks
# ---------------------------------------------------------------------------

def P(text, st=S_BODY):
    return Paragraph(text, st)


def bullet(text, second=False):
    return Paragraph(text, S_BULLET2 if second else S_BULLET,
                     bulletText=("\u2013" if second else "\u2022"))


def code_span(text):
    return '<font name="DejaVu-Mono" size="10">%s</font>' % _escape(text)


def stat_card(value, label, color, width, height=80):
    inner = [
        Paragraph(value, ParagraphStyle("cv", parent=S_CARD_VALUE, textColor=color)),
        Spacer(1, 2),
        Paragraph(label, S_CARD_LABEL),
    ]
    return Table([[inner]], colWidths=[width], rowHeights=[height], style=[
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#f8fafc")),
        ("LINEABOVE", (0, 0), (-1, 0), 3, color),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ])


def table(rows, widths, header=True, font_size=10.2, aligns=None,
          row_height=None):
    data = []
    for r, row in enumerate(rows):
        out = []
        for c, cell in enumerate(row):
            if isinstance(cell, str):
                base = S_TABLE_HEAD if (header and r == 0) else (
                    S_TABLE_BODY_B if c == 0 and not (header and r == 0) else S_TABLE_BODY)
                al = "LEFT"
                if aligns and c < len(aligns):
                    al = aligns[c]
                out.append(Paragraph(cell, ParagraphStyle(
                    "cell", parent=base, fontSize=font_size,
                    leading=font_size * 1.24,
                    alignment={"LEFT": TA_LEFT, "RIGHT": TA_RIGHT,
                               "CENTER": TA_CENTER}[al])))
            else:
                out.append(cell)
        data.append(out)

    cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]
    if header:
        cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("LINEBELOW", (0, 0), (-1, 0), 0, NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, LIGHT]),
        ]
    else:
        cmds += [("ROWBACKGROUNDS", (0, 0), (-1, -1), [white, LIGHT])]
    cmds += [("LINEBELOW", (0, 0), (-1, -1), 0.4, BORDER)]
    t = Table(data, colWidths=widths, rowHeights=row_height, style=cmds)
    return t


def two_col(left, right, left_w, gap=22):
    right_w = 868 - left_w - gap
    return Table([[left, right]], colWidths=[left_w, right_w], style=[
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (1, 0), (1, 0), gap),
    ])


def callout(text, color=ORANGE, width=868):
    return Table([[Paragraph(text, S_BODY_SMALL)]], colWidths=[width], style=[
        ("BACKGROUND", (0, 0), (-1, -1), HexColor("#f8fafc")),
        ("LINEBEFORE", (0, 0), (0, -1), 3, color),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ])


def image(path, width):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    return Image(path, width=width, height=width * h / w)


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------

def draw_chrome(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, PAGE_H - 8, PAGE_W, 8, fill=1, stroke=0)
    canvas.setFillColor(ORANGE)
    canvas.rect(MARGIN_X, PAGE_H - 8, 96, 8, fill=1, stroke=0)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN_X, 34, PAGE_W - MARGIN_X, 34)
    canvas.setFont("DejaVu", 8)
    canvas.setFillColor(GRAY)
    canvas.drawString(MARGIN_X, 20,
                      "CBARCHI MCO1  \u00b7  tally_term_units  \u00b7  "
                      "ALCARAZ \u00b7 DIWA \u00b7 TAGLE")
    canvas.drawRightString(PAGE_W - MARGIN_X, 20, "%02d" % canvas.getPageNumber())
    canvas.restoreState()


def draw_title_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # faint grid
    canvas.setStrokeColor(Color(1, 1, 1, alpha=0.045))
    canvas.setLineWidth(0.7)
    for x in range(0, PAGE_W, 60):
        canvas.line(x, 0, x, PAGE_H)
    for y in range(0, PAGE_H, 60):
        canvas.line(0, y, PAGE_W, y)

    # accent bar
    canvas.setFillColor(ORANGE)
    canvas.rect(60, 452, 6, 52, fill=1, stroke=0)

    canvas.setFillColor(HexColor("#f0b27a"))
    canvas.setFont("DejaVu-Bold", 9.5)
    canvas.drawString(80, 489, "CBARCHI  \u00b7  MACHINE PROJECT 1")

    canvas.setFillColor(white)
    canvas.setFont("DejaVu-Bold", 31)
    canvas.drawString(60, 418, "x86-64 Assembly vs C vs Python")

    canvas.setFillColor(HexColor("#d9e2ec"))
    canvas.setFont("DejaVu", 15.5)
    canvas.drawString(60, 378, "Performance of tally_term_units() on large arrays")
    canvas.drawString(60, 356, "1,000,000  \u00b7  10,000,000  \u00b7  100,000,000 elements")

    canvas.setStrokeColor(Color(1, 1, 1, alpha=0.18))
    canvas.setLineWidth(1)
    canvas.line(60, 326, 610, 326)

    canvas.setFillColor(white)
    canvas.setFont("DejaVu-Bold", 13)
    canvas.drawString(60, 296, "ALCARAZ   \u00b7   DIWA   \u00b7   TAGLE")
    canvas.setFillColor(HexColor("#9fb3c8"))
    canvas.setFont("DejaVu", 10.5)
    canvas.drawString(60, 272, "December 2026  \u00b7  CachyOS Linux x86-64  \u00b7  "
                                "gcc 16.2.1  \u00b7  NASM 3.02  \u00b7  CPython 3.14")

    canvas.setFillColor(HexColor("#9fb3c8"))
    canvas.setFont("DejaVu", 10.5)
    canvas.drawString(60, 72, "Same function. Three languages. Identical results.")

    # result preview panel
    px, py, pw, ph = 690, 150, 210, 292
    canvas.setFillColor(Color(1, 1, 1, alpha=0.055))
    canvas.roundRect(px, py, pw, ph, 10, fill=1, stroke=0)
    canvas.setFillColor(HexColor("#9fb3c8"))
    canvas.setFont("DejaVu-Bold", 8.2)
    canvas.drawString(px + 18, py + ph - 24, "100,000,000 ELEMENTS  \u00b7  MEAN")

    entries = [
        ("48.2 ms", "Assembly", BLUE, 49),
        ("135.7 ms", "C", ORANGE, 81),
        ("3,318 ms", "Python", PURPLE, 180),
    ]
    for i, (value, label, color, barw) in enumerate(entries):
        y = py + ph - 64 - i * 82
        canvas.setFillColor(color)
        canvas.roundRect(px + 18, y - 10, barw, 7, 3, fill=1, stroke=0)
        canvas.setFillColor(white)
        canvas.setFont("DejaVu-Bold", 19)
        canvas.drawString(px + 18, y + 2, value)
        canvas.setFillColor(HexColor("#9fb3c8"))
        canvas.setFont("DejaVu", 9)
        canvas.drawString(px + 18, y + 26, label)

    canvas.setFillColor(HexColor("#627d98"))
    canvas.setFont("DejaVu", 7.5)
    canvas.drawString(px + 18, py + 12, "bar length \u221d log(time)")

    canvas.restoreState()


# ---------------------------------------------------------------------------
# Slide builder
# ---------------------------------------------------------------------------

class Deck:
    def __init__(self):
        self.story = []
        self.count = 0

    def add(self, kicker, title, content, title_style=S_TITLE):
        self.count += 1
        self.story.append(P(kicker, S_KICKER))
        self.story.append(P(title, title_style))
        self.story.extend(content)
        self.story.append(PageBreak())

    def finish(self):
        if self.story and isinstance(self.story[-1], PageBreak):
            self.story.pop()


# ---------------------------------------------------------------------------
# Slides
# ---------------------------------------------------------------------------

def build():
    deck = Deck()

    # --- 1. Title (drawn entirely by draw_title_page) ----------------------
    deck.story.append(Spacer(1, 1))
    deck.story.append(NextPageTemplate("content"))
    deck.story.append(PageBreak())

    # --- 2. Introduction ---------------------------------------------------
    left = [
        P("The <b>Course Flowchart Annotator</b> helps students plan a "
          "curriculum: courses are placed into terms and annotated as regular "
          "or already credited.", S_BODY),
        Spacer(1, 8),
        P("To answer \u201chow many units do I actually earn per term?\u201d the "
          "model scans every placed course and updates a small bucket array.",
          S_BODY),
        Spacer(1, 8),
        P("That operation is a classic <b>large-data, O(n) reduction</b>: three "
          "parallel byte arrays in, sixteen counters out. It is the most "
          "data-intensive function in the model, which makes it a good "
          "performance probe.", S_BODY),
    ]
    right = [
        P("PROJECT GOAL", style("goal", fontName="DejaVu-Bold", fontSize=9,
                                textColor=ORANGE, spaceAfter=7)),
        bullet("Implement <b>the same function</b> in x86-64 assembly, C and Python."),
        bullet("Call assembly <b>from C</b> through the platform ABI."),
        bullet("Benchmark at <b>1M, 10M and 100M</b> elements."),
        bullet("Verify that all three produce <b>identical output</b>."),
        bullet("Explain where the time goes \u2014 not just who wins."),
    ]
    deck.add("01  \u00b7  INTRODUCTION",
             "A data-heavy loop from the Course Flowchart Annotator",
             [two_col(left, right, 520), Spacer(1, 18),
              Table([[stat_card("3 \u00d7 n bytes", "input streamed once", BLUE, 270, 66),
                      stat_card("16", "output buckets", ORANGE, 270, 66),
                      stat_card("O(n)", "time complexity", PURPLE, 270, 66)]],
                    colWidths=[286, 286, 286], style=[
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]),
              Spacer(1, 12),
              P("One function, three implementations, one set of results.",
                S_CAPTION),
              Spacer(1, 10),
              callout("<b>Scope.</b> Following the update to the project "
                      "instructions, we selected <b>one</b> function \u2014 the "
                      "most data-intensive operation in the proposal \u2014 "
                      "instead of implementing two.")])

    # --- 3. Function -------------------------------------------------------
    sig = """void tally_term_units(
    const uint8_t *units,
    const uint8_t *credited,
    const uint8_t *term,
    long long      n,
    long long     *termTotals);"""
    core = """for (i = 0; i < n; i++)
    if (!credited[i])
        termTotals[term[i]] += units[i];"""
    example = """i          0   1   2   3   4   5
units      3   4   5   2   3   1
credited   0   1   0   0   1   0
term       0   1   2   0   2   1

termTotals = [5, 1, 5, 0, ...]"""
    param_rows = [
        ["Parameter", "Type", "Meaning"],
        ["units", "uint8_t[n]", "units earned by each course (1..5)"],
        ["credited", "uint8_t[n]", "1 = credited (counts 0), 0 = count"],
        ["term", "uint8_t[n]", "term bucket, 0..15"],
        ["n", "long long", "number of courses"],
        ["termTotals", "long long[16]", "output totals, zeroed by caller"],
    ]
    left = [
        code_block(sig, "c", 500, 9.3),
        Spacer(1, 10),
        code_block(core, "c", 500, 9.3, accent=ORANGE),
        Spacer(1, 10),
        P("<b>Reading the parameters:</b> the three arrays are parallel and "
          "have length <i>n</i>. Only the 16 counters are written.", S_BODY_SMALL),
    ]
    right = [
        table(param_rows, [78, 88, 158], font_size=8.1),
        Spacer(1, 10),
        P("<b>Rules</b>", S_BODY_SMALL),
        bullet("A credited course contributes <b>0</b> units "
               "(<i>CreditedAnnotatedCourse</i>).", True),
        bullet("<i>termTotals</i> must be zeroed and contain at least "
               "<i>max(term)+1</i> entries.", True),
        bullet("Time <b>O(n)</b>; extra space <b>O(1)</b> (16 counters).", True),
    ]
    deck.add("02  \u00b7  THE FUNCTION",
             "tally_term_units: a conditional scatter-add",
             [two_col(left, right, 520), Spacer(1, 6),
              code_block(example, "py", 600, 8.3, accent=GRAY),
              P("Example: five courses placed into three terms. "
                "Course 1 and course 4 are credited, so they add nothing.",
                S_CAPTION),
              Spacer(1, 8),
              callout("The entire output is <b>128 bytes</b> (16 \u00d7 8-byte "
                      "counters) \u2014 two cache lines. The three input arrays "
                      "are the only large data structure.", BLUE)],
             title_style=S_TITLE)

    # --- 4. Data and experiment design ------------------------------------
    layout = """memory layout (three parallel uint8_t arrays)

units     3 4 5 2 3 1 ...
credited  0 1 0 0 1 0 ...
term      0 1 2 0 2 1 ...

for each i:
    if credited[i] == 0:
        termTotals[term[i]] += units[i]

termTotals -> [ 5 | 1 | 5 | 0 | ... | 0 ]   (16 buckets)"""
    left = [code_block(layout, "c", 510, 8.6)]
    right = [
        P("DATA GENERATION", style("dg", fontName="DejaVu-Bold", fontSize=9,
                                   textColor=ORANGE, spaceAfter=7)),
        bullet("Deterministic <b>xorshift64</b>, seed "
               + code_span("88172645463325252") + "."),
        bullet("<b>units</b> \u2208 1..5, <b>credited</b> \u2248 10%, "
               "<b>term</b> \u2208 0..15."),
        bullet("The same generator and seed are implemented in C and Python, "
               "so every language sees <b>identical arrays</b>."),
        bullet("Sizes: <b>1M</b> (3 MB, fits 12 MB L3), <b>10M</b> (30 MB), "
               "<b>100M</b> (300 MB)."),
        bullet("<b>Checksum</b> = sum of the 16 buckets; compared across "
               "languages and sizes."),
    ]
    deck.add("03  \u00b7  DATA & EXPERIMENT DESIGN",
             "Three parallel byte arrays, one reproducible dataset",
             [two_col(left, right, 510), Spacer(1, 12),
              P("Sanity check: with mean 3 units and 90% of courses counted, "
                "the expected checksum is \u2248 2.7 \u00d7 n. "
                "Measured at 100M: <b>270,074,027</b>.", S_BODY_SMALL),
              Spacer(1, 12),
              table([["Array length", "Input size", "Fits in 12 MB L3?", "What it tests"],
                     ["1,000,000", "3 MB", "yes", "cache-resident baseline"],
                     ["10,000,000", "30 MB", "no", "exceeds L3"],
                     ["100,000,000", "300 MB", "no", "streaming / DRAM"]],
                    [140, 155, 185, 340], font_size=9.4,
                    aligns=["LEFT", "RIGHT", "CENTER", "LEFT"])])

    # --- 5. C implementation ----------------------------------------------
    c_code = """void tally_term_units_c(const uint8_t *units,
                         const uint8_t *credited,
                         const uint8_t *term,
                         long long n,
                         long long *termTotals)
{
    for (long long i = 0; i < n; i++) {
        if (!credited[i]) {
            termTotals[term[i]] += units[i];
        }
    }
}"""
    disasm = """cmpb   $0x0,(%rsi,%rax,1)   ; credited[i]
jne    .skip                 ; data-dependent
movzbl (%r10,%rax,1),%edx    ; term[i]
movzbl (%r9,%rax,1),%edi     ; units[i]
add    %rdi,(%r8,%rdx,8)     ; totals[term] += units
.skip: add $0x1,%rax
cmp    %rax,%rcx
jne    loop"""
    left = [
        code_block(c_code, "c", 500, 8.8),
        Spacer(1, 8),
        P("Compiled with <b>gcc 16.2.1 -O2 -std=c11</b>; marked "
          "<i>noinline</i> so the measured call is a real call.", S_BODY_SMALL),
    ]
    right = [
        P("WHAT GCC EMITTED", style("wg", fontName="DejaVu-Bold", fontSize=9,
                                    textColor=ORANGE, spaceAfter=6)),
        code_block(disasm, "asm", 320, 7.9),
        Spacer(1, 8),
        bullet("Clean and correct \u2014 but <b>-O2 keeps the branch</b>."),
        bullet("With 10% random credited, that branch is hard to predict."),
        bullet("<b>-O3</b> and <b>-march=native</b> produced the same branchy "
               "loop in our test."),
    ]
    deck.add("04  \u00b7  IMPLEMENTATION \u2014 C",
             "C: the readable reference loop",
             [two_col(left, right, 500), Spacer(1, 14),
              callout("<b>Takeaway.</b> C describes <i>what</i> to compute; the "
                      "compiler chose a branch. Assembly lets us decide <i>how</i> "
                      "\u2014 in this case, a branchless mask.", ORANGE)])

    # --- 6. Assembly implementation ---------------------------------------
    asm_code = """tally_term_units:
%ifdef WIN64
    mov  r11, [rsp+40]      ; 5th argument
    push rbx
%else
    push rbx
    mov  r9,  rcx           ; n
    mov  r11, r8            ; termTotals
    mov  r8,  rdx           ; term
    mov  rdx, rsi           ; credited
    mov  rcx, rdi           ; units
%endif
    test r9, r9
    jle  .done
    xor  eax, eax           ; i = 0
.loop:
    movzx r10d, byte [rdx+rax]   ; credited[i]
    dec   r10d                   ; 0 -> -1, 1 -> 0
    and   r10b, byte [rcx+rax]   ; mask & units[i]
    movzx r10d, r10b
    movzx ebx, byte [r8+rax]     ; term[i]
    add   [r11+rbx*8], r10       ; totals[term] += units
    inc   rax
    cmp   rax, r9
    jl    .loop
.done:
    pop  rbx
    ret"""
    abi_rows = [
        ["Argument", "Win64", "SysV"],
        ["units", "RCX", "RDI"],
        ["credited", "RDX", "RSI"],
        ["term", "R8", "RDX"],
        ["n", "R9", "RCX"],
        ["termTotals", "[RSP+40]", "R8"],
    ]
    left = [code_block(asm_code, "asm", 530, 7.8)]
    right = [
        P("THE BRANCHLESS TRICK", style("bt", fontName="DejaVu-Bold",
                                        fontSize=9, textColor=ORANGE,
                                        spaceAfter=6)),
        bullet("A credited byte is 0 or 1. <b>dec</b> makes 0 \u2192 0xFFFFFFFF "
               "and 1 \u2192 0."),
        bullet("<b>and</b> with <i>units[i]</i> then yields either the units "
               "or zero \u2014 no jump."),
        bullet("One <b>movzx</b> gets the term, then a single indexed "
               "<b>add</b> updates the bucket."),
        Spacer(1, 4),
        table(abi_rows, [86, 100, 74], font_size=8.2,
              aligns=["LEFT", "CENTER", "CENTER"]),
        Spacer(1, 4),
        P("Same source, two object formats: <b>-f elf64</b> on Linux and "
          "<b>-f win64 -DWIN64</b> on Windows.", S_CAPTION),
    ]
    deck.add("05  \u00b7  IMPLEMENTATION \u2014 x86-64",
             "Assembly: branchless scatter-add in one tight loop",
             [two_col(left, right, 540), Spacer(1, 14),
              callout("The <b>*8</b> scale is not decoration: <i>termTotals</i> "
                      "is <i>long long[16]</i>, so bucket <i>k</i> lives at byte "
                      "offset 8k. The 16 buckets sum to 270 million at 100M "
                      "elements; 64-bit counters keep the function safe for "
                      "much larger runs and match the C signature.", BLUE)])

    # --- 7. Python implementation -----------------------------------------
    py_code = """def tally_term_units_python(units, credited, term,
                             n, term_totals):
    for unit, is_credited, term_no in zip(
            units, credited, term):
        if is_credited == 0:
            term_totals[term_no] += unit"""
    py_bench = """start = time.perf_counter()
tally_term_units_python(units, credited, term,
                        n, term_totals)
end = time.perf_counter()"""
    left = [
        code_block(py_code, "py", 470, 9.2),
        Spacer(1, 10),
        P("Benchmark timing", style("bt2", fontName="DejaVu-Bold", fontSize=9,
                                    textColor=ORANGE, spaceAfter=5)),
        code_block(py_bench, "py", 470, 8.4),
    ]
    right = [
        bullet("<b>bytearray</b> holds one byte per value, matching "
               "<i>uint8_t</i>; a 16-element list holds the counters."),
        bullet("<b>zip</b> avoids manual indexing but still performs one "
               "Python-level iteration per element."),
        bullet("Same xorshift64 generator and seed as C, so the input is "
               "identical."),
        bullet("Run with <b>CPython 3.14.10</b>; timed with "
               + code_span("perf_counter") + "."),
        Spacer(1, 4),
        P("<b>No NumPy.</b> We are measuring the language and interpreter, "
          "not a compiled C library hiding behind Python syntax.", S_BODY_SMALL),
    ]
    deck.add("06  \u00b7  IMPLEMENTATION \u2014 PYTHON",
             "Python: the same algorithm at interpreter speed",
             [two_col(left, right, 490), Spacer(1, 16),
              Table([[stat_card("6", "lines of Python", PURPLE, 270, 66),
                      stat_card("13", "lines of C", ORANGE, 270, 66),
                      stat_card("26", "lines of assembly", BLUE, 270, 66)]],
                    colWidths=[286, 286, 286], style=[
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ]),
              Spacer(1, 8),
              P("Core implementation only; comments and benchmark harness excluded.",
                S_CAPTION)])

    # --- 8. Methodology ----------------------------------------------------
    env_rows = [
        ["Item", "Configuration"],
        ["CPU", "Intel Core i5-13420H, 4 P-cores + 4 E-cores, 12 threads"],
        ["Caches", "L1d 320 KiB, L2 7 MiB, L3 12 MiB"],
        ["Memory", "15 GB"],
        ["OS", "CachyOS Linux, kernel 7.3.8, x86-64"],
        ["C compiler", "gcc 16.2.1  \u2014  -O2 -Wall -Wextra -std=c11"],
        ["Assembler", "NASM 3.02  \u2014  -f elf64 -O2"],
        ["Python", "CPython 3.14.10, pure Python loop"],
    ]
    right = [
        P("PROTOCOL", style("pr", fontName="DejaVu-Bold", fontSize=9,
                            textColor=ORANGE, spaceAfter=7)),
        bullet("<b>5 measured runs</b> per process; <b>3 independent "
               "processes</b>; values below are means (spread &lt; 3%)."),
        bullet("One <b>warm-up</b> call per implementation, then timed runs."),
        bullet("Run order <b>rotated</b> (C \u2192 ASM \u2192 ASM-branchy) so no "
               "implementation always benefits from a warm cache."),
        bullet("Pinned to <b>CPU 2</b> (a P-core) with taskset; timer is "
               "<b>clock_gettime(CLOCK_MONOTONIC)</b>."),
        bullet("After every run, all 16 totals are compared byte-for-byte; "
               "the checksum is compared across languages."),
        bullet("Python uses the same 5-run protocol in one process "
               "(100M needs ~3.3 s per run)."),
    ]
    deck.add("07  \u00b7  METHODOLOGY",
             "How the measurements were taken",
             [two_col([table(env_rows, [90, 430], font_size=8.8)], right, 520),
              Spacer(1, 14),
              P("REPRODUCE THE MEASUREMENTS", style(
                  "repro", fontName="DejaVu-Bold", fontSize=9,
                  textColor=ORANGE, spaceAfter=5)),
              code_block(
                  "taskset -c 2 ./benchmark --runs 5 --csv results/native_results.csv\n"
                  "taskset -c 2 python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py "
                  "--runs 5 --csv results/python_results.csv",
                  "c", 830, 8.0)])

    # --- 9. Results table --------------------------------------------------
    res_rows = [
        ["Array length", "C (ms)", "Assembly (ms)", "Python (ms)",
         "C / ASM", "Python / ASM"],
        ["1,000,000", "1.344", "0.482", "34.365", "2.79\u00d7", "71.2\u00d7"],
        ["10,000,000", "13.527", "4.781", "328.123", "2.83\u00d7", "68.6\u00d7"],
        ["100,000,000", "135.727", "48.199", "3,318.294", "2.82\u00d7", "68.8\u00d7"],
    ]
    cards = Table([[stat_card("2.82\u00d7", "C \u2192 Assembly at 100M", ORANGE, 270, 74),
                    stat_card("68.8\u00d7", "Python \u2192 Assembly at 100M", PURPLE, 270, 74),
                    stat_card("0.48 ns", "per element in assembly", BLUE, 270, 74)]],
                  colWidths=[286, 286, 286], style=[
                      ("LEFTPADDING", (0, 0), (-1, -1), 0),
                      ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                      ("TOPPADDING", (0, 0), (-1, -1), 0),
                      ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                  ])
    deck.add("08  \u00b7  RESULTS",
             "Assembly is 2.8\u00d7 faster than C and 69\u00d7 faster than Python",
             [table(res_rows, [145, 108, 135, 135, 100, 120], font_size=11.6,
                    aligns=["LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"]),
              Spacer(1, 18), cards, Spacer(1, 14),
              P("Mean of 15 measured runs (3 processes \u00d7 5 runs) for C and "
                "assembly; 5 runs for Python. All checksums match: "
                "2,697,019 / 26,996,893 / 270,074,027.", S_CAPTION),
              Spacer(1, 12),
              two_col([
                  bullet("The C/ASM ratio is essentially constant: "
                         "<b>2.79\u00d7 \u2192 2.83\u00d7 \u2192 2.82\u00d7</b>. A cache "
                         "effect would grow with n."),
                  bullet("The absolute gap grows with n: <b>0.86 ms</b> at 1M, "
                         "<b>8.7 ms</b> at 10M, <b>87.5 ms</b> at 100M (C \u2212 ASM)."),
              ], [
                  bullet("Python/C is <b>24.3\u201325.6\u00d7</b>: the interpreter "
                         "adds a stable per-element cost rather than a one-time "
                         "startup fee."),
                  bullet("All three are within a few percent of perfect "
                         "linear scaling, so the ranking is not an artifact of "
                         "one particular size."),
              ], 424, 20)])

    # --- 10. Time vs n chart ----------------------------------------------
    deck.add("09  \u00b7  RESULTS \u2014 SCALING",
             "All three implementations scale linearly with n",
             [image(os.path.join(RESULTS, "chart_time.png"), 810),
              Spacer(1, 6),
              P("10\u00d7 more data \u2192 \u224810\u00d7 more time; the vertical "
                "gaps stay constant. There is no cache cliff at 100M "
                "(300 MB, far beyond the 12 MB L3) because the access pattern "
                "is sequential and prefetch-friendly.", S_BODY_SMALL)])

    # --- 11. Relative chart ------------------------------------------------
    deck.add("10  \u00b7  RESULTS \u2014 RELATIVE COST",
             "At 100M elements: 48 ms vs 136 ms vs 3.3 s",
             [image(os.path.join(RESULTS, "chart_relative.png"), 790),
              Spacer(1, 8),
              two_col([
                  bullet("Assembly finishes 100M elements in <b>48.2 ms</b>; "
                         "C needs <b>135.7 ms</b>; Python needs <b>3.32 s</b>."),
              ], [
                  bullet("The C/ASM ratio is stable at <b>2.79\u00d7, 2.83\u00d7, "
                         "2.82\u00d7</b> \u2014 a constant factor, not a cache effect."),
                  bullet("Python/ASM is <b>68.6\u201371.2\u00d7</b>; Python/C is "
                         "<b>24.3\u201325.6\u00d7</b>."),
              ], 380, 24)])

    # --- 12. Analysis: compute bound --------------------------------------
    per_rows = [
        ["n", "ASM ns/elem", "C ns/elem", "Python ns/elem", "ASM input rate"],
        ["1M", "0.482", "1.344", "34.37", "6.2 GB/s"],
        ["10M", "0.478", "1.353", "32.81", "6.3 GB/s"],
        ["100M", "0.482", "1.357", "33.18", "6.2 GB/s"],
    ]
    left = [
        table(per_rows, [62, 110, 100, 116, 118], font_size=9.6,
              aligns=["LEFT", "RIGHT", "RIGHT", "RIGHT", "RIGHT"]),
        Spacer(1, 10),
        P("Cycles per element at 4.6 GHz max turbo: assembly \u2248 2.2, "
          "C \u2248 6.2, Python \u2248 152. Actual clock may be lower; treat "
          "these as order-of-magnitude.", S_CAPTION),
    ]
    right = [
        bullet("Per-element time is <b>flat</b> from 3 MB (fits in L3) to "
               "300 MB (does not). Cache misses are not dominant."),
        bullet("The loop is <b>compute-bound</b>: the 16 counters stay in L1, "
               "and the limit is the work per element."),
        bullet("Assembly streams 3 input bytes per element at \u2248 6.2 GB/s; "
               "C at \u2248 2.2 GB/s; Python at \u2248 0.09 GB/s."),
        bullet("If this were memory-bound, the 100M case would be visibly "
               "slower per element than the 1M case. It is not."),
    ]
    deck.add("11  \u00b7  ANALYSIS",
             "The loop is compute-bound, not memory-bound",
             [two_col(left, right, 510), Spacer(1, 16),
              Table([[stat_card("300 MB", "input read at 100M", BLUE, 270, 66),
                      stat_card("128 B", "output written", ORANGE, 270, 66),
                      stat_card("2.3M : 1", "input-to-output ratio", PURPLE, 270, 66)]],
                    colWidths=[286, 286, 286], style=[
                        ("LEFTPADDING", (0, 0), (-1, -1), 0),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 0),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ])])

    # --- 13. Analysis: branchless -----------------------------------------
    deck.add("12  \u00b7  ANALYSIS",
             "Where the 2.8\u00d7 comes from: a mispredicted branch",
             [image(os.path.join(RESULTS, "chart_branchless.png"), 760),
              Spacer(1, 7),
              two_col([
                  bullet("C -O2 keeps <b>if (!credited[i])</b> as a branch. "
                         "With 10% random credited, about 1 in 10 iterations "
                         "mispredicts (\u224815\u201320 cycle penalty)."),
                  bullet("A <b>branchless C rewrite</b> "
                         "(<i>units[i] * (credited[i] ^ 1)</i>) reaches "
                         "<b>50.6 ms</b> \u2014 about 4% slower than assembly "
                         "(48.8 ms)."),
              ], [
                  bullet("The assembly replaces the branch with "
                         "<b>dec + and</b>, so every iteration executes "
                         "exactly one scatter-add."),
                  bullet("In the main harness, a <b>branchy assembly</b> "
                         "translation runs at 135.5 ms \u2014 essentially equal "
                         "to C at 135.7 ms. GCC\u2019s codegen is already tight."),
              ], 424, 20)])

    # --- 14. Analysis: Python ---------------------------------------------
    cards = Table([[stat_card("0.48 ns", "assembly", BLUE, 140, 76),
                    stat_card("1.36 ns", "C", ORANGE, 140, 76),
                    stat_card("33.2 ns", "Python", PURPLE, 140, 76)]],
                  colWidths=[150, 150, 150], style=[
                      ("LEFTPADDING", (0, 0), (-1, -1), 0),
                      ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                      ("TOPPADDING", (0, 0), (-1, -1), 0),
                      ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                  ])
    left = [
        P("COST PER ELEMENT AT 100M", style("cpe", fontName="DejaVu-Bold",
                                            fontSize=9, textColor=ORANGE,
                                            spaceAfter=8)),
        cards,
        Spacer(1, 14),
        bullet("CPython executes <b>bytecode</b>, not machine instructions: "
               "dispatch, tuple unpacking, integer boxing and list indexing "
               "are paid on every element."),
        bullet("<b>33 ns/element \u2248 150 CPU cycles</b>, versus 2.2 for "
               "assembly \u2014 about 69\u00d7 more work per element."),
    ]
    right = [
        P("WHY IT STILL MATTERS", style("wsm", fontName="DejaVu-Bold",
                                        fontSize=9, textColor=ORANGE,
                                        spaceAfter=8)),
        bullet("Time still scales <b>linearly</b>: the overhead is per element, "
               "not allocation or garbage collection."),
        bullet("<b>NumPy</b> would be fast, but <i>np.bincount</i> is a compiled "
               "C loop \u2014 it would measure C, not Python."),
        bullet("Python wins on <b>development time</b>: six lines versus "
               "thirteen in C and twenty-six in assembly, with no ABI or "
               "manual memory management."),
        bullet("Use it for prototyping and one-off analysis; move the inner "
               "loop to C or assembly when the data gets large."),
    ]
    deck.add("13  \u00b7  ANALYSIS",
             "Why Python is 69\u00d7 slower \u2014 and why that is expected",
             [two_col(left, right, 480), Spacer(1, 14),
              callout("Memory traffic is identical in all three "
                      "implementations. The 69\u00d7 gap is <b>CPU time spent "
                      "interpreting</b>, not extra data movement.", PURPLE)])

    # --- 15. Correctness ---------------------------------------------------
    check_rows = [
        ["n", "C checksum", "ASM checksum", "Python checksum", "Match"],
        ["1,000,000", "2,697,019", "2,697,019", "2,697,019", "yes"],
        ["10,000,000", "26,996,893", "26,996,893", "26,996,893", "yes"],
        ["100,000,000", "270,074,027", "270,074,027", "270,074,027", "yes"],
    ]
    left = [
        table(check_rows, [92, 112, 112, 120, 62], font_size=9.8,
              aligns=["LEFT", "RIGHT", "RIGHT", "RIGHT", "CENTER"]),
        Spacer(1, 10),
        P("The checksum is the sum of all 16 term totals. It is computed "
          "independently in each language and must agree exactly.", S_CAPTION),
    ]
    right = [
        bullet("<b>45 cross-check cases</b>: n \u2208 {0, 1, 2, 3, 15, 16, 17, "
               "1000, 100000} \u00d7 5 data patterns."),
        bullet("Patterns: mixed, all credited, none credited, maximum term, "
               "and alternating first/last term."),
        bullet("After <b>every</b> benchmark run, C, branchless ASM and branchy "
               "ASM totals are compared byte-for-byte."),
        bullet("Edge cases include <b>n = 0</b>, all-credited (all buckets "
               "must stay zero) and <b>term = 15</b>."),
        bullet("Run <b>make test</b> to reproduce the 45 checks; "
               "<b>make bench</b> reproduces the table."),
    ]
    deck.add("14  \u00b7  VERIFICATION",
             "Every implementation produced exactly the same answer",
             [two_col(left, right, 500), Spacer(1, 14),
              callout("<b>make test \u2192 45/45 passed.</b>  C, branchless ASM "
                      "and branchy ASM agree byte-for-byte; the Python checksum "
                      "matches at every size. No result was taken from an "
                      "unverified run.", GREEN)])

    # --- 16. Threats to validity ------------------------------------------
    left = [
        bullet("<b>Hardware.</b> One laptop CPU (i5-13420H). Different branch "
               "predictors, cache sizes and memory bandwidth will change "
               "absolute times and may shift the ratios."),
        bullet("<b>Compiler.</b> GCC 16.2.1 at -O2. Clang or MSVC may generate "
               "different code; -O3 / -march=native did not change this loop "
               "in our test."),
        bullet("<b>Data distribution.</b> 10% random credited is deliberately "
               "branch-unfriendly. At 0% or 100% credited the branch becomes "
               "predictable and much of the 2.8\u00d7 gap disappears."),
    ]
    right = [
        bullet("<b>Measurement.</b> Turbo/frequency scaling was not locked "
               "(no root access). Mitigated with CPU pinning, 5 runs \u00d7 3 "
               "processes, mean/median reporting; spread was &lt; 3%."),
        bullet("<b>Fairness.</b> The assembly is hand-optimized; the branchless "
               "C experiment separates the algorithm win from the language. "
               "Python is pure CPython, not NumPy or Cython."),
        bullet("<b>Scope.</b> One function, single-threaded, no SIMD. Results "
               "are a case study, not a universal ranking of the languages."),
    ]
    deck.add("15  \u00b7  DISCUSSION",
             "What could change these numbers?",
             [two_col(left, right, 424),
              Spacer(1, 12),
              P("The main conclusion is robust: a constant-factor gap that "
                "persists across 1M, 10M and 100M is a code-generation / "
                "execution-model effect, not measurement noise.", S_BODY_SMALL)])

    # --- 17. Conclusion ----------------------------------------------------
    def conclusion_item(number, color, title, text):
        badge = Table([[Paragraph('<font color="white"><b>%s</b></font>' % number,
                                  style("badge", fontSize=15, alignment=TA_CENTER))]],
                      colWidths=[30], rowHeights=[30], style=[
                          ("BACKGROUND", (0, 0), (-1, -1), color),
                          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                          ("LEFTPADDING", (0, 0), (-1, -1), 0),
                          ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                          ("TOPPADDING", (0, 0), (-1, -1), 0),
                          ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                      ])
        return Table([[badge, [P("<b>%s</b>" % title, S_BODY),
                               Spacer(1, 3), P(text, S_BODY_SMALL)]]],
                     colWidths=[44, 800], style=[
                         ("VALIGN", (0, 0), (-1, -1), "TOP"),
                         ("LEFTPADDING", (0, 0), (-1, -1), 0),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                         ("TOPPADDING", (0, 0), (-1, -1), 0),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                     ])

    items = [
        conclusion_item("1", BLUE,
                        "Assembly delivered 2.82\u00d7 over C and 68.8\u00d7 over Python",
                        "48.2 ms vs 135.7 ms vs 3.32 s at 100M elements. "
                        "The ratio is constant across all three sizes."),
        conclusion_item("2", ORANGE,
                        "The decisive optimization was branchless codegen, not instruction count",
                        "A branchless C rewrite came within 5% of assembly "
                        "(50.6 ms vs 48.8 ms). Assembly\u2019s value is control "
                        "and predictability."),
        conclusion_item("3", PURPLE,
                        "Choose the tool by workload",
                        "Assembly for hot inner loops, C for portable "
                        "performance, Python for productivity and prototyping. "
                        "All three scale linearly and agree exactly."),
    ]
    deck.add("16  \u00b7  CONCLUSION",
             "Takeaways",
             [items[0], Spacer(1, 12), items[1], Spacer(1, 12), items[2],
              Spacer(1, 14),
              P("Source code, tests, raw CSV results and this deck are in the "
                "repository. Reproduce with <b>make &amp;&amp; make test &amp;&amp; "
                "make bench</b> and <b>python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py</b>.",
                S_CAPTION),
              Spacer(1, 16),
              Table([[Paragraph('<font color="white"><b>Thank you. '
                                'Questions?</b></font>',
                                style("ty", fontName="DejaVu-Bold", fontSize=19,
                                      leading=23)),
                      Paragraph('<font color="#9fb3c8">'
                                'github.com/Sekai2129/26CBARCHI-MCO1<br/>'
                                'source \u00b7 tests \u00b7 raw CSV \u00b7 this deck'
                                '</font>',
                                style("repo", fontSize=9.4, leading=13,
                                      alignment=TA_RIGHT))]],
                     colWidths=[500, 368], rowHeights=[82], style=[
                         ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                         ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                         ("LEFTPADDING", (0, 0), (-1, -1), 20),
                         ("RIGHTPADDING", (0, 0), (-1, -1), 20),
                         ("TOPPADDING", (0, 0), (-1, -1), 0),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                     ])])

    deck.finish()
    return deck.story


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

def main():
    doc = BaseDocTemplate(
        OUTPUT, pagesize=(PAGE_W, PAGE_H),
        leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0,
        title="x86-64 Assembly vs C vs Python - CBARCHI MCO1",
        author="Alcaraz, Diwa, Tagle",
        subject="Performance of tally_term_units on large arrays",
    )
    title_frame = Frame(0, 0, PAGE_W, PAGE_H, leftPadding=0, rightPadding=0,
                        topPadding=0, bottomPadding=0, id="title")
    content_frame = Frame(MARGIN_X, FRAME_Y, PAGE_W - 2 * MARGIN_X, FRAME_H,
                          leftPadding=0, rightPadding=0, topPadding=0,
                          bottomPadding=0, id="content")
    doc.addPageTemplates([
        PageTemplate(id="title", frames=[title_frame], onPage=draw_title_page),
        PageTemplate(id="content", frames=[content_frame], onPage=draw_chrome),
    ])
    doc.build(build())
    print("wrote", OUTPUT)


if __name__ == "__main__":
    main()
