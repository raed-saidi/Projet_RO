"""
Fenêtre principale de l'application CRP (Container Relocation Problem)
Version avec sélection du conteneur cible
"""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
    QSplitter, QLabel, QPushButton, QProgressBar, QStatusBar,
    QMenuBar, QMenu, QToolBar, QMessageBox, QFileDialog,
    QGroupBox, QFormLayout, QComboBox, QDoubleSpinBox, QSpinBox,
    QTextEdit, QFrame, QApplication, QDialog, QDialogButtonBox,
    QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QSize
from PySide6.QtGui import QAction, QIcon, QFont, QColor, QPalette

import json
import sys
import os

# Ajouter le chemin parent pour les imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.widgets import (
    TerminalVisualization, DataInputWidget, SolutionDisplayWidget
)
from models.target_solver import TargetCRPInstance, TargetContainerSolver, TargetCRPSolution


class TargetSolverThread(QThread):
    """Thread séparé pour l'exécution du solveur avec conteneur cible"""
    
    finished = Signal(object)
    progress = Signal(str)
    error = Signal(str)
    
    def __init__(self, instance: TargetCRPInstance, method: str = "heuristic",
                 time_limit: float = 60.0):
        super().__init__()
        self.instance = instance
        self.method = method
        self.time_limit = time_limit
        
    def run(self):
        try:
            self.progress.emit(f"Recherche du conteneur cible {self.instance.target_container}...")
            solver = TargetContainerSolver(self.instance)
            
            self.progress.emit(f"Calcul des relocalisations minimales ({self.method})...")
            solution = solver.solve(method=self.method, time_limit=self.time_limit)
            
            self.progress.emit("Résolution terminée!")
            self.finished.emit(solution)
            
        except Exception as e:
            self.error.emit(str(e))


