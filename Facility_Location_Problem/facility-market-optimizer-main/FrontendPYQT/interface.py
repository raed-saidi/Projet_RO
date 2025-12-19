import sys
import requests
import os
import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPushButton, QVBoxLayout,
    QLabel, QFileDialog, QTableWidget, QTableWidgetItem, QHBoxLayout, QMessageBox
)
from PyQt5.QtCore import Qt


class UFLApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Optimisation Localisation – Allocation (UFL)")
        self.setGeometry(100, 100, 1000, 600)

        self.usine_file = None
        self.marche_file = None
        self.transport_file = None

        self.initUI()

    def initUI(self):
        layout = QVBoxLayout()

        # === TITRE ===
        title = QLabel("Optimisation UFL – Gurobi + Flask + PyQt5")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title)

        # === LOAD TEST BUTTON ===
        self.btn_load_test = QPushButton("📋 Load Test Data")
        self.btn_load_test.setStyleSheet("background-color: #9b59b6; color: white; font-weight: bold; padding: 10px;")
        self.btn_load_test.clicked.connect(self.load_test_scenario)
        layout.addWidget(self.btn_load_test)

        # === UPLOAD BUTTONS ===
        upload_layout = QHBoxLayout()

        self.btn_usine = QPushButton("Charger Usine.xlsx")
        self.btn_usine.clicked.connect(self.load_usines)
        upload_layout.addWidget(self.btn_usine)

        self.btn_marche = QPushButton("Charger Marche.xlsx")
        self.btn_marche.clicked.connect(self.load_marches)
        upload_layout.addWidget(self.btn_marche)

        self.btn_transport = QPushButton("Charger Transport.xlsx")
        self.btn_transport.clicked.connect(self.load_transport)
        upload_layout.addWidget(self.btn_transport)

        layout.addLayout(upload_layout)

        # === LAUNCH OPTIMIZATION ===
        self.btn_optimize = QPushButton("Lancer Optimisation")
        self.btn_optimize.clicked.connect(self.run_optimization)
        layout.addWidget(self.btn_optimize)

        # === RESULT TITLE ===
        self.result_label = QLabel("")
        self.result_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-top: 20px;")
        layout.addWidget(self.result_label)

        # === TABLE RESULTS ===
        self.result_table = QTableWidget()
        layout.addWidget(self.result_table)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    # ---------- Load files ----------
    def load_usines(self):
        self.usine_file, _ = QFileDialog.getOpenFileName(self, "Choisir Usine.xlsx", "", "Excel Files (*.xlsx)")
        if self.usine_file:
            self.btn_usine.setText(self.usine_file.split("/")[-1])

    def load_marches(self):
        self.marche_file, _ = QFileDialog.getOpenFileName(self, "Choisir Marche.xlsx", "", "Excel Files (*.xlsx)")
        if self.marche_file:
            self.btn_marche.setText(self.marche_file.split("/")[-1])

    def load_transport(self):
        self.transport_file, _ = QFileDialog.getOpenFileName(self, "Choisir Transport.xlsx", "", "Excel Files (*.xlsx)")
        if self.transport_file:
            self.btn_transport.setText(self.transport_file.split("/")[-1])

    # ---------- Call API ----------
    def run_optimization(self):
        if not all([self.usine_file, self.marche_file, self.transport_file]):
            self.result_label.setText("Veuillez charger les 3 fichiers !")
            return

        url = "http://127.0.0.1:5000/optimize"

        try:
            with open(self.usine_file, "rb") as uf, \
                 open(self.marche_file, "rb") as mf, \
                 open(self.transport_file, "rb") as tf:

                files = {
                    "usines_file": uf,
                    "marches_file": mf,
                    "transport_file": tf,
                }
                response = requests.post(url, files=files)
                data = response.json()

            self.show_results(data)

        except Exception as e:
            self.result_label.setText("Erreur API : " + str(e))

    # ---------- Display results ----------
    def show_results(self, data):
        if "error" in data:
            self.result_label.setText("❌ " + data["error"])
            return

        usines_ouvertes = data["usines_ouvertes"]
        assign = data["assignations"]
        cout_total = data.get("cout_total", 0)

        # Affiche le coût total et les usines ouvertes
        self.result_label.setText(
            f"Coût total optimal : {cout_total} DT | Usines ouvertes : {', '.join(usines_ouvertes)}"
        )

        # Prépare la table détaillée
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels(
            ["Marché", "Usine", "Demande", "Coût assignation", "Usine ouverte"]
        )
        self.result_table.setRowCount(len(assign))

        for row, (marche, info) in enumerate(assign.items()):
            self.result_table.setItem(row, 0, QTableWidgetItem(marche))
            self.result_table.setItem(row, 1, QTableWidgetItem(info["factory"]))
            self.result_table.setItem(row, 2, QTableWidgetItem(str(info["demand"])))
            self.result_table.setItem(row, 3, QTableWidgetItem(str(info["cost"])))
            is_open = "Oui" if info["factory"] in usines_ouvertes else "Non"
            self.result_table.setItem(row, 4, QTableWidgetItem(is_open))
    
    def load_test_scenario(self):
        """Create and load test Excel files for demo"""
        try:
            import pandas as pd
            
            # Create test data directory
            test_dir = os.path.join(os.path.dirname(__file__), "test_data")
            os.makedirs(test_dir, exist_ok=True)
            
            # Create Usine.xlsx
            usines_data = {
                'Usine': ['U1', 'U2', 'U3'],
                'Cout_ouverture': [1000, 1500, 800],
                'Capacité': [100, 150, 120],
                'Cout_production': [10, 8, 12]
            }
            usines_df = pd.DataFrame(usines_data)
            usines_path = os.path.join(test_dir, "Usine.xlsx")
            usines_df.to_excel(usines_path, index=False, engine='openpyxl')
            
            # Create Marche.xlsx
            marches_data = {
                'Marché': ['M1', 'M2', 'M3', 'M4'],
                'Taille_Demande': [30, 50, 40, 35]
            }
            marches_df = pd.DataFrame(marches_data)
            marches_path = os.path.join(test_dir, "Marche.xlsx")
            marches_df.to_excel(marches_path, index=False, engine='openpyxl')
            
            # Create Transport.xlsx
            transport_data = {
                'Usine': ['U1', 'U1', 'U1', 'U1', 'U2', 'U2', 'U2', 'U2', 'U3', 'U3', 'U3', 'U3'],
                'Marché': ['M1', 'M2', 'M3', 'M4', 'M1', 'M2', 'M3', 'M4', 'M1', 'M2', 'M3', 'M4'],
                'Cout_unitaire': [5, 8, 6, 10, 7, 4, 9, 6, 10, 7, 5, 8]
            }
            transport_df = pd.DataFrame(transport_data)
            transport_path = os.path.join(test_dir, "Transport.xlsx")
            transport_df.to_excel(transport_path, index=False, engine='openpyxl')
            
            # Set the file paths
            self.usine_file = usines_path
            self.marche_file = marches_path
            self.transport_file = transport_path
            
            # Update button labels
            self.btn_usine.setText("Usine.xlsx ✓")
            self.btn_marche.setText("Marche.xlsx ✓")
            self.btn_transport.setText("Transport.xlsx ✓")
            
            QMessageBox.information(self, "Test Loaded",
                "Test data created:\n- 3 factories (U1, U2, U3)\n- 4 markets (M1-M4)\n- Transport costs defined\n\nNote: Start the Flask backend first,\nthen click 'Lancer Optimisation'!")
                
        except ImportError:
            QMessageBox.critical(self, "Error", "Missing dependencies!\n\nRun: pip install pandas openpyxl")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to create test data:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = UFLApp()
    window.show()
    sys.exit(app.exec_())
