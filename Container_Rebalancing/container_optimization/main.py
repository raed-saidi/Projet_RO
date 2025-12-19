"""
Interface graphique principale pour l'optimisation de conteneurs.
"""

import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QTableWidget, QTableWidgetItem,
    QSpinBox, QDoubleSpinBox, QMessageBox, QTextEdit, QGroupBox,
    QFileDialog, QProgressBar, QSplitter, QHeaderView
)
from PyQt6.QtCore import Qt, pyqtSlot
from PyQt6.QtGui import QFont, QColor
import json
from worker import OptimizationThread
from visualizer import ResultVisualizer


class MainWindow(QMainWindow):
    """Fenêtre principale de l'application."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Optimisation de Rééquilibrage de Conteneurs")
        self.setGeometry(100, 100, 1400, 900)
        
        # Données du problème
        self.data = {
            'items': [],
            'containers': [],
            'quantities': {},
            'capacities': {},
            'initial_allocation': {},
            'movement_costs': {},
            'access_costs': {},
            'fixed_costs': {},
            'BigM': 1e6
        }
        
        self.results = None
        self.opt_thread = None
        
        self.init_ui()
        
    def init_ui(self):
        """Initialise l'interface utilisateur."""
        # Widget central avec onglets
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Barre de titre avec style
        title_label = QLabel("🚢 Optimisation de Rééquilibrage de Conteneurs")
        title_font = QFont("Arial", 18, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                background-color: #2c3e50;
                color: white;
                padding: 15px;
                border-radius: 5px;
            }
        """)
        layout.addWidget(title_label)
        
        # Onglets
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
            }
            QTabBar::tab {
                background-color: #ecf0f1;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        
        # Onglet 1: Configuration
        self.tab_config = self.create_config_tab()
        self.tabs.addTab(self.tab_config, "📝 Configuration des Données")
        
        # Onglet 2: Optimisation
        self.tab_optimize = self.create_optimize_tab()
        self.tabs.addTab(self.tab_optimize, "⚙️ Optimisation")
        
        # Onglet 3: Résultats
        self.tab_results = self.create_results_tab()
        self.tabs.addTab(self.tab_results, "📊 Résultats et Visualisation")
        
        layout.addWidget(self.tabs)
        
        # Barre d'état
        self.statusBar().showMessage("Prêt")
        
    def create_config_tab(self):
        """Crée l'onglet de configuration des données."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Groupe: Dimensions du problème
        dim_group = QGroupBox("Dimensions du Problème")
        dim_layout = QHBoxLayout()
        
        dim_layout.addWidget(QLabel("Nombre d'items (I):"))
        self.spin_items = QSpinBox()
        self.spin_items.setRange(1, 100)
        self.spin_items.setValue(3)
        self.spin_items.valueChanged.connect(self.update_dimensions)
        dim_layout.addWidget(self.spin_items)
        
        dim_layout.addWidget(QLabel("Nombre de conteneurs (J):"))
        self.spin_containers = QSpinBox()
        self.spin_containers.setRange(1, 100)
        self.spin_containers.setValue(3)
        self.spin_containers.valueChanged.connect(self.update_dimensions)
        dim_layout.addWidget(self.spin_containers)
        
        dim_layout.addStretch()
        
        btn_update = QPushButton("Mettre à jour les tableaux")
        btn_update.clicked.connect(self.update_dimensions)
        btn_update.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 8px 15px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        dim_layout.addWidget(btn_update)
        
        dim_group.setLayout(dim_layout)
        layout.addWidget(dim_group)
        
        # Splitter pour organiser les tableaux
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Groupe: Paramètres de base
        basic_group = QGroupBox("Paramètres de Base")
        basic_layout = QVBoxLayout()
        
        # Quantités et capacités
        row1_layout = QHBoxLayout()
        
        # Quantités d'items
        qty_group = QGroupBox("Quantités des Items (q_i)")
        qty_layout = QVBoxLayout()
        self.table_quantities = QTableWidget()
        self.table_quantities.setColumnCount(2)
        self.table_quantities.setHorizontalHeaderLabels(["Item", "Quantité"])
        self.table_quantities.horizontalHeader().setStretchLastSection(True)
        qty_layout.addWidget(self.table_quantities)
        qty_group.setLayout(qty_layout)
        row1_layout.addWidget(qty_group)
        
        # Capacités des conteneurs
        cap_group = QGroupBox("Capacités des Conteneurs (cap_j)")
        cap_layout = QVBoxLayout()
        self.table_capacities = QTableWidget()
        self.table_capacities.setColumnCount(2)
        self.table_capacities.setHorizontalHeaderLabels(["Conteneur", "Capacité"])
        self.table_capacities.horizontalHeader().setStretchLastSection(True)
        cap_layout.addWidget(self.table_capacities)
        cap_group.setLayout(cap_layout)
        row1_layout.addWidget(cap_group)
        
        # Coûts fixes
        fixed_group = QGroupBox("Coûts Fixes (fixed_open_j)")
        fixed_layout = QVBoxLayout()
        self.table_fixed = QTableWidget()
        self.table_fixed.setColumnCount(2)
        self.table_fixed.setHorizontalHeaderLabels(["Conteneur", "Coût Fixe"])
        self.table_fixed.horizontalHeader().setStretchLastSection(True)
        fixed_layout.addWidget(self.table_fixed)
        fixed_group.setLayout(fixed_layout)
        row1_layout.addWidget(fixed_group)
        
        basic_layout.addLayout(row1_layout)
        basic_group.setLayout(basic_layout)
        splitter.addWidget(basic_group)
        
        # Groupe: Matrices
        matrix_group = QGroupBox("Matrices de Coûts et Allocation Initiale")
        matrix_layout = QHBoxLayout()
        
        # Allocation initiale
        init_group = QGroupBox("Allocation Initiale (init_i,j)")
        init_layout = QVBoxLayout()
        self.table_initial = QTableWidget()
        init_layout.addWidget(self.table_initial)
        init_group.setLayout(init_layout)
        matrix_layout.addWidget(init_group)
        
        # Coûts d'accès
        access_group = QGroupBox("Coûts d'Accès (access_cost_i,j)")
        access_layout = QVBoxLayout()
        self.table_access = QTableWidget()
        access_layout.addWidget(self.table_access)
        access_group.setLayout(access_layout)
        matrix_layout.addWidget(access_group)
        
        matrix_group.setLayout(matrix_layout)
        splitter.addWidget(matrix_group)
        
        layout.addWidget(splitter)
        
        # Boutons d'action
        btn_layout = QHBoxLayout()
        
        btn_example = QPushButton("📋 Charger Exemple")
        btn_example.clicked.connect(self.load_example_data)
        btn_example.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        btn_layout.addWidget(btn_example)
        
        btn_import = QPushButton("📂 Importer JSON")
        btn_import.clicked.connect(self.import_data)
        btn_import.setStyleSheet("""
            QPushButton {
                background-color: #16a085;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138f75;
            }
        """)
        btn_layout.addWidget(btn_import)
        
        btn_export = QPushButton("💾 Exporter JSON")
        btn_export.clicked.connect(self.export_data)
        btn_export.setStyleSheet("""
            QPushButton {
                background-color: #8e44ad;
                color: white;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7d3c98;
            }
        """)
        btn_layout.addWidget(btn_export)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Initialiser avec des valeurs par défaut
        self.update_dimensions()
        
        return tab
    
    def create_optimize_tab(self):
        """Crée l'onglet d'optimisation."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Instructions
        info_label = QLabel(
            "Lancez l'optimisation après avoir configuré les données. "
            "L'interface restera réactive pendant le calcul."
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("""
            QLabel {
                background-color: #e8f4f8;
                padding: 10px;
                border-left: 4px solid #3498db;
                border-radius: 3px;
            }
        """)
        layout.addWidget(info_label)
        
        # Bouton de lancement
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_load_test = QPushButton("📋 Load Test")
        self.btn_load_test.clicked.connect(self.load_test_scenario)
        self.btn_load_test.setFixedSize(200, 80)
        self.btn_load_test.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        btn_layout.addWidget(self.btn_load_test)
        
        self.btn_solve = QPushButton("🚀 Lancer l'Optimisation")
        self.btn_solve.clicked.connect(self.start_optimization)
        self.btn_solve.setFixedSize(300, 80)
        self.btn_solve.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-size: 16px;
                font-weight: bold;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        btn_layout.addWidget(self.btn_solve)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Barre de progression
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Mode indéterminé
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Console de log
        log_group = QGroupBox("Journal d'Exécution")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #2c3e50;
                color: #ecf0f1;
                font-family: 'Courier New', monospace;
                font-size: 11px;
            }
        """)
        log_layout.addWidget(self.log_text)
        
        btn_clear = QPushButton("🗑️ Effacer le journal")
        btn_clear.clicked.connect(self.log_text.clear)
        log_layout.addWidget(btn_clear)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        return tab
    
    def create_results_tab(self):
        """Crée l'onglet de résultats."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Splitter horizontal
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Panel gauche: Résumé textuel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        
        summary_group = QGroupBox("📊 Résumé de la Solution")
        summary_layout = QVBoxLayout()
        
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                font-family: 'Courier New', monospace;
                font-size: 10px;
            }
        """)
        summary_layout.addWidget(self.summary_text)
        
        summary_group.setLayout(summary_layout)
        left_layout.addWidget(summary_group)
        
        # Tableaux de résultats
        tables_group = QGroupBox("Variables de Décision")
        tables_layout = QVBoxLayout()
        
        self.table_x = QTableWidget()
        self.table_x.setColumnCount(3)
        self.table_x.setHorizontalHeaderLabels(["Item", "Conteneur", "Quantité (x_ij)"])
        tables_layout.addWidget(QLabel("Allocation Finale:"))
        tables_layout.addWidget(self.table_x)
        
        self.table_z = QTableWidget()
        self.table_z.setColumnCount(2)
        self.table_z.setHorizontalHeaderLabels(["Conteneur", "Utilisé (z_j)"])
        tables_layout.addWidget(QLabel("Conteneurs Actifs:"))
        tables_layout.addWidget(self.table_z)
        
        tables_group.setLayout(tables_layout)
        left_layout.addWidget(tables_group)
        
        splitter.addWidget(left_panel)
        
        # Panel droit: Visualisations
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        viz_group = QGroupBox("📈 Visualisations")
        viz_layout = QVBoxLayout()
        
        self.visualizer = ResultVisualizer()
        viz_layout.addWidget(self.visualizer)
        
        btn_refresh = QPushButton("🔄 Actualiser les graphiques")
        btn_refresh.clicked.connect(self.update_visualizations)
        btn_refresh.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 8px;
                border-radius: 5px;
            }
        """)
        viz_layout.addWidget(btn_refresh)
        
        viz_group.setLayout(viz_layout)
        right_layout.addWidget(viz_group)
        
        splitter.addWidget(right_panel)
        splitter.setSizes([500, 700])
        
        layout.addWidget(splitter)
        
        # Boutons d'export
        export_layout = QHBoxLayout()
        
        btn_export_results = QPushButton("💾 Exporter Résultats (JSON)")
        btn_export_results.clicked.connect(self.export_results)
        export_layout.addWidget(btn_export_results)
        
        btn_export_charts = QPushButton("📸 Exporter Graphiques (PNG)")
        btn_export_charts.clicked.connect(self.export_charts)
        export_layout.addWidget(btn_export_charts)
        
        export_layout.addStretch()
        layout.addLayout(export_layout)
        
        return tab
    
    def update_dimensions(self):
        """Met à jour les dimensions des tableaux."""
        num_items = self.spin_items.value()
        num_containers = self.spin_containers.value()
        
        self.data['items'] = list(range(num_items))
        self.data['containers'] = list(range(num_containers))
        
        # Table quantités
        self.table_quantities.setRowCount(num_items)
        for i in range(num_items):
            self.table_quantities.setItem(i, 0, QTableWidgetItem(f"Item {i}"))
            spin = QDoubleSpinBox()
            spin.setRange(0, 10000)
            spin.setValue(100)
            spin.setDecimals(2)
            self.table_quantities.setCellWidget(i, 1, spin)
        
        # Table capacités
        self.table_capacities.setRowCount(num_containers)
        for j in range(num_containers):
            self.table_capacities.setItem(j, 0, QTableWidgetItem(f"Cont. {j}"))
            spin = QDoubleSpinBox()
            spin.setRange(0, 10000)
            spin.setValue(150)
            spin.setDecimals(2)
            self.table_capacities.setCellWidget(j, 1, spin)
        
        # Table coûts fixes
        self.table_fixed.setRowCount(num_containers)
        for j in range(num_containers):
            self.table_fixed.setItem(j, 0, QTableWidgetItem(f"Cont. {j}"))
            spin = QDoubleSpinBox()
            spin.setRange(0, 10000)
            spin.setValue(50)
            spin.setDecimals(2)
            self.table_fixed.setCellWidget(j, 1, spin)
        
        # Matrice allocation initiale
        self.table_initial.setRowCount(num_items)
        self.table_initial.setColumnCount(num_containers)
        self.table_initial.setHorizontalHeaderLabels([f"Cont. {j}" for j in range(num_containers)])
        self.table_initial.setVerticalHeaderLabels([f"Item {i}" for i in range(num_items)])
        
        for i in range(num_items):
            for j in range(num_containers):
                spin = QDoubleSpinBox()
                spin.setRange(0, 10000)
                spin.setValue(0)
                spin.setDecimals(2)
                self.table_initial.setCellWidget(i, j, spin)
        
        # Matrice coûts d'accès
        self.table_access.setRowCount(num_items)
        self.table_access.setColumnCount(num_containers)
        self.table_access.setHorizontalHeaderLabels([f"Cont. {j}" for j in range(num_containers)])
        self.table_access.setVerticalHeaderLabels([f"Item {i}" for i in range(num_items)])
        
        for i in range(num_items):
            for j in range(num_containers):
                spin = QDoubleSpinBox()
                spin.setRange(0, 1000)
                spin.setValue(1)
                spin.setDecimals(2)
                self.table_access.setCellWidget(i, j, spin)
        
        self.statusBar().showMessage(f"Tableaux mis à jour: {num_items} items, {num_containers} conteneurs")
    
    def collect_data_from_ui(self):
        """Collecte les données depuis l'interface."""
        try:
            num_items = self.spin_items.value()
            num_containers = self.spin_containers.value()
            
            # Quantités
            for i in range(num_items):
                spin = self.table_quantities.cellWidget(i, 1)
                self.data['quantities'][i] = spin.value()
            
            # Capacités
            for j in range(num_containers):
                spin = self.table_capacities.cellWidget(j, 1)
                self.data['capacities'][j] = spin.value()
            
            # Coûts fixes
            for j in range(num_containers):
                spin = self.table_fixed.cellWidget(j, 1)
                self.data['fixed_costs'][j] = spin.value()
            
            # Allocation initiale
            for i in range(num_items):
                for j in range(num_containers):
                    spin = self.table_initial.cellWidget(i, j)
                    self.data['initial_allocation'][(i, j)] = spin.value()
            
            # Coûts d'accès
            for i in range(num_items):
                for j in range(num_containers):
                    spin = self.table_access.cellWidget(i, j)
                    self.data['access_costs'][(i, j)] = spin.value()
            
            # Coûts de mouvement (simplifié: distance Manhattan * coût unitaire)
            for i in range(num_items):
                for j in range(num_containers):
                    for k in range(num_containers):
                        if j != k:
                            self.data['movement_costs'][(i, j, k)] = abs(j - k) * 2.0
                        else:
                            self.data['movement_costs'][(i, j, k)] = 0.0
            
            return True
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la collecte des données: {str(e)}")
            return False
    
    def load_example_data(self):
        """Charge des données d'exemple TRÈS SIMPLES qui respectent toutes les contraintes."""
        # Configuration minimale : 2 items, 2 conteneurs
        self.spin_items.setValue(2)
        self.spin_containers.setValue(2)
        self.update_dimensions()
        
        # Quantités totales des items (SIMPLE)
        quantities = [100, 80]  # Total = 180
        for i, q in enumerate(quantities):
            self.table_quantities.cellWidget(i, 1).setValue(q)
        
        # Capacités des conteneurs (large marge: 200 + 200 = 400 >> 180)
        capacities = [200, 200]
        for j, c in enumerate(capacities):
            self.table_capacities.cellWidget(j, 1).setValue(c)
        
        # Coûts fixes d'ouverture
        fixed = [100, 80]
        for j, f in enumerate(fixed):
            self.table_fixed.cellWidget(j, 1).setValue(f)
        
        # Allocation initiale PARFAITEMENT ÉQUILIBRÉE
        # Item 0: 50 + 50 = 100 ✓
        # Item 1: 40 + 40 = 80 ✓
        # Conteneur 0: 50 + 40 = 90 < 200 ✓
        # Conteneur 1: 50 + 40 = 90 < 200 ✓
        initial = [
            [50, 50],   # Item 0 réparti également
            [40, 40]    # Item 1 réparti également
        ]
        for i in range(2):
            for j in range(2):
                self.table_initial.cellWidget(i, j).setValue(initial[i][j])
        
        # Coûts d'accès différents pour encourager la réorganisation
        # Conteneur 1 moins cher pour l'accès
        access = [
            [2.0, 1.0],   # Item 0: préfère conteneur 1
            [1.5, 0.8]    # Item 1: préfère conteneur 1
        ]
        for i in range(2):
            for j in range(2):
                self.table_access.cellWidget(i, j).setValue(access[i][j])
        
        self.statusBar().showMessage("Exemple simple chargé (2 items × 2 conteneurs)")
        QMessageBox.information(self, "Succès", 
            "Données d'exemple SIMPLIFIÉES chargées!\n\n"
            "Configuration:\n"
            "• 2 items (100 + 80 = 180 unités)\n"
            "• 2 conteneurs (capacité: 200 chacun)\n"
            "• Allocation initiale équilibrée\n"
            "• Conteneur 1 moins cher → optimisation possible\n\n"
            "✓ Toutes les contraintes respectées")
    
    def import_data(self):
        """Importe les données depuis un fichier JSON."""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Importer des données", "", "JSON Files (*.json)"
        )
        if filename:
            try:
                with open(filename, 'r') as f:
                    imported_data = json.load(f)
                
                # Mise à jour des dimensions
                self.spin_items.setValue(len(imported_data['items']))
                self.spin_containers.setValue(len(imported_data['containers']))
                self.update_dimensions()
                
                # TODO: Remplir les tableaux avec les données importées
                
                self.statusBar().showMessage(f"Données importées depuis {filename}")
                QMessageBox.information(self, "Succès", "Données importées avec succès!")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'importation: {str(e)}")
    
    def export_data(self):
        """Exporte les données vers un fichier JSON."""
        if not self.collect_data_from_ui():
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter les données", "problem_data.json", "JSON Files (*.json)"
        )
        if filename:
            try:
                # Convertir les tuples en strings pour JSON
                export_data = self.data.copy()
                export_data['initial_allocation'] = {f"{k[0]},{k[1]}": v for k, v in self.data['initial_allocation'].items()}
                export_data['movement_costs'] = {f"{k[0]},{k[1]},{k[2]}": v for k, v in self.data['movement_costs'].items()}
                export_data['access_costs'] = {f"{k[0]},{k[1]}": v for k, v in self.data['access_costs'].items()}
                
                with open(filename, 'w') as f:
                    json.dump(export_data, f, indent=2)
                
                self.statusBar().showMessage(f"Données exportées vers {filename}")
                QMessageBox.information(self, "Succès", "Données exportées avec succès!")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'exportation: {str(e)}")
    
    @pyqtSlot()
    def start_optimization(self):
        """Démarre l'optimisation dans un thread séparé."""
        if not self.collect_data_from_ui():
            return
        
        # Validation basique
        total_quantity = sum(self.data['quantities'].values())
        total_capacity = sum(self.data['capacities'].values())
        
        if total_quantity > total_capacity:
            reply = QMessageBox.question(
                self, "Attention",
                f"La capacité totale ({total_capacity}) est inférieure à la quantité totale ({total_quantity}). "
                "Le problème pourrait être infaisable. Continuer?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return
        
        # Désactiver le bouton
        self.btn_solve.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.log_text.clear()
        self.add_log("🚀 Démarrage de l'optimisation...")
        
        # Créer et démarrer le thread
        self.opt_thread = OptimizationThread(self.data)
        self.opt_thread.progress_signal.connect(self.on_progress)
        self.opt_thread.finished_signal.connect(self.on_optimization_finished)
        self.opt_thread.error_signal.connect(self.on_optimization_error)
        self.opt_thread.start()
    
    @pyqtSlot(str)
    def on_progress(self, message):
        """Gère les messages de progression."""
        self.add_log(f"ℹ️  {message}")
    
    @pyqtSlot(dict)
    def on_optimization_finished(self, results):
        """Gère la fin de l'optimisation."""
        self.results = results
        self.btn_solve.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if results['status'] == 'optimal':
            self.add_log("✅ Optimisation terminée avec succès!")
            self.add_log(f"📊 Valeur objectif: {results['objective_value']:.2f}")
            self.add_log(f"⏱️  Temps de résolution: {results['solve_time']:.3f} secondes")
            
            self.display_results()
            self.tabs.setCurrentIndex(2)  # Passer à l'onglet résultats
            
            QMessageBox.information(
                self, "Succès",
                f"Solution optimale trouvée!\n\n"
                f"Valeur objectif: {results['objective_value']:.2f}\n"
                f"Temps: {results['solve_time']:.3f} sec"
            )
        else:
            self.add_log(f"❌ Optimisation échouée: {results.get('message', 'Erreur inconnue')}")
            QMessageBox.warning(self, "Échec", results.get('message', 'Erreur inconnue'))
    
    @pyqtSlot(str)
    def on_optimization_error(self, error):
        """Gère les erreurs d'optimisation."""
        self.btn_solve.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.add_log(f"❌ Erreur: {error}")
        QMessageBox.critical(self, "Erreur", f"Erreur lors de l'optimisation:\n{error}")
    
    def add_log(self, message):
        """Ajoute un message au journal."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
    
    def display_results(self):
        """Affiche les résultats de l'optimisation."""
        if not self.results or self.results['status'] != 'optimal':
            return
        
        # Résumé textuel
        summary = []
        summary.append("=" * 60)
        summary.append("RÉSULTATS DE L'OPTIMISATION")
        summary.append("=" * 60)
        summary.append(f"\n📊 Valeur de l'objectif optimal: {self.results['objective_value']:.2f}")
        summary.append(f"   - Coûts de mouvement: {self.results['movement_cost']:.2f}")
        summary.append(f"   - Coûts d'accès: {self.results['access_cost']:.2f}")
        summary.append(f"   - Coûts fixes: {self.results['fixed_cost']:.2f}")
        summary.append(f"\n⏱️  Temps de résolution: {self.results['solve_time']:.3f} secondes")
        summary.append(f"📈 Gap d'optimalité: {self.results['gap']*100:.6f}%")
        summary.append(f"🔢 Nombre de variables: {self.results['num_vars']}")
        summary.append(f"🔢 Nombre de contraintes: {self.results['num_constraints']}")
        
        active_containers = [j for j, val in self.results['z'].items() if val == 1]
        summary.append(f"\n📦 Conteneurs utilisés: {len(active_containers)}/{len(self.data['containers'])}")
        summary.append(f"   Liste: {active_containers}")
        
        if self.results['y']:
            summary.append(f"\n🔄 Nombre de mouvements: {len(self.results['y'])}")
            summary.append("\nPrincipaux mouvements (top 10):")
            sorted_moves = sorted(self.results['y'].items(), key=lambda x: x[1], reverse=True)[:10]
            for (i, j, k), qty in sorted_moves:
                summary.append(f"   Item {i}: Conteneur {j} → Conteneur {k} ({qty:.2f} unités)")
        
        self.summary_text.setText("\n".join(summary))
        
        # Table x (allocation finale)
        self.table_x.setRowCount(len(self.results['x']))
        for idx, ((i, j), value) in enumerate(sorted(self.results['x'].items())):
            self.table_x.setItem(idx, 0, QTableWidgetItem(f"Item {i}"))
            self.table_x.setItem(idx, 1, QTableWidgetItem(f"Cont. {j}"))
            self.table_x.setItem(idx, 2, QTableWidgetItem(f"{value:.2f}"))
        self.table_x.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        # Table z (conteneurs actifs)
        self.table_z.setRowCount(len(self.results['z']))
        for idx, (j, value) in enumerate(sorted(self.results['z'].items())):
            self.table_z.setItem(idx, 0, QTableWidgetItem(f"Conteneur {j}"))
            status = "✅ Oui" if value == 1 else "❌ Non"
            item = QTableWidgetItem(status)
            if value == 1:
                item.setBackground(QColor(46, 204, 113, 50))
            self.table_z.setItem(idx, 1, item)
        self.table_z.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        
        # Mettre à jour les visualisations
        self.update_visualizations()
    
    def update_visualizations(self):
        """Met à jour les visualisations graphiques."""
        if not self.results or self.results['status'] != 'optimal':
            return
        
        self.visualizer.plot_results(self.results, self.data)
    
    def export_results(self):
        """Exporte les résultats vers JSON."""
        if not self.results:
            QMessageBox.warning(self, "Attention", "Aucun résultat à exporter.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter les résultats", "results.json", "JSON Files (*.json)"
        )
        if filename:
            try:
                # Convertir les tuples en strings
                export_results = self.results.copy()
                if 'x' in export_results:
                    export_results['x'] = {f"{k[0]},{k[1]}": v for k, v in export_results['x'].items()}
                if 'y' in export_results:
                    export_results['y'] = {f"{k[0]},{k[1]},{k[2]}": v for k, v in export_results['y'].items()}
                
                with open(filename, 'w') as f:
                    json.dump(export_results, f, indent=2)
                
                QMessageBox.information(self, "Succès", "Résultats exportés avec succès!")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'exportation: {str(e)}")
    
    def export_charts(self):
        """Exporte les graphiques."""
        if not self.results:
            QMessageBox.warning(self, "Attention", "Aucun graphique à exporter.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter les graphiques", "charts.png", "PNG Files (*.png)"
        )
        if filename:
            try:
                self.visualizer.save_figure(filename)
                QMessageBox.information(self, "Succès", "Graphiques exportés avec succès!")
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'exportation: {str(e)}")
    
    def load_test_scenario(self):
        """Charge un scénario de test pour démonstration rapide."""
        # Configuration: 4 items, 4 conteneurs
        self.spin_items.setValue(4)
        self.spin_containers.setValue(4)
        self.update_dimensions()
        
        # Quantités (total = 200)
        quantities = [60, 50, 50, 40]
        for i, q in enumerate(quantities):
            self.table_quantities.cellWidget(i, 1).setValue(q)
        
        # Capacités (total = 280 > 200)
        capacities = [80, 70, 70, 60]
        for j, c in enumerate(capacities):
            self.table_capacities.cellWidget(j, 1).setValue(c)
        
        # Coûts fixes
        fixed = [100, 80, 60, 40]
        for j, f in enumerate(fixed):
            self.table_fixed.cellWidget(j, 1).setValue(f)
        
        # Allocation initiale (doit égaler les quantités)
        # Item 0: 30+20+10+0 = 60 ✓
        # Item 1: 20+15+10+5 = 50 ✓
        # Item 2: 15+15+10+10 = 50 ✓
        # Item 3: 10+10+10+10 = 40 ✓
        initial = [
            [30, 20, 10, 0],    # Item 0
            [20, 15, 10, 5],    # Item 1
            [15, 15, 10, 10],   # Item 2
            [10, 10, 10, 10]    # Item 3
        ]
        for i in range(4):
            for j in range(4):
                self.table_initial.cellWidget(i, j).setValue(initial[i][j])
        
        # Coûts d'accès (conteneur 3 est le moins cher)
        access = [
            [5.0, 4.0, 3.0, 1.0],
            [4.0, 3.0, 2.0, 1.0],
            [4.0, 3.0, 2.0, 1.0],
            [3.0, 2.0, 2.0, 1.0]
        ]
        for i in range(4):
            for j in range(4):
                self.table_access.cellWidget(i, j).setValue(access[i][j])
        
        self.log_text.append("📋 Test scenario loaded:")
        self.log_text.append("   - 4 items (60, 50, 50, 40 = 200 total)")
        self.log_text.append("   - 4 containers (capacity: 80, 70, 70, 60)")
        self.log_text.append("   - Container 3 has lowest access cost")
        self.log_text.append("   - Ready to optimize!")
        
        QMessageBox.information(self, "Test Loaded",
            "Test scenario loaded:\n- 4 items (60+50+50+40 = 200)\n- 4 containers (capacity: 80+70+70+60 = 280)\n- Container 3 has lowest access/fixed costs\n\nClick 'Lancer l'Optimisation' to solve!")


def main():
    app = QApplication(sys.argv)
    
    # Style global de l'application
    app.setStyle('Fusion')
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
