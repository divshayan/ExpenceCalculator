"""Second screen: load the credit-card invoice, review each transaction one at a time
using arrow keys, watch the output build live on the right, then see the final settlement."""
import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout, QLabel, QPushButton,
    QFileDialog, QTableWidget, QTableWidgetItem, QMessageBox
)

from app.excel_parser import parse_invoice
from app.storage import load_income
from app.settlement import compute_settlement
from app.excel_exporter import export_processed_rows

class ReviewScreen(QWidget):
    finished = Signal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Review Transactions")
        self.setMinimumSize(950, 520)
        self.setFocusPolicy(Qt.StrongFocus)

        self.income_data = load_income()
        self.transactions = []
        self.processed_rows = []
        self.current_index = 0

        name1, name2 = self._names()
        self.output_columns = ["Date", "Merchant", "Amount", "Currency", "Cardholder", "Decision", f"{name1} share", f"{name2} share"]

        root = QVBoxLayout(self)

        top_bar = QHBoxLayout()
        self.load_button = QPushButton("Load Invoice (.xlsx)")
        self.load_button.setFocusPolicy(Qt.NoFocus)
        self.load_button.clicked.connect(self.on_load_file)
        self.undo_button = QPushButton("Undo last row")
        self.undo_button.setFocusPolicy(Qt.NoFocus)
        self.undo_button.clicked.connect(self.on_undo)
        self.export_button = QPushButton("Export to Excel")
        self.export_button.setFocusPolicy(Qt.NoFocus)
        self.export_button.clicked.connect(self.on_export)
        self.file_label = QLabel("No file loaded")
        top_bar.addWidget(self.load_button)
        top_bar.addWidget(self.undo_button)
        top_bar.addWidget(self.export_button)
        top_bar.addWidget(self.file_label)
        top_bar.addStretch()
        root.addLayout(top_bar)

        main_area = QHBoxLayout()

        left_box = QGroupBox("Current transaction")
        left_layout = QVBoxLayout(left_box)

        self.progress_label = QLabel("")
        left_layout.addWidget(self.progress_label)

        form = QFormLayout()
        self.date_value = QLabel("-")
        self.merchant_value = QLabel("-")
        self.amount_value = QLabel("-")
        self.currency_value = QLabel("-")
        self.cardholder_value = QLabel("-")
        form.addRow("Date:", self.date_value)
        form.addRow("Merchant:", self.merchant_value)
        form.addRow("Amount:", self.amount_value)
        form.addRow("Currency:", self.currency_value)
        form.addRow("Cardholder:", self.cardholder_value)
        left_layout.addLayout(form)

        self.legend_label = QLabel("")
        self.legend_label.setWordWrap(True)
        self._update_legend()
        left_layout.addWidget(self.legend_label)
        left_layout.addStretch()

        main_area.addWidget(left_box, 1)

        right_box = QGroupBox("Output (sanity check)")
        right_layout = QVBoxLayout(right_box)
        self.output_table = QTableWidget(0, len(self.output_columns))
        self.output_table.setHorizontalHeaderLabels(self.output_columns)
        self.output_table.setFocusPolicy(Qt.NoFocus)
        self.output_table.horizontalHeader().setStretchLastSection(True)
        right_layout.addWidget(self.output_table)
        main_area.addWidget(right_box, 2)

        root.addLayout(main_area)

        self.result_label = QLabel("")
        self.result_label.setWordWrap(True)
        root.addWidget(self.result_label)

    def _names(self):
        if self.income_data:
            return self.income_data["person1"]["name"], self.income_data["person2"]["name"]
        return "Person 1", "Person 2"

    def _update_legend(self):
        name1, name2 = self._names()
        if self.income_data:
            p1 = self.income_data["person1"]["percentage"]
            p2 = self.income_data["person2"]["percentage"]
            pct_text = f"{p1:.1f}% / {p2:.1f}%"
            fixed1 = self.income_data["person1"]["fixed_costs_total"]
            fixed2 = self.income_data["person2"]["fixed_costs_total"]
            fixed_text = f"\nFixed costs on file: {name1} {fixed1:.2f} / {name2} {fixed2:.2f}"
        else:
            pct_text = "n/a"
            fixed_text = ""
        self.legend_label.setText(
            "← Left: 100% to " + name1 + "\n"
            "→ Right: 100% to " + name2 + "\n"
            "↓ Down: split by income % (" + pct_text + ")\n"
            "↑ Up: split 50 / 50\n"
            "Backspace or 'Undo last row': undo the previous row"
            + fixed_text
        )

    def refresh_income(self):
        """Re-read income/fixed-cost data from disk and update the legend accordingly.
        Call this whenever the Income tab may have changed (e.g. switching tabs)."""
        self.income_data = load_income()
        self._update_legend()

    def on_load_file(self):
        if self.income_data is None:
            QMessageBox.warning(self, "Missing income data", "Set up income first.")
            return

        filepath, _ = QFileDialog.getOpenFileName(self, "Select invoice", "", "Excel Files (*.xlsx)")
        if not filepath:
            return

        try:
            self.transactions = parse_invoice(filepath)
        except ValueError as e:
            QMessageBox.critical(self, "Could not parse file", str(e))
            return

        if not self.transactions:
            QMessageBox.warning(self, "No transactions found", "No transaction rows were found below the header.")
            return

        # Re-read income data fresh in case fixed costs were edited since this screen opened
        self.refresh_income()

        self.file_label.setText(os.path.basename(filepath))
        self.processed_rows = []
        self.output_table.setRowCount(0)
        self.current_index = 0
        self.result_label.setText("")
        self._update_legend()
        self._show_current_row()
        self.setFocus()

    def _show_current_row(self):
        if self.current_index >= len(self.transactions):
            self._finish()
            return

        tx = self.transactions[self.current_index]
        self.progress_label.setText(f"Row {self.current_index + 1} of {len(self.transactions)}")
        self.date_value.setText(str(tx["date"]))
        self.merchant_value.setText(str(tx["merchant"]))
        self.amount_value.setText(f"{tx['amount']:.2f}")
        self.currency_value.setText(str(tx["currency"] or ""))
        self.cardholder_value.setText(str(tx["cardholder"] or ""))

    def keyPressEvent(self, event):
        if not self.transactions:
            super().keyPressEvent(event)
            return

        key = event.key()
        if key in (Qt.Key_Backspace, Qt.Key_Z):
            self.on_undo()
            return

        if self.current_index >= len(self.transactions):
            super().keyPressEvent(event)
            return

        name1, name2 = self._names()
        if key == Qt.Key_Left:
            self._apply_decision(f"100% -> {name1}", 1.0, 0.0)
        elif key == Qt.Key_Right:
            self._apply_decision(f"100% -> {name2}", 0.0, 1.0)
        elif key == Qt.Key_Up:
            self._apply_decision("50 / 50", 0.5, 0.5)
        elif key == Qt.Key_Down:
            pct1 = (self.income_data["person1"]["percentage"] / 100) if self.income_data else 0.5
            pct2 = (self.income_data["person2"]["percentage"] / 100) if self.income_data else 0.5
            self._apply_decision("Weighted %", pct1, pct2)
        else:
            super().keyPressEvent(event)

    def on_undo(self):
        if not self.processed_rows:
            return

        self.processed_rows.pop()

        last_row_index = self.output_table.rowCount() - 1
        if last_row_index >= 0:
            self.output_table.removeRow(last_row_index)

        self.current_index -= 1
        self.result_label.setText("")
        self._show_current_row()
        self.setFocus()

    def on_export(self):
        if not self.processed_rows:
            QMessageBox.information(self, "Nothing to export", "No processed rows yet.")
            return

        default_name = "reviewed_transactions.xlsx"
        filepath, _ = QFileDialog.getSaveFileName(self, "Save reviewed transactions", default_name, "Excel Files (*.xlsx)")
        if not filepath:
            return

        settlement = None
        if self.income_data and self.current_index >= len(self.transactions):
            settlement = compute_settlement(self.processed_rows, self.income_data)

        try:
            name1, name2 = self._names()
            export_processed_rows(filepath, self.processed_rows, name1, name2, settlement)
        except Exception as e:
            QMessageBox.critical(self, "Export failed", str(e))
            return

        QMessageBox.information(self, "Exported", f"Saved to {filepath}")

    def _apply_decision(self, decision_label, ratio1, ratio2):
        tx = self.transactions[self.current_index]
        amount = tx["amount"]
        share1 = amount * ratio1
        share2 = amount * ratio2

        row_record = dict(tx)
        row_record["decision"] = decision_label
        row_record["share1"] = share1
        row_record["share2"] = share2
        self.processed_rows.append(row_record)

        self._append_output_row(row_record)

        self.current_index += 1
        self._show_current_row()

    def _append_output_row(self, row_record):
        row = self.output_table.rowCount()
        self.output_table.insertRow(row)
        values = [
            str(row_record["date"]),
            str(row_record["merchant"]),
            f"{row_record['amount']:.2f}",
            str(row_record["currency"] or ""),
            str(row_record["cardholder"] or ""),
            row_record["decision"],
            f"{row_record['share1']:.2f}",
            f"{row_record['share2']:.2f}",
        ]
        for col, value in enumerate(values):
            self.output_table.setItem(row, col, QTableWidgetItem(value))
        self.output_table.scrollToBottom()

    def _finish(self):
        self.progress_label.setText("All rows handled.")
        if not self.income_data:
            self.result_label.setText("Done, but income data is missing so the final numbers couldn't be computed.")
            return

        settlement = compute_settlement(self.processed_rows, self.income_data)
        name1, name2 = self._names()

        lines = [
            f"Credit-card invoice — {name1}: {settlement['owed1']:.2f}   |   {name2}: {settlement['owed2']:.2f}",
            "",
            f"Fixed costs — {settlement['fixed_summary']}",
        ]
        self.result_label.setText("\n".join(lines))
        self.finished.emit(settlement)
