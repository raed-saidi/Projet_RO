"""
Thread worker pour l'exécution non-bloquante de l'optimisation.
"""

from PyQt6.QtCore import QThread, pyqtSignal

# Essayer d'importer la version Gurobi, sinon utiliser la version démo
try:
    from optimizer import ContainerOptimizer
except ImportError:
    from optimizer_demo import ContainerOptimizer


class OptimizationThread(QThread):
    """Thread pour exécuter l'optimisation sans bloquer l'interface."""
    
    # Signaux
    progress_signal = pyqtSignal(str)  # Pour les messages de progression
    finished_signal = pyqtSignal(dict)  # Pour les résultats
    error_signal = pyqtSignal(str)     # Pour les erreurs
    
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.optimizer = ContainerOptimizer()
    
    def run(self):
        """Exécute l'optimisation dans un thread séparé."""
        try:
            results = self.optimizer.solve(self.data, self.emit_progress)
            self.finished_signal.emit(results)
        except Exception as e:
            self.error_signal.emit(str(e))
    
    def emit_progress(self, message):
        """Émet un message de progression."""
        self.progress_signal.emit(message)
