"""
Facility Location - Market Allocation (UFL) - Unified Interface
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
    import gurobipy as gp
    from gurobipy import GRB
    GUROBI_AVAILABLE = True
except ImportError:
    GUROBI_AVAILABLE = False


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
        border: 2px solid #9b59b6;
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
        background-color: #9b59b6;
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 5px;
        font-weight: bold;
        font-size: 12px;
    }
    QPushButton:hover {
        background-color: #7d3c98;
    }
    QPushButton:pressed {
        background-color: #5b2c6f;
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
        background-color: #3498db;
    }
    QPushButton#demoBtn:hover {
        background-color: #2980b9;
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
        background-color: #9b59b6;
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


def solve_ufl(factories, markets, open_cost, capacity, prod_cost, demand, transport_cost):
    """Solve the Uncapacitated Facility Location problem"""
    if not GUROBI_AVAILABLE:
        return {"error": "Gurobi not available"}
    
    try:
        m = gp.Model("UFL")
        m.setParam('OutputFlag', 0)
        
        # Variables
        x = m.addVars(factories, vtype=GRB.BINARY, name="x")
        y = m.addVars(markets, factories, vtype=GRB.BINARY, name="y")
        
        # Objective
        m.setObjective(
            gp.quicksum(demand[i] * (transport_cost.get((j, i), 0) + prod_cost[j]) * y[i, j]
                        for i in markets for j in factories)
            + gp.quicksum(open_cost[j] * x[j] for j in factories),
            GRB.MINIMIZE
        )
        
        # Constraint 1: each market served by exactly one factory
        for i in markets:
            m.addConstr(gp.quicksum(y[i, j] for j in factories) == 1)
        
        # Constraint 2: can't serve if factory closed
        for i in markets:
            for j in factories:
                m.addConstr(y[i, j] <= x[j])
        
        # Constraint 3: capacity
        for j in factories:
            m.addConstr(gp.quicksum(demand[i] * y[i, j] for i in markets) <= capacity[j] * x[j])
        
        m.optimize()
        
        if m.Status == GRB.OPTIMAL:
            opened = [j for j in factories if x[j].X > 0.5]
            assignments = {}
            for i in markets:
                for j in factories:
                    if y[i, j].X > 0.5:
                        assignments[i] = {
                            "factory": j,
                            "demand": demand[i],
                            "transport_cost": transport_cost.get((j, i), 0),
                            "cost": demand[i] * (transport_cost.get((j, i), 0) + prod_cost[j])
                        }
                        break
            
            return {
                "status": "optimal",
                "opened_factories": opened,
                "assignments": assignments,
                "total_cost": m.ObjVal,
                "opening_cost": sum(open_cost[j] for j in opened),
                "transport_prod_cost": m.ObjVal - sum(open_cost[j] for j in opened)
            }
        else:
            return {"error": f"No optimal solution. Status: {m.Status}"}
            
    except Exception as e:
        return {"error": str(e)}


class SolverThread(QThread):
    """Background thread for solving"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, factories, markets, open_cost, capacity, prod_cost, demand, transport_cost):
        super().__init__()
        self.factories = factories
        self.markets = markets
        self.open_cost = open_cost
        self.capacity = capacity
        self.prod_cost = prod_cost
        self.demand = demand
        self.transport_cost = transport_cost
    
    def run(self):
        try:
            result = solve_ufl(
                self.factories, self.markets, self.open_cost,
                self.capacity, self.prod_cost, self.demand, self.transport_cost
            )
            if "error" in result:
                self.error.emit(result["error"])
            else:
                self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class UnifiedUFLGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.solver_thread = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("🏭 Facility-Market Optimizer (UFL) - INSAT")
        self.setGeometry(100, 100, 1200, 750)
        self.setStyleSheet(UNIFIED_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("🏭 Facility Location & Market Allocation")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        subtitle = QLabel("Minimize total cost: opening + production + transport")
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
        dim_layout.addWidget(QLabel("Factories:"))
        self.factories_spin = QSpinBox()
        self.factories_spin.setRange(1, 10)
        self.factories_spin.setValue(3)
        dim_layout.addWidget(self.factories_spin)
        dim_layout.addWidget(QLabel("Markets:"))
        self.markets_spin = QSpinBox()
        self.markets_spin.setRange(1, 10)
        self.markets_spin.setValue(4)
        dim_layout.addWidget(self.markets_spin)
        dim_layout.addStretch()
        
        update_btn = QPushButton("Update Tables")
        update_btn.clicked.connect(self.update_tables)
        dim_layout.addWidget(update_btn)
        dim_group.setLayout(dim_layout)
        left_layout.addWidget(dim_group)
        
        # Factories table
        factories_group = QGroupBox("Factories (Open Cost, Capacity, Prod Cost)")
        factories_layout = QVBoxLayout()
        self.factories_table = QTableWidget()
        self.factories_table.setColumnCount(4)
        self.factories_table.setHorizontalHeaderLabels(["Factory", "Open Cost", "Capacity", "Prod Cost"])
        self.factories_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        factories_layout.addWidget(self.factories_table)
        factories_group.setLayout(factories_layout)
        left_layout.addWidget(factories_group)
        
        # Markets table
        markets_group = QGroupBox("Markets (Demand)")
        markets_layout = QVBoxLayout()
        self.markets_table = QTableWidget()
        self.markets_table.setColumnCount(2)
        self.markets_table.setHorizontalHeaderLabels(["Market", "Demand"])
        self.markets_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        markets_layout.addWidget(self.markets_table)
        markets_group.setLayout(markets_layout)
        left_layout.addWidget(markets_group)
        
        # Transport costs table
        transport_group = QGroupBox("Transport Costs (Factory → Market)")
        transport_layout = QVBoxLayout()
        self.transport_table = QTableWidget()
        self.transport_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        transport_layout.addWidget(self.transport_table)
        transport_group.setLayout(transport_layout)
        left_layout.addWidget(transport_group)
        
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
        splitter.setSizes([600, 500])
        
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
        n_factories = self.factories_spin.value()
        n_markets = self.markets_spin.value()
        
        # Update factories table
        self.factories_table.setRowCount(n_factories)
        for i in range(n_factories):
            if not self.factories_table.item(i, 0):
                self.factories_table.setItem(i, 0, QTableWidgetItem(f"F{i+1}"))
            if not self.factories_table.item(i, 1):
                self.factories_table.setItem(i, 1, QTableWidgetItem("1000"))
            if not self.factories_table.item(i, 2):
                self.factories_table.setItem(i, 2, QTableWidgetItem("100"))
            if not self.factories_table.item(i, 3):
                self.factories_table.setItem(i, 3, QTableWidgetItem("5"))
        
        # Update markets table
        self.markets_table.setRowCount(n_markets)
        for i in range(n_markets):
            if not self.markets_table.item(i, 0):
                self.markets_table.setItem(i, 0, QTableWidgetItem(f"M{i+1}"))
            if not self.markets_table.item(i, 1):
                self.markets_table.setItem(i, 1, QTableWidgetItem("20"))
        
        # Update transport table
        self.transport_table.setRowCount(n_factories)
        self.transport_table.setColumnCount(n_markets + 1)
        headers = ["Factory"] + [f"M{i+1}" for i in range(n_markets)]
        self.transport_table.setHorizontalHeaderLabels(headers)
        
        for i in range(n_factories):
            self.transport_table.setItem(i, 0, QTableWidgetItem(f"F{i+1}"))
            for j in range(n_markets):
                if not self.transport_table.item(i, j+1):
                    self.transport_table.setItem(i, j+1, QTableWidgetItem("10"))
                    
    def load_demo(self):
        """Load demo data"""
        self.factories_spin.setValue(3)
        self.markets_spin.setValue(4)
        
        # Demo factories
        demo_factories = [
            ("F1", "1000", "80", "5"),
            ("F2", "1500", "100", "4"),
            ("F3", "1200", "90", "6"),
        ]
        self.factories_table.setRowCount(3)
        for i, (name, open_c, cap, prod) in enumerate(demo_factories):
            self.factories_table.setItem(i, 0, QTableWidgetItem(name))
            self.factories_table.setItem(i, 1, QTableWidgetItem(open_c))
            self.factories_table.setItem(i, 2, QTableWidgetItem(cap))
            self.factories_table.setItem(i, 3, QTableWidgetItem(prod))
        
        # Demo markets
        demo_markets = [
            ("M1", "25"),
            ("M2", "30"),
            ("M3", "20"),
            ("M4", "35"),
        ]
        self.markets_table.setRowCount(4)
        for i, (name, demand) in enumerate(demo_markets):
            self.markets_table.setItem(i, 0, QTableWidgetItem(name))
            self.markets_table.setItem(i, 1, QTableWidgetItem(demand))
        
        # Demo transport costs
        demo_transport = [
            ["F1", "8", "12", "10", "15"],
            ["F2", "10", "8", "14", "9"],
            ["F3", "12", "10", "8", "11"],
        ]
        self.transport_table.setRowCount(3)
        self.transport_table.setColumnCount(5)
        self.transport_table.setHorizontalHeaderLabels(["Factory", "M1", "M2", "M3", "M4"])
        for i, row in enumerate(demo_transport):
            for j, val in enumerate(row):
                self.transport_table.setItem(i, j, QTableWidgetItem(val))
        
        self.statusBar().showMessage("Demo loaded: 3 factories, 4 markets")
        self.results_text.clear()
        
    def clear_all(self):
        self.factories_table.setRowCount(0)
        self.markets_table.setRowCount(0)
        self.transport_table.setRowCount(0)
        self.results_text.clear()
        self.statusBar().showMessage("Cleared")
        
    def solve(self):
        if not GUROBI_AVAILABLE:
            QMessageBox.critical(self, "Error", "Gurobi not available!")
            return
        
        # Parse data
        factories = []
        open_cost = {}
        capacity = {}
        prod_cost = {}
        
        for i in range(self.factories_table.rowCount()):
            name = self.factories_table.item(i, 0)
            oc = self.factories_table.item(i, 1)
            cap = self.factories_table.item(i, 2)
            pc = self.factories_table.item(i, 3)
            if name and oc and cap and pc:
                f = name.text()
                factories.append(f)
                open_cost[f] = float(oc.text())
                capacity[f] = float(cap.text())
                prod_cost[f] = float(pc.text())
        
        markets = []
        demand = {}
        for i in range(self.markets_table.rowCount()):
            name = self.markets_table.item(i, 0)
            d = self.markets_table.item(i, 1)
            if name and d:
                m = name.text()
                markets.append(m)
                demand[m] = float(d.text())
        
        transport_cost = {}
        for i in range(self.transport_table.rowCount()):
            f_item = self.transport_table.item(i, 0)
            if f_item:
                f = f_item.text()
                for j in range(1, self.transport_table.columnCount()):
                    if j-1 < len(markets):
                        t_item = self.transport_table.item(i, j)
                        if t_item:
                            transport_cost[(f, markets[j-1])] = float(t_item.text())
        
        if not factories or not markets:
            QMessageBox.warning(self, "Warning", "Please add factories and markets!")
            return
        
        self.solve_btn.setEnabled(False)
        self.solve_btn.setText("Solving...")
        self.statusBar().showMessage("Solving with Gurobi...")
        
        self.solver_thread = SolverThread(
            factories, markets, open_cost, capacity, prod_cost, demand, transport_cost
        )
        self.solver_thread.finished.connect(self.on_solved)
        self.solver_thread.error.connect(self.on_error)
        self.solver_thread.start()
        
    def on_solved(self, result):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        
        text = "═" * 50 + "\n"
        text += "       OPTIMIZATION RESULTS\n"
        text += "═" * 50 + "\n\n"
        
        text += f"✅ Status: OPTIMAL SOLUTION FOUND\n"
        text += f"💰 Total Cost: {result['total_cost']:.2f}\n\n"
        
        text += "─" * 50 + "\n"
        text += "COST BREAKDOWN:\n"
        text += "─" * 50 + "\n"
        text += f"  • Opening Cost: {result['opening_cost']:.2f}\n"
        text += f"  • Transport + Production: {result['transport_prod_cost']:.2f}\n\n"
        
        text += "─" * 50 + "\n"
        text += "OPENED FACTORIES:\n"
        text += "─" * 50 + "\n"
        for f in result['opened_factories']:
            text += f"  ✅ {f}\n"
        
        text += "\n" + "─" * 50 + "\n"
        text += "MARKET ASSIGNMENTS:\n"
        text += "─" * 50 + "\n"
        for market, info in result['assignments'].items():
            text += f"  {market} → {info['factory']}\n"
            text += f"     Demand: {info['demand']}, Transport: {info['transport_cost']}, Cost: {info['cost']:.2f}\n"
        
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
    window = UnifiedUFLGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