class AboutDialog(QDialog):
    """Dialogue À propos"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("À propos")
        self.setFixedSize(500, 400)
        
        layout = QVBoxLayout(self)
        
        title = QLabel("🚢 Container Relocation Problem Solver")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        version = QLabel("Version 2.0 - Mode Conteneur Cible")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        
        description = QLabel(
            "\n<b>Problème:</b> Accéder à un conteneur cible dans un terminal\n"
            "en minimisant le nombre de relocalisations nécessaires.\n\n"
            "<b>Fonctionnalités:</b>\n"
            "• Sélection du conteneur cible par l'utilisateur\n"
            "• Calcul du nombre minimal de mouvements\n"
            "• Visualisation étape par étape\n"
            "• Résolution heuristique et PLNE (Gurobi)\n\n"
            "<b>Projet de Recherche Opérationnelle - INSAT</b>\n"
            "Décembre 2025"
        )
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        description.setWordWrap(True)
        description.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(description)
        
        layout.addStretch()
        
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    """Fenêtre principale de l'application"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("CRP Solver - Accès au Conteneur Cible")
        self.setMinimumSize(1500, 950)
        
        self.current_stacks = []
        self.current_target = None
        self.current_solution = None
        self.solver_thread = None
        self.container_attrs = {}
        
        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_statusbar()
        self._apply_styles()
        
        # Charger un exemple au démarrage
        self._load_default_example()
        
    def _setup_ui(self):
        """Configure l'interface utilisateur principale"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Splitter principal
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # ===== PANNEAU GAUCHE: Configuration =====
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        # Onglets
        self.input_tabs = QTabWidget()
        
        # Onglet configuration des piles
        self.data_input = DataInputWidget()
        self.data_input.data_changed.connect(self._on_data_changed)
        self.input_tabs.addTab(self.data_input, "📦 Configuration")
        
        # Onglet paramètres avancés
        advanced_widget = self._create_advanced_settings()
        self.input_tabs.addTab(advanced_widget, "⚙️ Paramètres")
        
        left_layout.addWidget(self.input_tabs)
        
        # ===== SÉLECTION DU CONTENEUR CIBLE =====
        target_group = QGroupBox("🎯 Conteneur Cible")
        target_layout = QVBoxLayout()
        
        target_info = QLabel(
            "Sélectionnez le conteneur que vous souhaitez récupérer.\n"
            "Le solveur calculera le nombre minimal de relocalisations."
        )
        target_info.setWordWrap(True)
        target_info.setStyleSheet("color: #666; font-style: italic;")
        target_layout.addWidget(target_info)
        
        # Liste des conteneurs disponibles
        self.target_combo = QComboBox()
        self.target_combo.setMinimumHeight(35)
        self.target_combo.setStyleSheet("""
            QComboBox {
                font-size: 14px;
                padding: 5px;
            }
        """)
        self.target_combo.currentIndexChanged.connect(self._on_target_changed)
        target_layout.addWidget(self.target_combo)
        
        # Info sur le conteneur sélectionné
        self.target_info_label = QLabel("")
        self.target_info_label.setStyleSheet("font-weight: bold; color: #2196F3;")
        target_layout.addWidget(self.target_info_label)
        
        target_group.setLayout(target_layout)
        left_layout.addWidget(target_group)
        
        # ===== CONTRÔLES DE RÉSOLUTION =====
        control_group = QGroupBox("🚀 Résolution")
        control_layout = QVBoxLayout()
        
        # Méthode
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("Méthode:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["Heuristique (rapide)", "PLNE Gurobi (optimal)"])
        method_layout.addWidget(self.method_combo)
        control_layout.addLayout(method_layout)
        
        # Bouton résoudre
        self.solve_btn = QPushButton("🔍 Trouver le Chemin Optimal")
        self.solve_btn.setMinimumHeight(50)
        self.solve_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 15px;
                font-size: 16px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.solve_btn.clicked.connect(self._solve)
        control_layout.addWidget(self.solve_btn)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        control_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("")
        control_layout.addWidget(self.progress_label)
        
        control_group.setLayout(control_layout)
        left_layout.addWidget(control_group)
        
        splitter.addWidget(left_panel)
        
        # ===== PANNEAU CENTRAL: Visualisation =====
        center_panel = QWidget()
        center_layout = QVBoxLayout(center_panel)
        center_layout.setContentsMargins(0, 0, 0, 0)
        
        viz_group = QGroupBox("🏗️ Terminal Portuaire")
        viz_layout = QVBoxLayout()
        
        self.terminal_viz = TerminalVisualization(4, 6)
        viz_layout.addWidget(self.terminal_viz)
        
        viz_group.setLayout(viz_layout)
        center_layout.addWidget(viz_group)
        
        splitter.addWidget(center_panel)
        
        # ===== PANNEAU DROIT: Solution =====
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # Résumé de la solution
        self.result_group = QGroupBox("📊 Résultat")
        result_layout = QVBoxLayout()
        
        self.result_label = QLabel("Sélectionnez un conteneur cible et cliquez sur Résoudre")
        self.result_label.setWordWrap(True)
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("font-size: 14px; padding: 20px;")
        result_layout.addWidget(self.result_label)
        
        self.result_group.setLayout(result_layout)
        right_layout.addWidget(self.result_group)
        
        # Affichage détaillé de la solution
        self.solution_display = SolutionDisplayWidget()
        self.solution_display.step_changed.connect(self._on_step_changed)
        right_layout.addWidget(self.solution_display)
        
        splitter.addWidget(right_panel)
        
        # Proportions du splitter
        splitter.setSizes([380, 650, 400])
        
        main_layout.addWidget(splitter)
        
    def _create_advanced_settings(self) -> QWidget:
        """Crée le widget des paramètres avancés"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Paramètres du terminal
        terminal_group = QGroupBox("Terminal")
        terminal_layout = QFormLayout()
        
        self.max_height_spin = QSpinBox()
        self.max_height_spin.setRange(3, 15)
        self.max_height_spin.setValue(6)
        terminal_layout.addRow("Hauteur max des piles:", self.max_height_spin)
        
        terminal_group.setLayout(terminal_layout)
        layout.addWidget(terminal_group)
        
        # Paramètres du solveur
        solver_group = QGroupBox("Solveur")
        solver_layout = QFormLayout()
        
        self.time_limit_spin = QDoubleSpinBox()
        self.time_limit_spin.setRange(1.0, 3600.0)
        self.time_limit_spin.setValue(60.0)
        self.time_limit_spin.setSuffix(" s")
        solver_layout.addRow("Temps limite:", self.time_limit_spin)
        
        solver_group.setLayout(solver_layout)
        layout.addWidget(solver_group)
        
        # Coûts
        cost_group = QGroupBox("Coûts de Manutention")
        cost_layout = QFormLayout()
        
        self.crane_cost_spin = QDoubleSpinBox()
        self.crane_cost_spin.setRange(0.1, 100.0)
        self.crane_cost_spin.setValue(1.0)
        cost_layout.addRow("Coût par mouvement:", self.crane_cost_spin)
        
        self.fragile_penalty_spin = QDoubleSpinBox()
        self.fragile_penalty_spin.setRange(0.0, 50.0)
        self.fragile_penalty_spin.setValue(2.0)
        cost_layout.addRow("Pénalité fragile:", self.fragile_penalty_spin)
        
        cost_group.setLayout(cost_layout)
        layout.addWidget(cost_group)
        
        layout.addStretch()
        
        return widget
        
    def _setup_menus(self):
        """Configure les menus"""
        menubar = self.menuBar()
        
        # Menu Fichier
        file_menu = menubar.addMenu("Fichier")
        
        new_action = QAction("Nouveau", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(self._new_instance)
        file_menu.addAction(new_action)
        
        open_action = QAction("Ouvrir...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._open_file)
        file_menu.addAction(open_action)
        
        save_action = QAction("Enregistrer...", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._save_file)
        file_menu.addAction(save_action)
        
        file_menu.addSeparator()
        
        export_action = QAction("Exporter la solution...", self)
        export_action.triggered.connect(self._export_solution)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Quitter", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Menu Édition
        edit_menu = menubar.addMenu("Édition")
        
        random_action = QAction("Générer instance aléatoire", self)
        random_action.setShortcut("Ctrl+R")
        random_action.triggered.connect(self._generate_random)
        edit_menu.addAction(random_action)
        
        example_action = QAction("Charger exemple", self)
        example_action.triggered.connect(self._load_default_example)
        edit_menu.addAction(example_action)
        
        # Menu Résolution
        solve_menu = menubar.addMenu("Résolution")
        
        solve_action = QAction("Résoudre", self)
        solve_action.setShortcut("F5")
        solve_action.triggered.connect(self._solve)
        solve_menu.addAction(solve_action)
        
        stop_action = QAction("Arrêter", self)
        stop_action.setShortcut("Escape")
        stop_action.triggered.connect(self._stop_solving)
        solve_menu.addAction(stop_action)
        
        # Menu Aide
        help_menu = menubar.addMenu("Aide")
        
        help_action = QAction("Documentation", self)
        help_action.setShortcut("F1")
        help_action.triggered.connect(self._show_help)
        help_menu.addAction(help_action)
        
        about_action = QAction("À propos", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
        
    def _setup_toolbar(self):
        """Configure la barre d'outils"""
        toolbar = QToolBar("Barre d'outils principale")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        new_btn = QPushButton("📄 Nouveau")
        new_btn.clicked.connect(self._new_instance)
        toolbar.addWidget(new_btn)
        
        open_btn = QPushButton("📂 Ouvrir")
        open_btn.clicked.connect(self._open_file)
        toolbar.addWidget(open_btn)
        
        save_btn = QPushButton("💾 Sauvegarder")
        save_btn.clicked.connect(self._save_file)
        toolbar.addWidget(save_btn)
        
        toolbar.addSeparator()
        
        random_btn = QPushButton("🎲 Aléatoire")
        random_btn.clicked.connect(self._generate_random)
        toolbar.addWidget(random_btn)
        
        example_btn = QPushButton("📋 Exemple")
        example_btn.clicked.connect(self._load_default_example)
        toolbar.addWidget(example_btn)
        
        toolbar.addSeparator()
        
        solve_btn = QPushButton("▶ Résoudre")
        solve_btn.clicked.connect(self._solve)
        toolbar.addWidget(solve_btn)
        
    def _setup_statusbar(self):
        """Configure la barre de statut"""
        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("Prêt - Sélectionnez un conteneur cible")
        
    def _apply_styles(self):
        """Applique les styles CSS"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
            }
            QTableWidget {
                gridline-color: #dddddd;
                background-color: white;
            }
            QTableWidget::item:selected {
                background-color: #4CAF50;
                color: white;
            }
            QProgressBar {
                border: 1px solid #cccccc;
                border-radius: 5px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
            }
            QComboBox {
                border: 2px solid #4CAF50;
                border-radius: 5px;
                padding: 5px;
            }
        """)
    
    def _load_default_example(self):
        """Charge un exemple par défaut"""
        self.data_input._load_example()
        self._on_data_changed()
        
    def _on_data_changed(self):
        """Appelé quand les données changent"""
        data = self.data_input.get_instance_data()
        
        # Filtrer les piles vides
        stacks = [s for s in data['stacks'] if s]
        
        if stacks:
            self.current_stacks = stacks
            
            # Créer les attributs des conteneurs
            self.container_attrs = {}
            all_containers = []
            
            for stack in stacks:
                for container_id in stack:
                    all_containers.append(container_id)
                    self.container_attrs[container_id] = {
                        'weight': data['weights'].get(container_id, 20.0),
                        'fragile': data['fragile'].get(container_id, False),
                        'hazardous': data['hazardous'].get(container_id, False)
                    }
            
            # Mettre à jour la visualisation
            self.terminal_viz.set_configuration(stacks, self.container_attrs)
            
            # Mettre à jour la liste des conteneurs cibles
            self._update_target_list(all_containers)
            
            self.statusbar.showMessage(
                f"Terminal: {len(stacks)} piles, {len(all_containers)} conteneurs"
            )
    
    def _update_target_list(self, containers: list):
        """Met à jour la liste des conteneurs cibles disponibles"""
        self.target_combo.clear()
        
        for container_id in sorted(containers):
            # Trouver la position du conteneur
            pos_text = ""
            for s, stack in enumerate(self.current_stacks):
                if container_id in stack:
                    tier = stack.index(container_id)
                    blocking = len(stack) - tier - 1
                    pos_text = f" (Pile {s+1}, {blocking} bloquants)"
                    break
            
            self.target_combo.addItem(
                f"Conteneur {container_id}{pos_text}",
                container_id
            )
        
        if containers:
            self._on_target_changed(0)
    
    def _on_target_changed(self, index):
        """Appelé quand le conteneur cible change"""
        if index < 0:
            return
        
        target = self.target_combo.currentData()
        if target is None:
            return
        
        self.current_target = target
        
        # Trouver les infos sur le conteneur
        for s, stack in enumerate(self.current_stacks):
            if target in stack:
                tier = stack.index(target)
                blocking = stack[tier + 1:]
                
                if blocking:
                    info = f"📍 Pile {s+1}, Position {tier+1} - {len(blocking)} conteneur(s) à déplacer: {blocking}"
                    self.target_info_label.setStyleSheet("font-weight: bold; color: #FF5722;")
                else:
                    info = f"✅ Pile {s+1}, Position {tier+1} - Accessible directement!"
                    self.target_info_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
                
                self.target_info_label.setText(info)
                
                # Mettre en surbrillance le conteneur cible
                self.terminal_viz.clear_highlights()
                for stack_widget in self.terminal_viz.stack_widgets:
                    stack_widget.highlight_container(target)
                break
    
    def _solve(self):
        """Lance la résolution pour accéder au conteneur cible"""
        if not self.current_stacks:
            QMessageBox.warning(
                self, "Erreur",
                "Veuillez d'abord configurer le terminal."
            )
            return
        
        if self.current_target is None:
            QMessageBox.warning(
                self, "Erreur",
                "Veuillez sélectionner un conteneur cible."
            )
            return
        
        # Créer l'instance
        data = self.data_input.get_instance_data()
        
        instance = TargetCRPInstance(
            stacks=[list(s) for s in self.current_stacks],
            target_container=self.current_target,
            max_height=self.max_height_spin.value(),
            weights=data['weights'],
            fragile=data['fragile'],
            hazardous=data['hazardous'],
            crane_cost=self.crane_cost_spin.value(),
            fragile_penalty=self.fragile_penalty_spin.value()
        )
        
        # Désactiver le bouton
        self.solve_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        # Méthode
        method = "heuristic" if self.method_combo.currentIndex() == 0 else "exact"
        time_limit = self.time_limit_spin.value()
        
        # Créer et lancer le thread
        self.solver_thread = TargetSolverThread(instance, method, time_limit)
        self.solver_thread.finished.connect(self._on_solve_finished)
        self.solver_thread.progress.connect(self._on_solve_progress)
        self.solver_thread.error.connect(self._on_solve_error)
        self.solver_thread.start()
        
    def _stop_solving(self):
        """Arrête la résolution"""
        if self.solver_thread and self.solver_thread.isRunning():
            self.solver_thread.terminate()
            self.solver_thread.wait()
            self.solve_btn.setEnabled(True)
            self.progress_bar.setVisible(False)
            self.statusbar.showMessage("Résolution annulée")
    
    @Slot(object)
    def _on_solve_finished(self, solution: TargetCRPSolution):
        """Appelé quand la résolution est terminée"""
        self.current_solution = solution
        self.solve_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        # Afficher le résultat principal
        if solution.target_retrieved:
            result_html = f"""
            <div style='text-align: center; padding: 15px;'>
                <h2 style='color: #4CAF50;'>✅ Solution Trouvée!</h2>
                <p style='font-size: 18px;'>
                    <b>Conteneur cible:</b> {solution.target_container}<br><br>
                    <b style='font-size: 24px; color: #2196F3;'>
                        {solution.total_relocations} relocalisation(s)
                    </b><br>
                    nécessaire(s) pour accéder au conteneur
                </p>
                <p style='color: #666;'>
                    Coût total: {solution.total_cost:.2f}<br>
                    Temps: {solution.solve_time:.3f}s<br>
                    Statut: {solution.status}
                </p>
            </div>
            """
        else:
            result_html = f"""
            <div style='text-align: center; padding: 15px;'>
                <h2 style='color: #f44336;'>❌ Échec</h2>
                <p>Impossible d'accéder au conteneur {solution.target_container}</p>
                <p style='color: #666;'>Statut: {solution.status}</p>
            </div>
            """
        
        self.result_label.setText(result_html)
        self.result_label.setTextFormat(Qt.TextFormat.RichText)
        
        # Afficher la solution directement (TargetCRPSolution est compatible)
        self.solution_display.set_solution(solution)
        
        # Mettre à jour la visualisation
        if solution.states:
            self.terminal_viz.set_configuration(
                solution.states[0],
                self.container_attrs
            )
        
        self.statusbar.showMessage(
            f"Solution: {solution.total_relocations} relocalisations pour conteneur {solution.target_container}"
        )
    
    @Slot(str)
    def _on_solve_progress(self, message):
        """Affiche la progression"""
        self.progress_label.setText(message)
        self.statusbar.showMessage(message)
    
    @Slot(str)
    def _on_solve_error(self, error_msg):
        """Gère les erreurs"""
        self.solve_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        QMessageBox.critical(
            self, "Erreur de résolution",
            f"Une erreur s'est produite:\n{error_msg}"
        )
    
    @Slot(int)
    def _on_step_changed(self, step):
        """Appelé quand l'étape de visualisation change"""
        if self.current_solution and step < len(self.current_solution.states):
            self.terminal_viz.set_configuration(
                self.current_solution.states[step],
                self.container_attrs
            )
            
            # Mettre en surbrillance le mouvement
            if step > 0 and step <= len(self.current_solution.moves):
                move = self.current_solution.moves[step - 1]
                container_id, from_stack, to_stack, _ = move
                if to_stack >= 0:
                    self.terminal_viz.highlight_move(from_stack, to_stack, container_id)
                else:
                    self.terminal_viz.clear_highlights()
    
    def _new_instance(self):
        """Crée une nouvelle instance"""
        self.data_input._clear_all()
        self.current_stacks = []
        self.current_target = None
        self.current_solution = None
        self.target_combo.clear()
        self.terminal_viz.set_configuration([])
        self.result_label.setText("Sélectionnez un conteneur cible et cliquez sur Résoudre")
        self.statusbar.showMessage("Nouvelle instance")
    
    def _generate_random(self):
        """Génère une instance aléatoire"""
        self.data_input._generate_random()
    
    def _open_file(self):
        """Ouvre un fichier d'instance"""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir une instance",
            "", "Fichiers JSON (*.json);;Tous les fichiers (*)"
        )
        
        if filename:
            try:
                with open(filename, 'r') as f:
                    data = json.load(f)
                
                self.data_input.num_stacks_spin.setValue(len(data['stacks']))
                self.data_input.max_height_spin.setValue(data.get('max_height', 6))
                self.data_input._update_stacks_table()
                
                for i, stack in enumerate(data['stacks']):
                    from PySide6.QtWidgets import QTableWidgetItem
                    item = QTableWidgetItem(','.join(map(str, stack)))
                    self.data_input.stacks_table.setItem(i, 1, item)
                
                self._on_data_changed()
                self.statusbar.showMessage(f"Instance chargée depuis {filename}")
                
            except Exception as e:
                QMessageBox.critical(
                    self, "Erreur",
                    f"Impossible de charger le fichier:\n{str(e)}"
                )
    
    def _save_file(self):
        """Sauvegarde l'instance courante"""
        if not self.current_stacks:
            QMessageBox.warning(self, "Erreur", "Aucune instance à sauvegarder.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Sauvegarder l'instance",
            "", "Fichiers JSON (*.json)"
        )
        
        if filename:
            try:
                data = self.data_input.get_instance_data()
                data['stacks'] = self.current_stacks
                
                with open(filename, 'w') as f:
                    json.dump(data, f, indent=2)
                
                self.statusbar.showMessage(f"Instance sauvegardée dans {filename}")
                
            except Exception as e:
                QMessageBox.critical(
                    self, "Erreur",
                    f"Impossible de sauvegarder:\n{str(e)}"
                )
    
    def _export_solution(self):
        """Exporte la solution courante"""
        if self.current_solution is None:
            QMessageBox.warning(self, "Erreur", "Aucune solution à exporter.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Exporter la solution",
            "", "Fichiers JSON (*.json);;Fichiers texte (*.txt)"
        )
        
        if filename:
            try:
                sol = self.current_solution
                
                if filename.endswith('.json'):
                    data = {
                        'target_container': sol.target_container,
                        'status': sol.status,
                        'total_relocations': sol.total_relocations,
                        'total_cost': sol.total_cost,
                        'solve_time': sol.solve_time,
                        'blocking_containers': sol.blocking_containers,
                        'moves': [
                            {
                                'container': m[0],
                                'from_stack': m[1],
                                'to_stack': m[2],
                                'type': m[3]
                            }
                            for m in sol.moves
                        ]
                    }
                    with open(filename, 'w') as f:
                        json.dump(data, f, indent=2)
                else:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write("=== Solution CRP - Conteneur Cible ===\n\n")
                        f.write(f"Conteneur cible: {sol.target_container}\n")
                        f.write(f"Conteneurs bloquants: {sol.blocking_containers}\n")
                        f.write(f"Relocalisations nécessaires: {sol.total_relocations}\n")
                        f.write(f"Coût total: {sol.total_cost:.2f}\n")
                        f.write(f"Temps: {sol.solve_time:.3f} s\n")
                        f.write(f"Statut: {sol.status}\n\n")
                        f.write("Mouvements:\n")
                        for i, m in enumerate(sol.moves):
                            if m[3] == 'retrieve':
                                f.write(f"  {i+1}. RETRAIT: Conteneur {m[0]} de pile {m[1]+1}\n")
                            else:
                                f.write(f"  {i+1}. RELOCALISATION: Conteneur {m[0]}: pile {m[1]+1} → pile {m[2]+1}\n")
                
                self.statusbar.showMessage(f"Solution exportée dans {filename}")
                
            except Exception as e:
                QMessageBox.critical(
                    self, "Erreur",
                    f"Impossible d'exporter:\n{str(e)}"
                )
    
    def _show_help(self):
        """Affiche l'aide"""
        help_text = """
<h2>🚢 Container Relocation Problem - Aide</h2>

<h3>Objectif</h3>
<p>Accéder à un <b>conteneur cible</b> dans un terminal portuaire 
en minimisant le nombre de <b>relocalisations</b> nécessaires.</p>

<h3>Utilisation</h3>
<ol>
<li><b>Configurer le terminal:</b> Définissez les piles et leurs conteneurs</li>
<li><b>Choisir le conteneur cible:</b> Sélectionnez dans la liste déroulante</li>
<li><b>Résoudre:</b> Cliquez pour calculer le chemin optimal</li>
<li><b>Visualiser:</b> Naviguez dans les étapes de la solution</li>
</ol>

<h3>Méthodes de résolution</h3>
<ul>
<li><b>Heuristique:</b> Rapide, bonne solution approximative</li>
<li><b>PLNE Gurobi:</b> Solution optimale garantie (plus lent)</li>
</ul>

<h3>Légende</h3>
<ul>
<li>Les nombres représentent les identifiants des conteneurs</li>
<li>Les conteneurs bloquants sont ceux au-dessus du conteneur cible</li>
<li>Une relocalisation = déplacer un conteneur vers une autre pile</li>
</ul>
        """
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Aide")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(help_text)
        msg.exec()
    
    def _show_about(self):
        """Affiche le dialogue À propos"""
        dialog = AboutDialog(self)
        dialog.exec()
    
    def closeEvent(self, event):
        """Gère la fermeture"""
        if self.solver_thread and self.solver_thread.isRunning():
            reply = QMessageBox.question(
                self, "Confirmation",
                "Une résolution est en cours. Voulez-vous vraiment quitter?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return
            self.solver_thread.terminate()
            self.solver_thread.wait()
        
        event.accept()
