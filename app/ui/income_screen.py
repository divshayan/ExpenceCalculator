"""First screen: collect monthly income for both people, fixed costs each already pays,
and calculate income-weighted split percentages."""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QPushButton, QLabel,
    QMessageBox, QTableWidget, QTableWidgetItem, QComboBox, QGroupBox
)
from PySide6.QtCore import Signal

from app.storage import save_income, load_income

FIXED_COST_COLUMNS = ["Description", "Amount", "Paid by"]


class IncomeScreen(QWidget):
    completed = Signal(dict)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Monthly Income & Fixed Costs Setup")
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)

        form = QFormLayout()
        self.name1_input = QLineEdit("Person 1")
        self.income1_input = QLineEdit()
        self.income1_input.setPlaceholderText("e.g. 32000")

        self.name2_input = QLineEdit("Person 2")
        self.income2_input = QLineEdit()
        self.income2_input.setPlaceholderText("e.g. 28000")

        self.name1_input.textChanged.connect(self._refresh_person_labels)
        self.name2_input.textChanged.connect(self._refresh_person_labels)

        form.addRow("Name:", self.name1_input)
        form.addRow("Monthly income:", self.income1_input)
        form.addRow("Name:", self.name2_input)
        form.addRow("Monthly income:", self.income2_input)
        layout.addLayout(form)

        # Fixed costs section
        fixed_group = QGroupBox("Fixed costs (already paid individually each month)")
        fixed_layout = QVBoxLayout(fixed_group)

        self.fixed_table = QTableWidget(0, len(FIXED_COST_COLUMNS))
        self.fixed_table.setHorizontalHeaderLabels(FIXED_COST_COLUMNS)
        self.fixed_table.horizontalHeader().setStretchLastSection(True)
        fixed_layout.addWidget(self.fixed_table)

        row_buttons = QHBoxLayout()
        self.add_row_button = QPushButton("+ Add row")
        self.add_row_button.clicked.connect(lambda: self._add_fixed_cost_row())
        self.remove_row_button = QPushButton("Remove selected row")
        self.remove_row_button.clicked.connect(self._remove_selected_row)
        row_buttons.addWidget(self.add_row_button)
        row_buttons.addWidget(self.remove_row_button)
        fixed_layout.addLayout(row_buttons)

        layout.addWidget(fixed_group)

        self.result_label = QLabel("")
        layout.addWidget(self.result_label)

        self.continue_button = QPushButton("Save & Continue")
        self.continue_button.clicked.connect(self.on_continue)
        layout.addWidget(self.continue_button)

        self._prefill_existing()

    def _current_names(self):
        name1 = self.name1_input.text().strip() or "Person 1"
        name2 = self.name2_input.text().strip() or "Person 2"
        return name1, name2

    def _refresh_person_labels(self):
        name1, name2 = self._current_names()
        for row in range(self.fixed_table.rowCount()):
            combo = self.fixed_table.cellWidget(row, 2)
            if combo is None:
                continue
            current_data = combo.currentData()
            combo.blockSignals(True)
            combo.setItemText(0, name1)
            combo.setItemText(1, name2)
            combo.blockSignals(False)
            index = combo.findData(current_data)
            if index >= 0:
                combo.setCurrentIndex(index)

    def _add_fixed_cost_row(self, description="", amount="", person="person1"):
        name1, name2 = self._current_names()
        row = self.fixed_table.rowCount()
        self.fixed_table.insertRow(row)

        desc_item = QTableWidgetItem(description)
        self.fixed_table.setItem(row, 0, desc_item)

        amount_item = QTableWidgetItem(str(amount) if amount != "" else "")
        self.fixed_table.setItem(row, 1, amount_item)

        combo = QComboBox()
        combo.addItem(name1, userData="person1")
        combo.addItem(name2, userData="person2")
        index = combo.findData(person)
        if index >= 0:
            combo.setCurrentIndex(index)
        self.fixed_table.setCellWidget(row, 2, combo)

    def _remove_selected_row(self):
        selected = self.fixed_table.currentRow()
        if selected >= 0:
            self.fixed_table.removeRow(selected)

    def _collect_fixed_costs(self):
        fixed_costs = []
        for row in range(self.fixed_table.rowCount()):
            desc_item = self.fixed_table.item(row, 0)
            amount_item = self.fixed_table.item(row, 1)
            combo = self.fixed_table.cellWidget(row, 2)

            description = desc_item.text().strip() if desc_item else ""
            amount_text = amount_item.text().strip() if amount_item else ""

            if not description and not amount_text:
                continue  # skip fully empty rows

            try:
                amount = float(amount_text)
            except ValueError:
                raise ValueError(f"Row {row + 1}: fixed cost amount must be a number.")

            person = combo.currentData() if combo else "person1"
            fixed_costs.append({
                "description": description or "(no description)",
                "amount": amount,
                "person": person,
            })
        return fixed_costs

    def _prefill_existing(self):
        existing = load_income()
        if not existing:
            return
        self.name1_input.setText(existing["person1"]["name"])
        self.income1_input.setText(str(existing["person1"]["income"]))
        self.name2_input.setText(existing["person2"]["name"])
        self.income2_input.setText(str(existing["person2"]["income"]))

        for fc in existing.get("fixed_costs", []):
            self._add_fixed_cost_row(fc["description"], fc["amount"], fc["person"])

    def on_continue(self):
        try:
            income1 = float(self.income1_input.text().strip())
            income2 = float(self.income2_input.text().strip())
        except ValueError:
            QMessageBox.warning(self, "Invalid input", "Please enter numeric income values.")
            return

        if income1 < 0 or income2 < 0:
            QMessageBox.warning(self, "Invalid input", "Income cannot be negative.")
            return

        try:
            fixed_costs = self._collect_fixed_costs()
        except ValueError as e:
            QMessageBox.warning(self, "Invalid fixed cost", str(e))
            return

        name1, name2 = self._current_names()

        payload = save_income(name1, income1, name2, income2, fixed_costs)

        self.result_label.setText(
            f"{name1}: {payload['person1']['percentage']:.1f}% "
            f"(fixed costs: {payload['person1']['fixed_costs_total']:.2f})   |   "
            f"{name2}: {payload['person2']['percentage']:.1f}% "
            f"(fixed costs: {payload['person2']['fixed_costs_total']:.2f})"
        )

        self.completed.emit(payload)
