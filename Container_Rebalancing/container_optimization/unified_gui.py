"""
Container Rebalancing Optimization - Unified Interface
INSAT - Operations Research Project
"""

import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QSpinBox,
    QGroupBox, QTextEdit, QMessageBox, QHeaderView, QSplitter, QFrame,
    QDoubleSpinBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

try:
    from optimizer import ContainerOptimizer
except ImportError:
    ContainerOptimizer = None


# Shared style for all unified GUIs - Light Mode
UNIFIED_STYLE = """
    QMainWindow {
        background-color: #ffffff;
    }
    QWidget {
        background-color: #ffffff;
        color: #2c3e50;
    }
    QGroupBox {
        font-weight: bold;
        border: 2px solid #3498db;
        border-radius: 8px;
        margin-top: 10px;
        padding-top: 10px;
        background-color: #fafafa;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 5px;
        color: #2c3e50;
    }
    QLabel {
        color: #2c3e50;
        background-color: transparent;
    }
    QPushButton {
        background-color: #3498db;
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 5px;
        font-weight: bold;
        font-size: 12px;
    }
    QPushButton:hover {
        background-color: #2980b9;
    }
    QPushButton:pressed {
        background-color: #1c5980;
    }
    QPushButton:disabled {
        background-color: #bdc3c7;
    }
    QPushButton#solveBtn {
        background-color: #27ae60;
    }
    QPushButton#solveBtn:hover {
        background-color: #1e8449;
    }
    QPushButton#demoBtn {
        background-color: #9b59b6;
    }
    QPushButton#demoBtn:hover {
        background-color: #7d3c98;
    }
    QPushButton#clearBtn {
        background-color: #e74c3c;
    }
    QPushButton#clearBtn:hover {
        background-color: #c0392b;
    }
    QTableWidget {
        border: 1px solid #dcdde1;
        border-radius: 5px;
        background-color: #ffffff;
        gridline-color: #ecf0f1;
        color: #2c3e50;
    }
    QHeaderView::section {
        background-color: #3498db;
        color: white;
        padding: 8px;
        border: none;
        font-weight: bold;
    }
    QTextEdit {
        border: 1px solid #dcdde1;
        border-radius: 5px;
        background-color: #ffffff;
        color: #2c3e50;
    }
    QSpinBox, QDoubleSpinBox {
        padding: 5px;
        border: 1px solid #dcdde1;
        border-radius: 3px;
        background-color: #ffffff;
        color: #2c3e50;
    }
    QStatusBar {
        background-color: #f5f6fa;
        color: #2c3e50;
    }
"""


