from copy import copy
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

BASE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BASE_DIR / "generated"
GENERATED_DIR.mkdir(exist_ok=True)

GROUP_NAME_CELL = "B5"
DUE_DATE_CELL = "G5"
HEADER_ROW = 8
DATA_START_ROW = 9
TEMPLATE_DATA_ROWS = 7  # rows 9..15 in the original template
TEMPLATE_LAST_DATA_ROW = DATA_START_ROW + TEMPLATE_DATA_ROWS - 1  # 15
TEMPLATE_TOTAL_ROW = TEMPLATE_LAST_DATA_ROW + 1  # 16

LINK_FONT_COLOR = "0563C1"


def _remove_tables(ws):
    for name in list(ws.tables.keys()):
        del ws.tables[name]


def _copy_row_style(ws, src_row, dst_row, min_col=1, max_col=8):
    for col in range(min_col, max_col + 1):
        src_cell = ws.cell(row=src_row, column=col)
        dst_cell = ws.cell(row=dst_row, column=col)
        dst_cell.font = copy(src_cell.font)
        dst_cell.border = copy(src_cell.border)
        dst_cell.fill = copy(src_cell.fill)
        dst_cell.alignment = copy(src_cell.alignment)
        dst_cell.number_format = src_cell.number_format
    src_height = ws.row_dimensions[src_row].height
    if src_height is not None:
        ws.row_dimensions[dst_row].height = src_height


def _adjust_row_count(ws, item_count):
    if item_count > TEMPLATE_DATA_ROWS:
        extra = item_count - TEMPLATE_DATA_ROWS
        ws.insert_rows(TEMPLATE_TOTAL_ROW, amount=extra)
        for i in range(extra):
            _copy_row_style(ws, TEMPLATE_LAST_DATA_ROW, TEMPLATE_TOTAL_ROW + i)
    elif item_count < TEMPLATE_DATA_ROWS:
        missing = TEMPLATE_DATA_ROWS - item_count
        start = DATA_START_ROW + item_count
        ws.delete_rows(start, amount=missing)


def generate_request_excel(template_path, group_name, items, group_id, template_id):
    wb = openpyxl.load_workbook(template_path)
    ws = wb.worksheets[0]

    _remove_tables(ws)

    ws[GROUP_NAME_CELL] = group_name
    ws[DUE_DATE_CELL] = None

    item_count = len(items)
    _adjust_row_count(ws, item_count)

    last_data_row = DATA_START_ROW - 1
    for idx, item in enumerate(items):
        row = DATA_START_ROW + idx
        last_data_row = row
        ws.cell(row=row, column=1, value=idx + 1)  # 품번
        ws.cell(row=row, column=2, value=item["name"])  # 품목
        ws.cell(row=row, column=3, value=item.get("spec") or "")  # 규격
        ws.cell(row=row, column=4, value=item["qty"])  # 수량
        ws.cell(row=row, column=5, value=item["unit_price"])  # 단가
        ws.cell(row=row, column=6, value=f"=D{row}*E{row}")  # 금액

        link = (item.get("link") or "").strip()
        g_cell = ws.cell(row=row, column=7)
        g_cell.hyperlink = None  # clear any stale hyperlink carried over from the template
        g_cell.value = link
        if link:
            g_cell.hyperlink = link
            old_font = g_cell.font
            g_cell.font = Font(
                name=old_font.name,
                size=old_font.size,
                bold=old_font.bold,
                italic=old_font.italic,
                underline="single",
                color=LINK_FONT_COLOR,
            )

        ws.cell(row=row, column=8, value=item.get("note") or "")  # 비고

    total_row = last_data_row + 1
    ws.cell(row=total_row, column=6, value=f"=SUM(F{DATA_START_ROW}:F{last_data_row})")

    total_amount = sum(item["qty"] * item["unit_price"] for item in items)

    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    out_filename = f"req_{timestamp}_{group_id}_{template_id}.xlsx"
    out_path = GENERATED_DIR / out_filename
    wb.save(out_path)

    return out_filename, total_amount
