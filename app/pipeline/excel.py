from datetime import datetime
from pathlib import Path

import pandas as pd

COORD_COLUMNS = {"Longitude", "Latitude"}


def write_excel(path: Path, sheets: dict[str, pd.DataFrame], title: str,
                about: list[tuple[str, str | int]]) -> None:
    """A formatted workbook: an About sheet first, then one sheet per table."""
    with pd.ExcelWriter(path, engine="xlsxwriter") as xw:
        book = xw.book
        head = book.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0B3D91",
                                "border": 1, "align": "center", "valign": "vcenter",
                                "text_wrap": True})
        bold = book.add_format({"bold": True})
        big = book.add_format({"bold": True, "font_size": 14})
        four = book.add_format({"num_format": "0.0000"})
        six = book.add_format({"num_format": "0.000000"})
        thousands = book.add_format({"num_format": "#,##0", "align": "left"})

        ws = book.add_worksheet("About")
        ws.write(0, 0, title, big)
        ws.write(1, 0, "GLOF Monitoring Dashboard")
        info = about + [("Generated", datetime.now().strftime("%d %b %Y %H:%M")),
                        ("Sheets", ", ".join(sheets))]
        for r, (key, value) in enumerate(info, start=3):
            ws.write(r, 0, key, bold)
            if isinstance(value, int):
                ws.write_number(r, 1, value, thousands)
            else:
                ws.write(r, 1, value)
        ws.set_column(0, 0, 18)
        ws.set_column(1, 1, 80)

        for name, df in sheets.items():
            df.to_excel(xw, sheet_name=name, index=False, startrow=1, header=False)
            sh = xw.sheets[name]
            for c, col in enumerate(df.columns):
                sh.write(0, c, col, head)
                if pd.api.types.is_float_dtype(df[col]):
                    sh.set_column(c, c, 14, six if col in COORD_COLUMNS else four)
                else:
                    sh.set_column(c, c, max(10, len(col) + 4))
            sh.set_row(0, 30)
            sh.freeze_panes(1, 0)
            sh.autofilter(0, 0, len(df), len(df.columns) - 1)