class SolverThread(QThread):
    """Background thread for solving"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self, data):
        super().__init__()
        self.data = data
    
    def run(self):
        try:
            optimizer = ContainerOptimizer()
            result = optimizer.solve(self.data, callback=lambda msg: self.progress.emit(msg))
            if result:
                self.finished.emit(result)
            else:
                self.error.emit("No solution found")
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")


class UnifiedContainerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.solver_thread = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("🚢 Container Rebalancing - INSAT")
        self.setGeometry(100, 100, 1200, 750)
        self.setStyleSheet(UNIFIED_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("🚢 Container Rebalancing Optimization")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        subtitle = QLabel("Minimize movement, access and fixed costs for container redistribution")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        main_layout.addWidget(subtitle)
        
        # Content splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel - Input
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Dimensions
        dim_group = QGroupBox("Problem Dimensions")
        dim_layout = QHBoxLayout()
        dim_layout.addWidget(QLabel("Items (I):"))
        self.items_spin = QSpinBox()
        self.items_spin.setRange(1, 20)
        self.items_spin.setValue(3)
        dim_layout.addWidget(self.items_spin)
        dim_layout.addWidget(QLabel("Containers (J):"))
        self.containers_spin = QSpinBox()
        self.containers_spin.setRange(1, 20)
        self.containers_spin.setValue(3)
        dim_layout.addWidget(self.containers_spin)
        dim_layout.addStretch()
        
        update_btn = QPushButton("Update Tables")
        update_btn.clicked.connect(self.update_tables)
        dim_layout.addWidget(update_btn)
        dim_group.setLayout(dim_layout)
        left_layout.addWidget(dim_group)
        
        # Items table (quantities)
        items_group = QGroupBox("Item Quantities (q_i)")
        items_layout = QVBoxLayout()
        self.items_table = QTableWidget()
        self.items_table.setColumnCount(2)
        self.items_table.setHorizontalHeaderLabels(["Item", "Quantity"])
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        items_layout.addWidget(self.items_table)
        items_group.setLayout(items_layout)
        left_layout.addWidget(items_group)
        
        # Containers table (capacities and fixed costs)
        containers_group = QGroupBox("Container Capacities & Fixed Costs")
        containers_layout = QVBoxLayout()
        self.containers_table = QTableWidget()
        self.containers_table.setColumnCount(3)
        self.containers_table.setHorizontalHeaderLabels(["Container", "Capacity", "Fixed Cost"])
        self.containers_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        containers_layout.addWidget(self.containers_table)
        containers_group.setLayout(containers_layout)
        left_layout.addWidget(containers_group)
        
        splitter.addWidget(left_panel)
        
        # Right Panel - Results
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        results_group = QGroupBox("Optimization Results")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setPlaceholderText("Results will appear here after solving...")
        results_layout.addWidget(self.results_text)
        
        results_group.setLayout(results_layout)
        right_layout.addWidget(results_group)
        
        splitter.addWidget(right_panel)
        splitter.setSizes([550, 550])
        
        main_layout.addWidget(splitter)
        
        # Action buttons
        btn_frame = QFrame()
        btn_layout = QHBoxLayout(btn_frame)
        btn_layout.setSpacing(15)
        
        demo_btn = QPushButton("📂 Load Demo")
        demo_btn.setObjectName("demoBtn")
        demo_btn.clicked.connect(self.load_demo)
        btn_layout.addWidget(demo_btn)
        
        self.solve_btn = QPushButton("🚀 Solve")
        self.solve_btn.setObjectName("solveBtn")
        self.solve_btn.clicked.connect(self.solve)
        btn_layout.addWidget(self.solve_btn)
        
        clear_btn = QPushButton("🗑️ Clear")
        clear_btn.setObjectName("clearBtn")
        clear_btn.clicked.connect(self.clear_all)
        btn_layout.addWidget(clear_btn)
        
        main_layout.addWidget(btn_frame)
        
        self.statusBar().showMessage("Ready - Click 'Load Demo' for sample data")
        
    def update_tables(self):
        n_items = self.items_spin.value()
        n_containers = self.containers_spin.value()
        
        # Update items table
        self.items_table.setRowCount(n_items)
        for i in range(n_items):
            self.items_table.setItem(i, 0, QTableWidgetItem(f"Item_{i+1}"))
            if not self.items_table.item(i, 1):
                self.items_table.setItem(i, 1, QTableWidgetItem("10"))
        
        # Update containers table
        self.containers_table.setRowCount(n_containers)
        for j in range(n_containers):
            self.containers_table.setItem(j, 0, QTableWidgetItem(f"C_{j+1}"))
            if not self.containers_table.item(j, 1):
                self.containers_table.setItem(j, 1, QTableWidgetItem("50"))
            if not self.containers_table.item(j, 2):
                self.containers_table.setItem(j, 2, QTableWidgetItem("100"))
                
    def load_demo(self):
        """Load demo data"""
        self.items_spin.setValue(3)
        self.containers_spin.setValue(3)
        
        # Demo items
        demo_items = [("Item_1", "15"), ("Item_2", "20"), ("Item_3", "10")]
        self.items_table.setRowCount(3)
        for i, (name, qty) in enumerate(demo_items):
            self.items_table.setItem(i, 0, QTableWidgetItem(name))
            self.items_table.setItem(i, 1, QTableWidgetItem(qty))
        
        # Demo containers
        demo_containers = [("C_1", "30", "100"), ("C_2", "25", "80"), ("C_3", "40", "120")]
        self.containers_table.setRowCount(3)
        for j, (name, cap, cost) in enumerate(demo_containers):
            self.containers_table.setItem(j, 0, QTableWidgetItem(name))
            self.containers_table.setItem(j, 1, QTableWidgetItem(cap))
            self.containers_table.setItem(j, 2, QTableWidgetItem(cost))
        
        self.statusBar().showMessage("Demo loaded: 3 items, 3 containers")
        self.results_text.clear()
        
    def clear_all(self):
        self.items_table.setRowCount(0)
        self.containers_table.setRowCount(0)
        self.results_text.clear()
        self.statusBar().showMessage("Cleared")
        
    def solve(self):
        if ContainerOptimizer is None:
            QMessageBox.critical(self, "Error", "Gurobi optimizer not available!")
            return
            
        # Build data dictionary
        items = []
        quantities = {}
        for i in range(self.items_table.rowCount()):
            item_name = self.items_table.item(i, 0)
            qty = self.items_table.item(i, 1)
            if item_name and qty:
                items.append(item_name.text())
                quantities[item_name.text()] = float(qty.text())
        
        containers = []
        capacities = {}
        fixed_costs = {}
        for j in range(self.containers_table.rowCount()):
            cont_name = self.containers_table.item(j, 0)
            cap = self.containers_table.item(j, 1)
            cost = self.containers_table.item(j, 2)
            if cont_name and cap and cost:
                containers.append(cont_name.text())
                capacities[cont_name.text()] = float(cap.text())
                fixed_costs[cont_name.text()] = float(cost.text())
        
        if not items or not containers:
            QMessageBox.warning(self, "Warning", "Please add items and containers!")
            return
        
        # Build simple initial allocation and costs
        initial_allocation = {}
        movement_costs = {}
        access_costs = {}
        
        for i in items:
            for j in containers:
                access_costs[(i, j)] = 1.0
                for k in containers:
                    if j != k:
                        movement_costs[(i, j, k)] = 5.0
        
        # Initial allocation: put all items in first container
        for i in items:
            initial_allocation[(i, containers[0])] = quantities[i]
        
        data = {
            'items': items,
            'containers': containers,
            'quantities': quantities,
            'capacities': capacities,
            'initial_allocation': initial_allocation,
            'movement_costs': movement_costs,
            'access_costs': access_costs,
            'fixed_costs': fixed_costs,
            'BigM': 1e6
        }
        
        self.solve_btn.setEnabled(False)
        self.solve_btn.setText("Solving...")
        self.statusBar().showMessage("Solving with Gurobi...")
        
        self.solver_thread = SolverThread(data)
        self.solver_thread.finished.connect(self.on_solved)
        self.solver_thread.error.connect(self.on_error)
        self.solver_thread.progress.connect(lambda msg: self.statusBar().showMessage(msg))
        self.solver_thread.start()
        
    def on_solved(self, result):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        
        text = "═" * 50 + "\n"
        text += "       OPTIMIZATION RESULTS\n"
        text += "═" * 50 + "\n\n"
        
        if result.get('status') == 'optimal':
            text += f"✅ Status: OPTIMAL SOLUTION FOUND\n"
            text += f"💰 Total Cost: {result.get('objective_value', 0):.2f}\n"
            text += f"⏱️ Solve Time: {result.get('solve_time', 0):.3f}s\n\n"
            
            text += "─" * 50 + "\n"
            text += "COST BREAKDOWN:\n"
            text += "─" * 50 + "\n"
            text += f"  • Movement Cost: {result.get('movement_cost', 0):.2f}\n"
            text += f"  • Access Cost: {result.get('access_cost', 0):.2f}\n"
            text += f"  • Fixed Cost: {result.get('fixed_cost', 0):.2f}\n\n"
            
            text += "─" * 50 + "\n"
            text += "OPEN CONTAINERS:\n"
            text += "─" * 50 + "\n"
            z = result.get('z', {})
            for j, is_open in z.items():
                status = "✅ OPEN" if is_open else "❌ CLOSED"
                text += f"  {j}: {status}\n"
            
            text += "\n" + "─" * 50 + "\n"
            text += "FINAL ALLOCATION:\n"
            text += "─" * 50 + "\n"
            x = result.get('x', {})
            for (i, j), val in x.items():
                text += f"  {i} → {j}: {val:.1f} units\n"
        else:
            text += f"❌ Status: {result.get('status', 'unknown')}\n"
            text += f"Message: {result.get('message', 'No details')}\n"
        
        self.results_text.setText(text)
        self.statusBar().showMessage("✅ Solution found!")
        
    def on_error(self, error_msg):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        QMessageBox.critical(self, "Error", error_msg)
        self.statusBar().showMessage("❌ Error occurred")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = UnifiedContainerGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
