from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from flask import send_file

HEADER_FILL = PatternFill('solid', fgColor='2F6FA6')
HEADER_FONT = Font(color='FFFFFF', bold=True)

def export_rows(filename, sheet_name, headers, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal='center')
    for row in rows:
        ws.append(list(row))
    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col) if col else 10
        ws.column_dimensions[col[0].column_letter].width = min(max(max_len + 2, 10), 40)
    bio = BytesIO()
    wb.save(bio)
    bio.seek(0)
    return send_file(bio, as_attachment=True, download_name=filename, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
