"""
Unified Gurobi Optimization Suite Launcher
INSAT - Operations Research Project
December 2025

This launcher provides a unified interface to access 5 different optimization problems.
"""

import sys
import os
import subprocess
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QGridLayout, QScrollArea, QMessageBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPalette, QColor


class OptimizationCard(QFrame):
    """A card widget representing an optimization problem"""
    
    def __init__(self, title, icon, description, color, launch_callback):
        super().__init__()
        self.launch_callback = launch_callback
        self.color = color
        self.setup_ui(title, icon, description)
        
    def setup_ui(self, title, icon, description):
        self.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Raised)
        self.setLineWidth(2)
        self.setMinimumSize(350, 200)
        self.setMaximumSize(450, 250)
        
        # Styling
        self.setStyleSheet(f"""
            OptimizationCard {{
                background-color: white;
                border: 2px solid {self.color};
                border-radius: 15px;
            }}
            OptimizationCard:hover {{
                background-color: #f8f9fa;
                border: 3px solid {self.color};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Icon and Title row
        header_layout = QHBoxLayout()
        
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 32))
        header_layout.addWidget(icon_label)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_label.setStyleSheet(f"color: {self.color};")
        title_label.setWordWrap(True)
        header_layout.addWidget(title_label, 1)
        
        layout.addLayout(header_layout)
        
        # Description
        desc_label = QLabel(description)
        desc_label.setFont(QFont("Arial", 10))
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #555;")
        layout.addWidget(desc_label)
        
        layout.addStretch()
        
        # Launch button
        launch_btn = QPushButton("🚀 Lancer / Launch")
        launch_btn.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        launch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        launch_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.color};
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 20px;
            }}
            QPushButton:hover {{
                background-color: {self._darken_color(self.color)};
            }}
            QPushButton:pressed {{
                background-color: {self._darken_color(self.color, 0.7)};
            }}
        """)
        launch_btn.clicked.connect(self.launch_callback)
        layout.addWidget(launch_btn)
        
    def _darken_color(self, hex_color, factor=0.85):
        """Darken a hex color"""
        hex_color = hex_color.lstrip('#')
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        r, g, b = int(r * factor), int(g * factor), int(b * factor)
        return f"#{r:02x}{g:02x}{b:02x}"


