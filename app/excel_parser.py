"""Parses a credit-card invoice Excel file: locates the transaction header row
(matching the Swedish column names) and extracts every transaction below it."""
import re
import openpyxl

REQUIRED_COLUMNS = ["Transaktionsdatum", "Inköpsställe", "Belopp", "Valuta", "Kortinnehavare"]


def _normalize(value):
    return str(value).strip().lower() if value is not None else ""


def _parse_amount(raw):
    if isinstance(raw, (int, float)):
        return float(raw)
    text = re.sub(r"[^0-9,.\-]", "", str(raw))
    if "," in text and "." not in text:
        text = text.replace(",", ".")
    elif "," in text and "." in text:
        # dot = thousands separator, comma = decimal separator (Swedish formatting)
        text = text.replace(".", "").replace(",", ".")
    return float(text)


def parse_invoice(filepath):
    """
    Returns a list of dicts, one per transaction row, with keys:
    date, merchant, amount, currency, cardholder
    Raises ValueError if the header row can't be found.
    """
    wb = openpyxl.load_workbook(filepath, data_only=True)
    sheet = wb.active

    header_row_index = None
    column_index = {}
    required_normalized = [_normalize(c) for c in REQUIRED_COLUMNS]

    for row in sheet.iter_rows(min_row=1, max_row=sheet.max_row):
        values = [_normalize(cell.value) for cell in row]
        if all(req in values for req in required_normalized):
            header_row_index = row[0].row
            for idx, cell in enumerate(row):
                norm = _normalize(cell.value)
                if norm in required_normalized:
                    original_name = REQUIRED_COLUMNS[required_normalized.index(norm)]
                    column_index[original_name] = idx
            break

    if header_row_index is None:
        raise ValueError("Could not find a header row containing: " + ", ".join(REQUIRED_COLUMNS))

    transactions = []
    for row in sheet.iter_rows(min_row=header_row_index + 1, max_row=sheet.max_row):
        date_cell = row[column_index["Transaktionsdatum"]]
        if date_cell.value in (None, ""):
            break  # end of transaction list (summary/footer rows have no date)

        merchant_cell = row[column_index["Inköpsställe"]]
        amount_cell = row[column_index["Belopp"]]
        currency_cell = row[column_index["Valuta"]]
        cardholder_cell = row[column_index["Kortinnehavare"]]

        try:
            amount = _parse_amount(amount_cell.value)
        except (TypeError, ValueError):
            continue  # skip rows without a valid amount

        transactions.append({
            "date": date_cell.value,
            "merchant": merchant_cell.value,
            "amount": amount,
            "currency": currency_cell.value,
            "cardholder": cardholder_cell.value,
        })

    return transactions
