"""
Parallel Machine Scheduler - Unified Interface
INSAT - Operations Research Project
"""

import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QSpinBox,
    QGroupBox, QTextEdit, QMessageBox, QHeaderView, QSplitter, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont
from solver import Scheduler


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
        border: 2px solid #e74c3c;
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
        background-color: #e74c3c;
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
    QSpinBox {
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
    
    def __init__(self, jobs, num_machines):
        super().__init__()
        self.jobs = jobs
        self.num_machines = num_machines
    
    def run(self):
        try:
            scheduler = Scheduler(self.jobs, self.num_machines)
            result = scheduler.solve()
            if result:
                self.finished.emit(result)
            else:
                self.error.emit("No solution found")
        except Exception as e:
            self.error.emit(f"Error: {str(e)}")


class UnifiedSchedulerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.jobs = []
        self.solver_thread = None
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("📅 Parallel Machine Scheduler - INSAT")
        self.setGeometry(100, 100, 1100, 700)
        self.setStyleSheet(UNIFIED_STYLE)
        
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title = QLabel("📅 Parallel Machine Scheduler")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2c3e50; padding: 10px;")
        main_layout.addWidget(title)
        
        subtitle = QLabel("Minimize makespan by assigning jobs to parallel machines")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; font-size: 12px;")
        main_layout.addWidget(subtitle)
        
        # Content splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left Panel - Input
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        # Machine configuration
        machine_group = QGroupBox("Machine Configuration")
        machine_layout = QHBoxLayout()
        machine_layout.addWidget(QLabel("Number of Machines:"))
        self.machines_spin = QSpinBox()
        self.machines_spin.setRange(1, 10)
        self.machines_spin.setValue(3)
        self.machines_spin.setMinimumWidth(80)
        machine_layout.addWidget(self.machines_spin)
        machine_layout.addStretch()
        machine_group.setLayout(machine_layout)
        left_layout.addWidget(machine_group)
        
        # Jobs table
        jobs_group = QGroupBox("Jobs (Duration in minutes)")
        jobs_layout = QVBoxLayout()
        
        self.jobs_table = QTableWidget()
        self.jobs_table.setColumnCount(2)
        self.jobs_table.setHorizontalHeaderLabels(["Job ID", "Duration"])
        self.jobs_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        jobs_layout.addWidget(self.jobs_table)
        
        # Add/Remove buttons
        btn_layout = QHBoxLayout()
        add_btn = QPushButton("+ Add Job")
        add_btn.clicked.connect(self.add_job)
        btn_layout.addWidget(add_btn)
        
        remove_btn = QPushButton("- Remove")
        remove_btn.clicked.connect(self.remove_job)
        btn_layout.addWidget(remove_btn)
        jobs_layout.addLayout(btn_layout)
        
        jobs_group.setLayout(jobs_layout)
        left_layout.addWidget(jobs_group)
        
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
        splitter.setSizes([500, 500])
        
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
        
        # Status bar
        self.statusBar().showMessage("Ready - Click 'Load Demo' for sample data")
        
    def add_job(self):
        row = self.jobs_table.rowCount()
        self.jobs_table.insertRow(row)
        self.jobs_table.setItem(row, 0, QTableWidgetItem(f"Job_{row + 1}"))
        self.jobs_table.setItem(row, 1, QTableWidgetItem("10"))
        
    def remove_job(self):
        row = self.jobs_table.currentRow()
        if row >= 0:
            self.jobs_table.removeRow(row)
            
    def load_demo(self):
        """Load demo data for quick testing"""
        self.jobs_table.setRowCount(0)
        
        # Demo: 6 jobs with varying durations
        demo_jobs = [
            ("Job_1", "15"),
            ("Job_2", "25"),
            ("Job_3", "10"),
            ("Job_4", "20"),
            ("Job_5", "30"),
            ("Job_6", "12"),
        ]
        
        for job_id, duration in demo_jobs:
            row = self.jobs_table.rowCount()
            self.jobs_table.insertRow(row)
            self.jobs_table.setItem(row, 0, QTableWidgetItem(job_id))
            self.jobs_table.setItem(row, 1, QTableWidgetItem(duration))
        
        self.machines_spin.setValue(3)
        self.statusBar().showMessage("Demo loaded: 6 jobs, 3 machines")
        self.results_text.clear()
        
    def clear_all(self):
        self.jobs_table.setRowCount(0)
        self.results_text.clear()
        self.statusBar().showMessage("Cleared")
        
    def solve(self):
        # Collect jobs from table
        jobs = []
        for row in range(self.jobs_table.rowCount()):
            job_id = self.jobs_table.item(row, 0)
            duration = self.jobs_table.item(row, 1)
            if job_id and duration:
                try:
                    jobs.append({
                        'id': row,
                        'name': job_id.text(),
                        'duration': float(duration.text())
                    })
                except ValueError:
                    pass
        
        if not jobs:
            QMessageBox.warning(self, "Warning", "Please add at least one job!")
            return
        
        self.solve_btn.setEnabled(False)
        self.solve_btn.setText("Solving...")
        self.statusBar().showMessage("Solving optimization problem...")
        
        self.solver_thread = SolverThread(jobs, self.machines_spin.value())
        self.solver_thread.finished.connect(self.on_solved)
        self.solver_thread.error.connect(self.on_error)
        self.solver_thread.start()
        
    def on_solved(self, result):
        self.solve_btn.setEnabled(True)
        self.solve_btn.setText("🚀 Solve")
        
        # Format results
        text = "═" * 50 + "\n"
        text += "       OPTIMIZATION RESULTS\n"
        text += "═" * 50 + "\n\n"
        
        text += f"✅ Status: OPTIMAL SOLUTION FOUND\n"
        text += f"⏱️ Makespan: {result.get('makespan', 'N/A')} minutes\n\n"
        
        text += "─" * 50 + "\n"
        text += "MACHINE ASSIGNMENTS:\n"
        text += "─" * 50 + "\n\n"
        
        assignments = result.get('assignments', {})
        for machine, job_list in assignments.items():
            text += f"🖥️ Machine {machine}:\n"
            total = 0
            for job in job_list:
                text += f"   • {job['name']}: {job['duration']} min\n"
                total += job['duration']
            text += f"   📊 Total load: {total} min\n\n"
        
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
    window = UnifiedSchedulerGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
