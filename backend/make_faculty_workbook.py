"""Builds CHROMA_2027_Faculty_Sheet.xlsx from the current database. Run from the backend folder:
    .venv\\Scripts\\python.exe make_faculty_workbook.py
Upload the file to Google Drive and open it as a Google Sheet."""
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from app.database import get_connection, init_database
from app.workbook_sync import SPECS

init_database()
HELPERS = {"schedules": ("event_name", "events", "event_id"), "registration": ("event_name", "events", "event_id")}
META = ["status", "data_type", "last_updated", "source", "updated_by"]

README = [
    "CHROMA 2027 faculty sheet",
    "",
    "1. Edit any cell in the tabs: Events, Schedule, Venues, Stalls, Registration, FAQs, Help_Contacts. The chatbot picks up changes about every 60 seconds.",
    "2. Status: only rows marked Confirmed are shown to students. Set Pending to hide a row. Deleting a row also hides it.",
    "3. Data_Type: write Sample for placeholder data and Official once an organizer has confirmed it. Students are told when timings are sample.",
    "4. Add a new event: add a row in Events with a new event_id, then a row in Schedule and one in Registration using the same event_id.",
    "5. An event's venue is set in the Events tab (venue_id, from the Venues tab). The fee is set in the Registration tab.",
    "6. Times look like 09:30. Dates are 2027-01-07, 2027-01-08 or 2027-01-09.",
    "7. A row with a mistake keeps its last good version, and the problem is shown in the Faculty panel. Do not rename the tabs or the header row.",
    "8. Never put personal data (student names, phone numbers) in this sheet.",
]

conn = get_connection()
wb = Workbook()
ws = wb.active
ws.title = "READ ME"
for i, line in enumerate(README, 1):
    ws.cell(i, 1, line).font = Font(bold=(i == 1), size=14 if i == 1 else 11)
ws.column_dimensions["A"].width = 130

for table, spec in SPECS.items():
    db_cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    cols = [spec["pk"]] + [c for c in spec["cols"] if c in db_cols and c != "venue_id" or c == "venue_id" and table == "events"]
    if table == "schedules":
        cols = [c for c in cols if c != "venue_id"]
    helper = HELPERS.get(table)
    header = list(cols)
    if helper:
        header.insert(2, helper[0])
    header += [m for m in META if m == "status" or m == "data_type" or m in db_cols]
    sheet = wb.create_sheet(spec["tab"])
    sheet.append(header)
    for row in conn.execute(f"SELECT * FROM {table} ORDER BY 1"):
        r = dict(row)
        out = []
        for h in header:
            if helper and h == helper[0]:
                found = conn.execute(f"SELECT event_name FROM events WHERE event_id = ?", (r["event_id"],)).fetchone()
                out.append(found[0] if found else "")
            elif h == "data_type":
                out.append("Sample" if r.get("is_sample_data") else "Official")
            else:
                out.append(r.get(h, ""))
        sheet.append(["" if v is None else str(v) for v in out])
    for cell_row in sheet.iter_rows():
        for cell in cell_row:
            cell.number_format = "@"
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="4F46E5")
    sheet.freeze_panes = "B2"
    for i, h in enumerate(header, 1):
        sheet.column_dimensions[sheet.cell(1, i).column_letter].width = 44 if h in {"description", "answer", "checklist", "procedure", "rules", "objectives", "eligibility"} else 22
    last = max(sheet.max_row, 300)
    for name, options in (("status", "Pending,Confirmed"), ("data_type", "Sample,Official")):
        if name in header:
            letter = sheet.cell(1, header.index(name) + 1).column_letter
            check = DataValidation(type="list", formula1=f'"{options}"', allow_blank=False)
            sheet.add_data_validation(check)
            check.add(f"{letter}2:{letter}{last}")

out = sys.argv[1] if len(sys.argv) > 1 else "CHROMA_2027_Faculty_Sheet.xlsx"
wb.save(out)
print("Saved", out)
