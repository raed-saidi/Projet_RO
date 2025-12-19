"""
Weapon Systems Selection Optimization Application
Operations Research Project - INSAT

This application solves the defense weapon systems selection problem
using Integer Linear Programming with Gurobi solver.

Main Entry Point
"""

import sys
from PyQt5.QtWidgets import QApplication
from main_window import WeaponSystemsApp


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    window = WeaponSystemsApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
