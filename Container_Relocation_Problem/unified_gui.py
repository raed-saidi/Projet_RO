"""
Container Relocation Problem (CRP) - Unified Interface
INSAT - Operations Research Project
"""

import sys
import os

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QSpinBox,
    QGroupBox, QTextEdit, QMessageBox, QHeaderView, QSplitter, QFrame,
    QComboBox, QGridLayout
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QColor

try:
    from src.models.target_solver import TargetCRPInstance, TargetContainerSolver
except ImportError:
    try:
        from models.target_solver import TargetCRPInstance, TargetContainerSolver
    except ImportError:
        TargetCRPInstance = None
        TargetContainerSolver = None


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
        border: 2px solid #27ae60;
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
        background-color: #27ae60;
        color: white;
        border: none;
        padding: 10px 20px;
        border-radius: 5px;
        font-weight: bold;
        font-size: 12px;
    }
    QPushButton:hover {
        background-color: #1e8449;
    }
    QPushButton:pressed {
        background-color: #145a32;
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
        background-color: #27ae60;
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
    QSpinBox, QComboBox {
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
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    
    def __init__(self, instance, method):
        super().__init__()
        self.instance = instance
        self.method = method
    
    def run(self):
        try:
            solver = TargetContainerSolver(self.instance)
            self.progress.emit("Solving...")
            result = solver.solve(method=self.method)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")


class StackVisualizer(QFrame):
    """Simple widget to visualize container stacks"""
    
    def __init__(self, stacks, target=None):
        super().__init__()
        self.stacks = stacks
        self.target = target
        self.init_ui()
        
    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setSpacing(10)
        
        for i, stack in enumerate(self.stacks):
            stack_frame = QFrame()
            stack_frame.setStyleSheet("border: 2px solid #34495e; border-radius: 5px; background: #ecf0f1;")
            stack_layout = QVBoxLayout(stack_frame)
            stack_layout.setSpacing(2)
            
            # Stack label
            label = QLabel(f"Stack {i+1}")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("border: none; font-weight: bold; color: #2c3e50;")
            stack_layout.addWidget(label)
            
            # Empty slots first (top)
            max_height = 5
            empty_slots = max_height - len(stack)
            for _ in range(empty_slots):
                empty = QLabel("")
                empty.setFixedSize(60, 30)
                empty.setStyleSheet("border: 1px dashed #bdc3c7; background: transparent;")
                stack_layout.addWidget(empty, alignment=Qt.AlignmentFlag.AlignCenter)
            
            # Containers (from top to bottom)
            for container in reversed(stack):
                cont_label = QLabel(str(container))
                cont_label.setFixedSize(60, 30)
                cont_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                
                if container == self.target:
                    cont_label.setStyleSheet("""
                        background-color: #e74c3c; 
                        color: white; 
                        font-weight: bold;
                        border: 2px solid #c0392b;
                        border-radius: 5px;
                    """)
                else:
                    cont_label.setStyleSheet("""
                        background-color: #3498db; 
                        color: white; 
                        font-weight: bold;
                        border: 1px solid #2980b9;
                        border-radius: 5px;
                    """)
                stack_layout.addWidget(cont_label, alignment=Qt.AlignmentFlag.AlignCenter)
            
            layout.addWidget(stack_frame)


class UnifiedCRPGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.stacks = []
        self.target_container = None
        self.solver_thread = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("📦 Container Relocation Problem - INSAT")
        self.setGeometry(100, 100, 1200, 750)
        self.setStyleSheet(UNIFIED_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("📦 Container Relocation Problem (CRP)")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        subtitle = QLabel("Minimize relocations to access a target container in port terminal")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        main_layout.addWidget(subtitle)
        
        # Content splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel - Configuration
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Stack configuration
        config_group = QGroupBox("Stack Configuration")
        config_layout = QVBoxLayout()
        
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Number of Stacks:"))
        self.stacks_spin = QSpinBox()
        self.stacks_spin.setRange(2, 6)
        self.stacks_spin.setValue(3)
        row1.addWidget(self.stacks_spin)
        row1.addStretch()
        config_layout.addLayout(row1)
        
        # Stacks table
        config_layout.addWidget(QLabel("Enter containers from bottom to top (comma separated):"))
        self.stacks_table = QTableWidget()
        self.stacks_table.setColumnCount(2)
        self.stacks_table.setHorizontalHeaderLabels(["Stack", "Containers (bottom→top)"])
        self.stacks_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        config_layout.addWidget(self.stacks_table)
        
        update_btn = QPushButton("Update Stacks")
        update_btn.clicked.connect(self.update_stacks_table)
        config_layout.addWidget(update_btn)
        
        config_group.setLayout(config_layout)
        left_layout.addWidget(config_group)
        
        # Target selection
        target_group = QGroupBox("🎯 Target Container")
        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("Select target container:"))
        self.target_combo = QComboBox()
        self.target_combo.setMinimumWidth(100)
        target_layout.addWidget(self.target_combo)
        target_layout.addStretch()
        target_group.setLayout(target_layout)
        left_layout.addWidget(target_group)
        
        # Visualization
        viz_group = QGroupBox("Stack Visualization")
        self.viz_layout = QVBoxLayout()
        self.viz_placeholder = QLabel("Load demo or enter data to visualize")
        self.viz_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.viz_placeholder.setStyleSheet("color: #95a5a6; font-style: italic;")
        self.viz_layout.addWidget(self.viz_placeholder)
        viz_group.setLayout(self.viz_layout)
        left_layout.addWidget(viz_group)
        
        splitter.addWidget(left_panel)
        
        # Right Panel - Results
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        results_group = QGroupBox("Solution")
        results_layout = QVBoxLayout()
        
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        self.results_text.setPlaceholderText("Solution will appear here after solving...")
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
        self.update_stacks_table()
        
    def update_stacks_table(self):
        n_stacks = self.stacks_spin.value()
        self.stacks_table.setRowCount(n_stacks)
        for i in range(n_stacks):
            self.stacks_table.setItem(i, 0, QTableWidgetItem(f"Stack {i+1}"))
            if not self.stacks_table.item(i, 1):
                self.stacks_table.setItem(i, 1, QTableWidgetItem(""))
                
    def load_demo(self):
        """Load demo configuration"""
        self.stacks_spin.setValue(4)
        self.stacks_table.setRowCount(4)
        
        # Demo: 4 stacks with containers
        demo_stacks = [
            ("Stack 1", "3, 1, 5"),
            ("Stack 2", "4, 6, 8"),
            ("Stack 3", "7, 9, 2"),
            ("Stack 4", ""),
        ]
        
        for i, (name, containers) in enumerate(demo_stacks):
            self.stacks_table.setItem(i, 0, QTableWidgetItem(name))
            self.stacks_table.setItem(i, 1, QTableWidgetItem(containers))
        
        self.parse_stacks()
        self.update_target_combo()
        self.target_combo.setCurrentText("3")  # Target container 3 (at bottom)
        self.update_visualization()
        
        self.statusBar().showMessage("Demo loaded: 4 stacks, target container 3")
        self.results_text.clear()
        
    def parse_stacks(self):
        """Parse stacks from table"""
        self.stacks = []
        for i in range(self.stacks_table.rowCount()):
            item = self.stacks_table.item(i, 1)
            if item and item.text().strip():
                try:
                    containers = [int(c.strip()) for c in item.text().split(",") if c.strip()]
                    self.stacks.append(containers)
                except ValueError:
                    self.stacks.append([])
            else:
                self.stacks.append([])
                
    def update_target_combo(self):
        """Update target container dropdown"""
        self.target_combo.clear()
        all_containers = set()
        for stack in self.stacks:
            all_containers.update(stack)
        for c in sorted(all_containers):
            self.target_combo.addItem(str(c))
            
    def update_visualization(self):
        """Update stack visualization"""
        # Clear old visualization
        while self.viz_layout.count():
            child = self.viz_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        target = None
        if self.target_combo.currentText():
            try:
                target = int(self.target_combo.currentText())
            except ValueError:
                pass
        
        if self.stacks and any(self.stacks):
            viz = StackVisualizer(self.stacks, target)
            self.viz_layout.addWidget(viz)
        else:
            placeholder = QLabel("No containers to display")
            placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
            placeholder.setStyleSheet("color: #95a5a6;")
            self.viz_layout.addWidget(placeholder)
            
    def clear_all(self):
        self.stacks_table.setRowCount(0)
        self.stacks = []
        self.target_combo.clear()
        self.results_text.clear()
        self.update_stacks_table()
        self.update_visualization()
        self.statusBar().showMessage("Cleared")
        
    def solve(self):
        if TargetCRPInstance is None:
            QMessageBox.critical(self, "Error", "Solver not available!")
            return
        
        self.parse_stacks()
        
        if not any(self.stacks):
            QMessageBox.warning(self, "Warning", "Please add containers to stacks!")
            return
        
        if not self.target_combo.currentText():
            QMessageBox.warning(self, "Warning", "Please select a target container!")
            return
        
        try:
            target = int(self.target_combo.currentText())
        except ValueError:
            QMessageBox.warning(self, "Warning", "Invalid target container!")
            return
        
        self.target_container = target
        self.update_visualization()
        
        instance = TargetCRPInstance(
            stacks=self.stacks,
            target_container=target,
            max_height=6
        )
        
        self.solve_btn.setEnabled(False)
        self.solve_btn.setText("Solving...")
        self.statusBar().showMessage("Solving CRP...")
        
        self.solver_thread = SolverThread(instance, "heuristic")
        self.solver_thread.finished.connect(self.on_solved)
        self.solver_thread.error.connect(self.on_error)
        self.solver_thread.start()
        
    def on_solved(self, result):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        
        text = "═" * 50 + "\n"
        text += "       CRP SOLUTION\n"
        text += "═" * 50 + "\n\n"
        
        text += f"🎯 Target Container: {result.target_container}\n"
        text += f"✅ Status: {result.status}\n"
        text += f"📦 Total Relocations: {result.total_relocations}\n"
        text += f"⏱️ Solve Time: {result.solve_time:.3f}s\n\n"
        
        if result.blocking_containers:
            text += "─" * 50 + "\n"
            text += "BLOCKING CONTAINERS:\n"
            text += "─" * 50 + "\n"
            text += f"  {result.blocking_containers}\n\n"
        
        if result.moves:
            text += "─" * 50 + "\n"
            text += "RELOCATION SEQUENCE:\n"
            text += "─" * 50 + "\n"
            for i, (container, from_s, to_s, move_type) in enumerate(result.moves):
                text += f"  {i+1}. Move container {container}: Stack {from_s+1} → Stack {to_s+1}\n"
        
        text += "\n" + "─" * 50 + "\n"
        if result.target_retrieved:
            text += "✅ TARGET CONTAINER ACCESSIBLE!\n"
        else:
            text += "❌ Could not reach target container\n"
        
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
    window = UnifiedCRPGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
