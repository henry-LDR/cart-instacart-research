"""Shared Excel styling: blue=editable input, orange=manual mgmt-reported KPI (verify), black=formula/computed."""
from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

NAVY = "1F3864"
BLUE_INPUT = "0000CC"
INPUT_FILL = "DDEBF7"
MGMT_FILL = "FCE4D6"
COMPUTED = "000000"
GREY = "808080"
RED = "C00000"
GREEN = "1B5E20"
HEADER_FILL = "1F3864"
SUBHEAD_FILL = "D9E1F2"
TOTAL_FILL = "F2F2F2"

FONT_TITLE = Font(name="Calibri", size=16, bold=True, color=NAVY)
FONT_SUB = Font(name="Calibri", size=11, italic=True, color=GREY)
FONT_HEADER = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
FONT_SUBHEAD = Font(name="Calibri", size=11, bold=True, color=NAVY)
FONT_LABEL = Font(name="Calibri", size=10, color=COMPUTED)
FONT_INPUT = Font(name="Calibri", size=10, color=BLUE_INPUT, bold=True)
FONT_COMPUTED = Font(name="Calibri", size=10, color=COMPUTED)
FONT_TOTAL = Font(name="Calibri", size=10, bold=True, color=COMPUTED)
FONT_SRC = Font(name="Calibri", size=8, italic=True, color=GREY)
FONT_RED = Font(name="Calibri", size=10, bold=True, color=RED)
FONT_GREEN = Font(name="Calibri", size=10, bold=True, color=GREEN)
FONT_NOTE = Font(name="Calibri", size=9, color=COMPUTED)

FILL_HEADER = PatternFill("solid", fgColor=HEADER_FILL)
FILL_SUBHEAD = PatternFill("solid", fgColor=SUBHEAD_FILL)
FILL_INPUT = PatternFill("solid", fgColor=INPUT_FILL)
FILL_MGMT = PatternFill("solid", fgColor=MGMT_FILL)
FILL_TOTAL = PatternFill("solid", fgColor=TOTAL_FILL)

_thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)
_top = Side(style="thin", color="000000")
BORDER_TOP = Border(top=_top)

ALIGN_L = Alignment(horizontal="left", vertical="center", wrap_text=False)
ALIGN_R = Alignment(horizontal="right", vertical="center")
ALIGN_C = Alignment(horizontal="center", vertical="center")
ALIGN_WRAP = Alignment(horizontal="left", vertical="top", wrap_text=True)

FMT_USD_M = '#,##0.0;(#,##0.0)'
FMT_USD_M0 = '#,##0;(#,##0)'
FMT_PCT = '0.0%;(0.0%)'
FMT_PCT2 = '0.00%'
FMT_X = '0.0"x"'
FMT_EPS = '$0.00;($0.00)'
FMT_PRICE = '$#,##0.00'
FMT_SH = '#,##0.0'
FMT_NUM = '#,##0.0'
