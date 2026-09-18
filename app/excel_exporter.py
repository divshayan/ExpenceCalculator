"""Exports the reviewed transactions (the right-panel sanity-check rows) to a new xlsx file."""
import openpyxl


def export_processed_rows(filepath, processed_rows, name1, name2, settlement=None):
    columns = ["Date", "Merchant", "Amount", "Currency", "Cardholder", "Decision", f"{name1} share", f"{name2} share"]

    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.title = "Reviewed Transactions"
    sheet.append(columns)

    for row in processed_rows:
        sheet.append([
            row["date"],
            row["merchant"],
            row["amount"],
            row["currency"],
            row["cardholder"],
            row["decision"],
            row["share1"],
            row["share2"],
        ])

    if settlement:
        sheet.append([])
        sheet.append(["Summary"])
        sheet.append([f"{name1} credit-card share (total)", settlement["owed1"]])
        sheet.append([f"{name2} credit-card share (total)", settlement["owed2"]])
        sheet.append([f"Fixed-cost balance ({name1} paid vs weighted fair share)", settlement["fixed_balance_1"]])
        sheet.append([settlement["fixed_summary"]])

    wb.save(filepath)
