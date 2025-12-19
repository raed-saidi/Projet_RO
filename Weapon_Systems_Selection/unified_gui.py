"""
Weapon Systems Selection Optimizer - Unified Interface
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
        border: 2px solid #f39c12;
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
        background-color: #f39c12;
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 5px;
        font-weight: bold;
        font-size: 12px;
    }
    QPushButton:hover {
        background-color: #d68910;
    }
    QPushButton:pressed {
        background-color: #b9770e;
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
        background-color: #f39c12;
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


def solve_weapon_selection(systems, budget, min_capability):
    """Solve weapon systems selection problem"""
    if not GUROBI_AVAILABLE:
        return {"status": "error", "message": "Gurobi not available"}
    
    try:
        n = len(systems)
        if n == 0:
            return {"status": "error", "message": "No systems provided"}
        
        model = gp.Model("WeaponSystems")
        model.setParam('OutputFlag', 0)
        
        # Decision variables
        x = model.addVars(n, vtype=GRB.INTEGER, lb=0, name="x")
        
        # Objective: Maximize effectiveness
        model.setObjective(
            gp.quicksum(systems[i]['effectiveness'] * x[i] for i in range(n)),
            GRB.MAXIMIZE
        )
        
        # Constraint 1: Budget
        model.addConstr(
            gp.quicksum(systems[i]['cost'] * x[i] for i in range(n)) <= budget,
            name="budget"
        )
        
        # Constraint 2: Max quantity per system
        for i in range(n):
            model.addConstr(x[i] <= systems[i]['max_qty'], name=f"max_{i}")
        
        # Constraint 3: Minimum capability
        if min_capability > 0:
            model.addConstr(
                gp.quicksum(systems[i]['capability'] * x[i] for i in range(n)) >= min_capability,
                name="min_capability"
            )
        
        model.optimize()
        
        if model.status == GRB.OPTIMAL:
            selected = []
            total_cost = 0
            total_effectiveness = 0
            total_capability = 0
            
            for i in range(n):
                qty = int(x[i].X)
                if qty > 0:
                    selected.append({
                        'name': systems[i]['name'],
                        'quantity': qty,
                        'cost': systems[i]['cost'] * qty,
                        'effectiveness': systems[i]['effectiveness'] * qty,
                        'capability': systems[i]['capability'] * qty
                    })
                    total_cost += systems[i]['cost'] * qty
                    total_effectiveness += systems[i]['effectiveness'] * qty
                    total_capability += systems[i]['capability'] * qty
            
            return {
                'status': 'optimal',
                'selected': selected,
                'total_cost': total_cost,
                'total_effectiveness': total_effectiveness,
                'total_capability': total_capability,
                'budget_used': (total_cost / budget * 100) if budget > 0 else 0
            }
        elif model.status == GRB.INFEASIBLE:
            return {'status': 'infeasible', 'message': 'No feasible solution. Try increasing budget or reducing requirements.'}
        else:
            return {'status': 'error', 'message': f'Solver status: {model.status}'}
            
    except Exception as e:
        return {'status': 'error', 'message': str(e)}


class SolverThread(QThread):
    """Background thread for solving"""
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, systems, budget, min_capability):
        super().__init__()
        self.systems = systems
        self.budget = budget
        self.min_capability = min_capability
    
    def run(self):
        try:
            result = solve_weapon_selection(self.systems, self.budget, self.min_capability)
            if result['status'] == 'optimal':
                self.finished.emit(result)
            else:
                self.error.emit(result.get('message', 'Unknown error'))
        except Exception as e:
            self.error.emit(str(e))


class UnifiedWeaponGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.solver_thread = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("🎯 Weapon Systems Selector - INSAT")
        self.setGeometry(100, 100, 1200, 750)
        self.setStyleSheet(UNIFIED_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("🎯 Weapon Systems Selection Optimizer")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        subtitle = QLabel("Maximize effectiveness under budget constraints")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        main_layout.addWidget(subtitle)
        
        # Content splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel - Input
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Budget and constraints
        budget_group = QGroupBox("Budget & Requirements")
        budget_layout = QHBoxLayout()
        
        budget_layout.addWidget(QLabel("Budget (M$):"))
        self.budget_spin = QDoubleSpinBox()
        self.budget_spin.setRange(100, 50000)
        self.budget_spin.setValue(5000)
        self.budget_spin.setSingleStep(100)
        budget_layout.addWidget(self.budget_spin)
        
        budget_layout.addWidget(QLabel("Min Capability:"))
        self.capability_spin = QDoubleSpinBox()
        self.capability_spin.setRange(0, 10000)
        self.capability_spin.setValue(500)
        budget_layout.addWidget(self.capability_spin)
        
        budget_layout.addStretch()
        budget_group.setLayout(budget_layout)
        left_layout.addWidget(budget_group)
        
        # Systems table
        systems_group = QGroupBox("Weapon Systems")
        systems_layout = QVBoxLayout()
        
        self.systems_table = QTableWidget()
        self.systems_table.setColumnCount(5)
        self.systems_table.setHorizontalHeaderLabels([
            "System Name", "Cost (M$)", "Effectiveness", "Capability", "Max Qty"
        ])
        self.systems_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        systems_layout.addWidget(self.systems_table)
        
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("+ Add System")
        add_btn.clicked.connect(self.add_system)
        btn_layout.addWidget(add_btn)
        
        remove_btn = QPushButton("- Remove")
        remove_btn.clicked.connect(self.remove_system)
        btn_layout.addWidget(remove_btn)
        systems_layout.addLayout(btn_layout)
        
        systems_group.setLayout(systems_layout)
        left_layout.addWidget(systems_group)
        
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
        
    def add_system(self):
        row = self.systems_table.rowCount()
        self.systems_table.insertRow(row)
        self.systems_table.setItem(row, 0, QTableWidgetItem(f"System_{row+1}"))
        self.systems_table.setItem(row, 1, QTableWidgetItem("100"))
        self.systems_table.setItem(row, 2, QTableWidgetItem("50"))
        self.systems_table.setItem(row, 3, QTableWidgetItem("30"))
        self.systems_table.setItem(row, 4, QTableWidgetItem("10"))
        
    def remove_system(self):
        row = self.systems_table.currentRow()
        if row >= 0:
            self.systems_table.removeRow(row)
            
    def load_demo(self):
        """Load demo data"""
        self.systems_table.setRowCount(0)
        
        # Demo weapon systems
        demo_systems = [
            ("Fighter Jet F-35", "150", "90", "80", "5"),
            ("Tank M1A2", "8", "70", "60", "20"),
            ("Missile System", "25", "85", "75", "15"),
            ("Attack Helicopter", "35", "75", "65", "10"),
            ("Naval Destroyer", "200", "95", "90", "3"),
            ("Drone Squadron", "12", "60", "50", "25"),
        ]
        
        for name, cost, eff, cap, max_qty in demo_systems:
            row = self.systems_table.rowCount()
            self.systems_table.insertRow(row)
            self.systems_table.setItem(row, 0, QTableWidgetItem(name))
            self.systems_table.setItem(row, 1, QTableWidgetItem(cost))
            self.systems_table.setItem(row, 2, QTableWidgetItem(eff))
            self.systems_table.setItem(row, 3, QTableWidgetItem(cap))
            self.systems_table.setItem(row, 4, QTableWidgetItem(max_qty))
        
        self.budget_spin.setValue(2000)
        self.capability_spin.setValue(500)
        
        self.statusBar().showMessage("Demo loaded: 6 weapon systems, $2000M budget")
        self.results_text.clear()
        
    def clear_all(self):
        self.systems_table.setRowCount(0)
        self.results_text.clear()
        self.statusBar().showMessage("Cleared")
        
    def solve(self):
        if not GUROBI_AVAILABLE:
            QMessageBox.critical(self, "Error", "Gurobi not available!")
            return
        
        # Parse systems
        systems = []
        for i in range(self.systems_table.rowCount()):
            try:
                name = self.systems_table.item(i, 0).text()
                cost = float(self.systems_table.item(i, 1).text())
                effectiveness = float(self.systems_table.item(i, 2).text())
                capability = float(self.systems_table.item(i, 3).text())
                max_qty = int(self.systems_table.item(i, 4).text())
                
                systems.append({
                    'name': name,
                    'cost': cost,
                    'effectiveness': effectiveness,
                    'capability': capability,
                    'max_qty': max_qty
                })
            except (ValueError, AttributeError):
                pass
        
        if not systems:
            QMessageBox.warning(self, "Warning", "Please add weapon systems!")
            return
        
        budget = self.budget_spin.value()
        min_capability = self.capability_spin.value()
        
        self.solve_btn.setEnabled(False)
        self.solve_btn.setText("Solving...")
        self.statusBar().showMessage("Solving with Gurobi...")
        
        self.solver_thread = SolverThread(systems, budget, min_capability)
        self.solver_thread.finished.connect(self.on_solved)
        self.solver_thread.error.connect(self.on_error)
        self.solver_thread.start()
        
    def on_solved(self, result):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        
        text = "═" * 50 + "\n"
        text += "       OPTIMIZATION RESULTS\n"
        text += "═" * 50 + "\n\n"
        
        text += f"✅ Status: OPTIMAL SOLUTION FOUND\n\n"
        
        text += "─" * 50 + "\n"
        text += "SUMMARY:\n"
        text += "─" * 50 + "\n"
        text += f"  💰 Total Cost: ${result['total_cost']:.1f}M\n"
        text += f"  📊 Budget Used: {result['budget_used']:.1f}%\n"
        text += f"  ⚡ Total Effectiveness: {result['total_effectiveness']:.1f}\n"
        text += f"  🎯 Total Capability: {result['total_capability']:.1f}\n\n"
        
        text += "─" * 50 + "\n"
        text += "SELECTED SYSTEMS:\n"
        text += "─" * 50 + "\n"
        
        for sys in result['selected']:
            text += f"\n  🔹 {sys['name']}\n"
            text += f"     Quantity: {sys['quantity']}\n"
            text += f"     Cost: ${sys['cost']:.1f}M\n"
            text += f"     Effectiveness: {sys['effectiveness']:.1f}\n"
        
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
    window = UnifiedWeaponGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
