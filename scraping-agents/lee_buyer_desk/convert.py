"""Convert XLSX exports to workbench JSON without executing spreadsheet formulas."""
import json
import sys
import openpyxl

book = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=False)
out = []
for sheet in book:
    rows = sheet.values
    keys = [str(k or '').strip() for k in next(rows, ())]
    if not keys:
        continue
    if not all(keys) or len(keys)!=len(set(keys)):
        raise ValueError(f'Check duplicate or empty headers in {sheet.title}')
    for row in rows:
        if any(v is not None for v in row):
            out.append(dict(zip(keys,row)))
with open(sys.argv[2], 'x',encoding='utf-8') as f:
    json.dump(out,f,ensure_ascii=False,default=str)
