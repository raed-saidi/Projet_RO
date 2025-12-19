"""
Application CRP Solver - Point d'entrée principal
Container Relocation Problem pour les Ports Maritimes

Projet de Recherche Opérationnelle - INSAT
Décembre 2025

Version 2.0 - Mode Conteneur Cible
Permet de choisir un conteneur cible et calcule le nombre minimal
de relocalisations pour y accéder.
"""

import sys
import os

# Ajouter le chemin src au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QPalette, QColor

# Utiliser la nouvelle fenêtre avec sélection du conteneur cible
from gui.main_window_target import MainWindow


def setup_application() -> QApplication:
    """Configure et retourne l'application Qt"""
    # Créer l'application
    app = QApplication(sys.argv)
    
    # Configuration de base
    app.setApplicationName("CRP Solver")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("INSAT")
    app.setOrganizationDomain("insat.rnu.tn")
    
    # Configurer la police par défaut
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    # Configurer le style
    app.setStyle("Fusion")
    
    # Palette de couleurs personnalisée
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(245, 245, 245))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(33, 33, 33))
    palette.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(240, 240, 240))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 220))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.Text, QColor(33, 33, 33))
    palette.setColor(QPalette.ColorRole.Button, QColor(240, 240, 240))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(33, 33, 33))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(76, 175, 80))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    
    app.setPalette(palette)
    
    return app


def main():
    """Point d'entrée principal de l'application"""
    # Vérifier les dépendances
    try:
        import gurobipy
        print("✓ Gurobi trouvé")
    except ImportError:
        print("⚠ Gurobi non trouvé - L'optimisation PLNE ne sera pas disponible")
        print("  Installez Gurobi: pip install gurobipy")
    
    try:
        from PySide6 import QtWidgets
        print("✓ PySide6 trouvé")
    except ImportError:
        print("✗ PySide6 non trouvé!")
        print("  Installez PySide6: pip install PySide6")
        sys.exit(1)
    
    # Créer et configurer l'application
    app = setup_application()
    
    # Créer la fenêtre principale
    window = MainWindow()
    window.show()
    
    print("\n" + "="*60)
    print("CRP Solver - Container Relocation Problem")
    print("Projet de Recherche Opérationnelle - INSAT 2025")
    print("="*60 + "\n")
    
    # Lancer la boucle d'événements
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