class UnifiedLauncher(QMainWindow):
    """Main launcher window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Gurobi Optimization Suite - INSAT")
        self.setGeometry(100, 100, 1200, 800)
        self.setMinimumSize(900, 600)
        
        # Get the base directory
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        
        self.setup_ui()
        
    def setup_ui(self):
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # Background styling - Light Mode
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f6fa;
            }
        """)
        
        # Title Section
        title_frame = QFrame()
        title_frame.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border-radius: 15px;
                padding: 10px;
                border: 1px solid #dcdde1;
            }
        """)
        title_layout = QVBoxLayout(title_frame)
        
        # Main title
        title_label = QLabel("🔬 Gurobi Optimization Suite")
        title_label.setFont(QFont("Arial", 28, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50;")
        title_layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("INSAT - Recherche Opérationnelle | Operations Research")
        subtitle_label.setFont(QFont("Arial", 14))
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #555;")
        title_layout.addWidget(subtitle_label)
        
        # Description
        desc_label = QLabel("Sélectionnez un problème d'optimisation ci-dessous / Select an optimization problem below")
        desc_label.setFont(QFont("Arial", 11))
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setStyleSheet("color: #777;")
        title_layout.addWidget(desc_label)
        
        main_layout.addWidget(title_frame)
        
        # Scroll area for cards
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #f5f6fa;
                border: none;
            }
            QScrollArea > QWidget > QWidget {
                background-color: #f5f6fa;
            }
        """)
        
        # Cards container
        cards_widget = QWidget()
        cards_widget.setStyleSheet("background-color: #f5f6fa;")
        cards_layout = QGridLayout(cards_widget)
        cards_layout.setSpacing(25)
        cards_layout.setContentsMargins(20, 20, 20, 20)
        
        # Define the 5 optimization problems
        problems = [
            {
                "title": "Parallel Machine Scheduler",
                "icon": "📅",
                "description": "Ordonnancement sur machines parallèles. Minimise le makespan avec contraintes de capacité, dates limites et précédence.",
                "color": "#e74c3c",
                "path": os.path.join(self.base_dir, "Parallel_Machine_Scheduling", "bounhas"),
                "script": "gui.py"
            },
            {
                "title": "Container Rebalancing",
                "icon": "🚢",
                "description": "Optimisation du rééquilibrage de conteneurs. Minimise les coûts de mouvement et d'accès.",
                "color": "#3498db",
                "path": os.path.join(self.base_dir, "Container_Rebalancing", "container_optimization"),
                "script": "main.py"
            },
            {
                "title": "Container Relocation (CRP)",
                "icon": "📦",
                "description": "Problème de relocalisation de conteneurs portuaires. Minimise les mouvements pour accéder à un conteneur cible.",
                "color": "#2ecc71",
                "path": os.path.join(self.base_dir, "Container_Relocation_Problem"),
                "script": os.path.join("src", "main.py")
            },
            {
                "title": "Facility-Market Optimizer (UFL)",
                "icon": "🏭",
                "description": "Localisation d'usines et allocation de marchés. Minimise coûts d'ouverture, transport et production.",
                "color": "#9b59b6",
                "path": os.path.join(self.base_dir, "Facility_Location_Problem", "facility-market-optimizer-main", "FrontendPYQT"),
                "script": "interface.py"
            },
            {
                "title": "Weapon Systems Selector",
                "icon": "🎯",
                "description": "Sélection optimale de systèmes d'armement. Maximise l'efficacité sous contraintes budgétaires.",
                "color": "#f39c12",
                "path": os.path.join(self.base_dir, "Weapon_Systems_Selection", "RO"),
                "script": "main.py"
            }
        ]
        
        # Create cards in a 3x2 grid
        for i, problem in enumerate(problems):
            row = i // 3
            col = i % 3
            
            card = OptimizationCard(
                title=problem["title"],
                icon=problem["icon"],
                description=problem["description"],
                color=problem["color"],
                launch_callback=lambda checked, p=problem: self.launch_problem(p)
            )
            cards_layout.addWidget(card, row, col, Qt.AlignmentFlag.AlignCenter)
        
        scroll_area.setWidget(cards_widget)
        main_layout.addWidget(scroll_area, 1)
        
        # Footer
        footer_label = QLabel("💡 Chaque problème utilise Gurobi comme solveur d'optimisation")
        footer_label.setFont(QFont("Arial", 10))
        footer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer_label.setStyleSheet("color: #666;")
        main_layout.addWidget(footer_label)
        
        # Version info
        version_label = QLabel("Version 1.0 | Décembre 2025")
        version_label.setFont(QFont("Arial", 9))
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet("color: #555;")
        main_layout.addWidget(version_label)
    
    def launch_problem(self, problem):
        """Launch the selected optimization problem"""
        script_path = os.path.join(problem["path"], problem["script"])
        
        if not os.path.exists(script_path):
            QMessageBox.critical(
                self,
                "Erreur / Error",
                f"Le fichier n'existe pas / File not found:\n{script_path}"
            )
            return
        
        try:
            # Launch the script as a subprocess
            subprocess.Popen(
                [sys.executable, problem["script"]],
                cwd=problem["path"]
            )
            
            self.statusBar().showMessage(f"✅ Lancé: {problem['title']}", 5000)
            
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur / Error",
                f"Impossible de lancer l'application:\n{str(e)}"
            )


def main():
    app = QApplication(sys.argv)
    
    # Set application-wide font
    app.setFont(QFont("Segoe UI", 10))
    
    # Set application style
    app.setStyle("Fusion")
    
    # Create and show the launcher
    launcher = UnifiedLauncher()
    launcher.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
