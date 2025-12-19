"""
Module de visualisation des résultats d'optimisation.
"""

import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QWidget, QVBoxLayout
import numpy as np


class ResultVisualizer(QWidget):
    """Widget pour afficher les visualisations des résultats."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.figure = Figure(figsize=(10, 8))
        self.canvas = FigureCanvas(self.figure)
        
        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas)
        
        self.results = None
        self.data = None
    
    def plot_results(self, results, data):
        """Affiche les visualisations des résultats."""
        self.results = results
        self.data = data
        
        self.figure.clear()
        
        # Créer une grille de sous-graphiques
        gs = self.figure.add_gridspec(3, 2, hspace=0.4, wspace=0.3)
        
        # 1. Décomposition des coûts (Pie chart)
        ax1 = self.figure.add_subplot(gs[0, 0])
        self.plot_cost_breakdown(ax1)
        
        # 2. Utilisation des conteneurs (Bar chart)
        ax2 = self.figure.add_subplot(gs[0, 1])
        self.plot_container_usage(ax2)
        
        # 3. Allocation finale (Heatmap)
        ax3 = self.figure.add_subplot(gs[1, :])
        self.plot_allocation_heatmap(ax3)
        
        # 4. Flux de mouvements (Bar chart)
        ax4 = self.figure.add_subplot(gs[2, :])
        self.plot_movement_flows(ax4)
        
        self.canvas.draw()
    
    def plot_cost_breakdown(self, ax):
        """Graphique circulaire de la décomposition des coûts."""
        costs = [
            self.results['movement_cost'],
            self.results['access_cost'],
            self.results['fixed_cost']
        ]
        labels = ['Mouvements', 'Accès', 'Fixes']
        colors = ['#e74c3c', '#3498db', '#95a5a6']
        
        # Filtrer les coûts nuls
        non_zero = [(c, l, col) for c, l, col in zip(costs, labels, colors) if c > 0.01]
        if non_zero:
            costs, labels, colors = zip(*non_zero)
        
        wedges, texts, autotexts = ax.pie(
            costs, labels=labels, autopct='%1.1f%%',
            startangle=90, colors=colors,
            textprops={'fontsize': 9}
        )
        
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        ax.set_title('Décomposition des Coûts', fontsize=11, fontweight='bold')
    
    def plot_container_usage(self, ax):
        """Graphique à barres de l'utilisation des conteneurs."""
        containers = sorted(self.data['containers'])
        usage = []
        capacities = []
        
        for j in containers:
            # Calculer l'utilisation
            used = sum(self.results['x'].get((i, j), 0) for i in self.data['items'])
            usage.append(used)
            capacities.append(self.data['capacities'][j])
        
        x = np.arange(len(containers))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, usage, width, label='Utilisé', color='#2ecc71', alpha=0.8)
        bars2 = ax.bar(x + width/2, capacities, width, label='Capacité', color='#95a5a6', alpha=0.6)
        
        ax.set_xlabel('Conteneurs', fontsize=10, fontweight='bold')
        ax.set_ylabel('Quantité', fontsize=10, fontweight='bold')
        ax.set_title('Utilisation vs Capacité des Conteneurs', fontsize=11, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels([f'C{j}' for j in containers])
        ax.legend(fontsize=9)
        ax.grid(axis='y', alpha=0.3)
        
        # Ajouter les valeurs sur les barres
        for bar in bars1:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.0f}',
                       ha='center', va='bottom', fontsize=8)
    
    def plot_allocation_heatmap(self, ax):
        """Heatmap de l'allocation finale."""
        items = sorted(self.data['items'])
        containers = sorted(self.data['containers'])
        
        # Créer la matrice d'allocation
        matrix = np.zeros((len(items), len(containers)))
        for i_idx, i in enumerate(items):
            for j_idx, j in enumerate(containers):
                matrix[i_idx, j_idx] = self.results['x'].get((i, j), 0)
        
        im = ax.imshow(matrix, cmap='YlOrRd', aspect='auto', interpolation='nearest')
        
        # Ajouter une barre de couleur
        cbar = self.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label('Quantité', rotation=270, labelpad=15, fontsize=9)
        
        # Configurer les axes
        ax.set_xticks(np.arange(len(containers)))
        ax.set_yticks(np.arange(len(items)))
        ax.set_xticklabels([f'C{j}' for j in containers], fontsize=9)
        ax.set_yticklabels([f'I{i}' for i in items], fontsize=9)
        
        ax.set_xlabel('Conteneurs', fontsize=10, fontweight='bold')
        ax.set_ylabel('Items', fontsize=10, fontweight='bold')
        ax.set_title('Allocation Finale (x_ij)', fontsize=11, fontweight='bold')
        
        # Ajouter les valeurs dans les cellules
        for i in range(len(items)):
            for j in range(len(containers)):
                if matrix[i, j] > 0.1:
                    text = ax.text(j, i, f'{matrix[i, j]:.1f}',
                                 ha="center", va="center", color="black", fontsize=8)
    
    def plot_movement_flows(self, ax):
        """Graphique des flux de mouvements principaux."""
        if not self.results['y']:
            ax.text(0.5, 0.5, 'Aucun mouvement nécessaire',
                   ha='center', va='center', transform=ax.transAxes,
                   fontsize=12, color='gray')
            ax.set_title('Flux de Mouvements', fontsize=11, fontweight='bold')
            ax.axis('off')
            return
        
        # Trier les mouvements par quantité (top 15)
        sorted_moves = sorted(self.results['y'].items(), key=lambda x: x[1], reverse=True)[:15]
        
        labels = [f"I{i}: C{j}→C{k}" for (i, j, k), _ in sorted_moves]
        quantities = [qty for _, qty in sorted_moves]
        
        colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(labels)))
        bars = ax.barh(range(len(labels)), quantities, color=colors, alpha=0.8)
        
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel('Quantité déplacée', fontsize=10, fontweight='bold')
        ax.set_title('Principaux Flux de Mouvements (Top 15)', fontsize=11, fontweight='bold')
        ax.grid(axis='x', alpha=0.3)
        
        # Ajouter les valeurs sur les barres
        for bar in bars:
            width = bar.get_width()
            ax.text(width, bar.get_y() + bar.get_height()/2.,
                   f'{width:.1f}',
                   ha='left', va='center', fontsize=8, color='black')
        
        ax.invert_yaxis()
    
    def save_figure(self, filename):
        """Sauvegarde la figure dans un fichier."""
        self.figure.savefig(filename, dpi=300, bbox_inches='tight')
