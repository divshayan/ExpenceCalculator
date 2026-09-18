import sys
from PySide6.QtWidgets import QApplication, QTabWidget

from app.ui.income_screen import IncomeScreen
from app.ui.review_screen import ReviewScreen


def main():
    app = QApplication(sys.argv)

    tabs = QTabWidget()
    tabs.setWindowTitle("Expense Calculator")

    income_screen = IncomeScreen()
    review_screen = ReviewScreen()

    tabs.addTab(income_screen, "Income && Fixed Costs")
    tabs.addTab(review_screen, "Review Invoice")

    def on_income_saved(payload):
        review_screen.refresh_income()
        tabs.setCurrentWidget(review_screen)

    def on_tab_changed(index):
        if tabs.widget(index) is review_screen:
            review_screen.refresh_income()
            review_screen.setFocus()

    income_screen.completed.connect(on_income_saved)
    tabs.currentChanged.connect(on_tab_changed)

    tabs.resize(1000, 640)
    tabs.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
