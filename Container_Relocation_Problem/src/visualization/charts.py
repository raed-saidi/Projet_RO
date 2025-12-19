"""
Module de visualisation avancée avec Matplotlib
Génère des graphiques pour l'analyse des solutions
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass


class CRPVisualizationCanvas(FigureCanvas):
    """Canvas Matplotlib pour visualisation dans Qt"""
    
    def __init__(self, parent=None, width=8, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # Configuration
        self.fig.set_facecolor('#f5f5f5')
        
    def plot_terminal_state(self, stacks: List[List[int]], 
                           container_attrs: Dict[int, dict] = None,
                           title: str = "État du Terminal",
                           highlight: Tuple[int, int, int] = None):
        """
        Affiche l'état actuel du terminal
        
        Args:
            stacks: Liste des piles de conteneurs
            container_attrs: Attributs des conteneurs
            title: Titre du graphique
            highlight: (from_stack, to_stack, container) pour mise en surbrillance
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        num_stacks = len(stacks)
        max_height = max(len(s) for s in stacks) if stacks else 0
        max_height = max(max_height, 6)
        
        container_width = 0.8
        container_height = 0.8
        
        # Dessiner chaque pile
        for stack_idx, stack in enumerate(stacks):
            x_base = stack_idx
            
            # Fond de la pile
            bg_color = '#e0e0e0'
            if highlight:
                if stack_idx == highlight[0]:
                    bg_color = '#fff3e0'  # Orange clair pour source
                elif stack_idx == highlight[1]:
                    bg_color = '#e8f5e9'  # Vert clair pour destination
            
            ax.add_patch(mpatches.Rectangle(
                (x_base - 0.45, -0.2), 0.9, max_height + 0.4,
                facecolor=bg_color, edgecolor='#bdbdbd', linewidth=1
            ))
            
            # Dessiner les conteneurs
            for tier_idx, priority in enumerate(stack):
                attrs = container_attrs.get(priority, {}) if container_attrs else {}
                color = self._get_container_color(priority, attrs)
                
                x = x_base - container_width/2
                y = tier_idx
                
                is_highlighted = (highlight and priority == highlight[2])
                
                # Rectangle du conteneur
                rect = mpatches.FancyBboxPatch(
                    (x, y), container_width, container_height,
                    boxstyle="round,pad=0.02",
                    facecolor=color,
                    edgecolor='yellow' if is_highlighted else 'black',
                    linewidth=3 if is_highlighted else 1
                )
                ax.add_patch(rect)
                
                # Texte de priorité
                ax.text(x_base, y + container_height/2, str(priority),
                       ha='center', va='center', fontsize=12, fontweight='bold',
                       color='white')
                
                # Indicateurs
                if attrs.get('fragile', False):
                    ax.text(x + container_width - 0.1, y + container_height - 0.15,
                           '!', fontsize=8, color='red', fontweight='bold')
                if attrs.get('hazardous', False):
                    ax.text(x + container_width - 0.1, y + 0.1,
                           '☢', fontsize=8, color='orange')
            
            # Label de pile
            ax.text(x_base, -0.5, f"Pile {stack_idx + 1}",
                   ha='center', va='top', fontsize=10)
        
        # Configuration des axes
        ax.set_xlim(-0.7, num_stacks - 0.3)
        ax.set_ylim(-0.8, max_height + 0.5)
        ax.set_aspect('equal')
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.axis('off')
        
        self.draw()
    
    def plot_solution_analysis(self, moves: List[Tuple], 
                              retrieval_order: List[int] = None):
        """
        Affiche une analyse graphique de la solution
        """
        self.fig.clear()
        
        # Sous-graphiques
        ax1 = self.fig.add_subplot(221)
        ax2 = self.fig.add_subplot(222)
        ax3 = self.fig.add_subplot(212)
        
        # 1. Répartition des types de mouvements
        relocates = sum(1 for m in moves if m[3] == 'relocate')
        retrieves = sum(1 for m in moves if m[3] == 'retrieve')
        
        ax1.pie([relocates, retrieves], 
               labels=['Relocalisations', 'Retraits'],
               colors=['#ff9800', '#4caf50'],
               autopct='%1.1f%%',
               explode=(0.05, 0))
        ax1.set_title('Répartition des Mouvements')
        
        # 2. Mouvements par pile source
        if moves:
            source_counts = {}
            for m in moves:
                if m[3] == 'relocate':
                    source = m[1]
                    source_counts[source] = source_counts.get(source, 0) + 1
            
            if source_counts:
                piles = list(source_counts.keys())
                counts = list(source_counts.values())
                ax2.bar([f"Pile {p+1}" for p in piles], counts, color='#2196f3')
                ax2.set_title('Relocalisations par Pile Source')
                ax2.set_ylabel('Nombre')
        
        # 3. Timeline des mouvements
        if moves:
            times = list(range(1, len(moves) + 1))
            containers = [m[0] for m in moves]
            colors = ['#4caf50' if m[3] == 'retrieve' else '#ff9800' for m in moves]
            
            ax3.scatter(times, containers, c=colors, s=100, alpha=0.7)
            
            # Relier les points
            for i in range(len(times) - 1):
                ax3.plot([times[i], times[i+1]], [containers[i], containers[i+1]],
                        'k--', alpha=0.3)
            
            ax3.set_xlabel('Étape')
            ax3.set_ylabel('Priorité du Conteneur')
            ax3.set_title('Séquence des Mouvements')
            ax3.grid(True, alpha=0.3)
            
            # Légende
            legend_elements = [
                mpatches.Patch(facecolor='#4caf50', label='Retrait'),
                mpatches.Patch(facecolor='#ff9800', label='Relocalisation')
            ]
            ax3.legend(handles=legend_elements, loc='upper right')
        
        self.fig.tight_layout()
        self.draw()
    
    def plot_comparison(self, results: List[Dict]):
        """
        Compare plusieurs résultats de résolution
        """
        self.fig.clear()
        ax = self.fig.add_subplot(111)
        
        names = [r.get('name', f"Sol {i+1}") for i, r in enumerate(results)]
        relocations = [r.get('relocations', 0) for r in results]
        costs = [r.get('cost', 0) for r in results]
        times = [r.get('time', 0) for r in results]
        
        x = np.arange(len(names))
        width = 0.25
        
        bars1 = ax.bar(x - width, relocations, width, label='Relocalisations', color='#2196f3')
        bars2 = ax.bar(x, costs, width, label='Coût total', color='#ff9800')
        bars3 = ax.bar(x + width, [t * 100 for t in times], width, label='Temps (×100)', color='#4caf50')
        
        ax.set_xlabel('Solution')
        ax.set_ylabel('Valeur')
        ax.set_title('Comparaison des Solutions')
        ax.set_xticks(x)
        ax.set_xticklabels(names)
        ax.legend()
        
        # Ajouter les valeurs sur les barres
        for bar in bars1:
            height = bar.get_height()
            ax.annotate(f'{int(height)}',
                       xy=(bar.get_x() + bar.get_width() / 2, height),
                       ha='center', va='bottom', fontsize=8)
        
        self.fig.tight_layout()
        self.draw()
    
    def _get_container_color(self, priority: int, attrs: dict) -> str:
        """Retourne la couleur d'un conteneur"""
        if attrs.get('hazardous', False):
            return '#ef5350'  # Rouge
        if attrs.get('fragile', False):
            return '#42a5f5'  # Bleu
        
        # Dégradé vert -> jaune -> rouge basé sur la priorité
        max_p = 20
        ratio = min(priority / max_p, 1.0)
        
        if ratio < 0.5:
            r = int(76 + 180 * ratio * 2)
            g = 175
            b = 80
        else:
            r = 255
            g = int(175 - 100 * (ratio - 0.5) * 2)
            b = 80
        
        return f'#{r:02x}{g:02x}{b:02x}'


def create_solution_report(solution, instance, output_path: str = None) -> str:
    """
    Génère un rapport complet de la solution
    
    Args:
        solution: Solution du problème
        instance: Instance du problème
        output_path: Chemin de sortie pour le fichier (optionnel)
    
    Returns:
        Rapport sous forme de chaîne de caractères
    """
    report = []
    report.append("=" * 70)
    report.append("RAPPORT DE SOLUTION - CONTAINER RELOCATION PROBLEM")
    report.append("=" * 70)
    report.append("")
    
    # Résumé de l'instance
    report.append("INSTANCE DU PROBLÈME")
    report.append("-" * 40)
    report.append(f"Nombre de piles: {len(instance.stacks)}")
    report.append(f"Nombre de conteneurs: {sum(len(s) for s in instance.stacks)}")
    report.append(f"Hauteur maximale: {instance.max_height}")
    report.append(f"Coût par mouvement: {instance.crane_cost}")
    report.append("")
    
    report.append("Configuration initiale:")
    for i, stack in enumerate(instance.stacks):
        report.append(f"  Pile {i+1}: {stack}")
    report.append("")
    
    # Résumé de la solution
    report.append("RÉSULTATS DE L'OPTIMISATION")
    report.append("-" * 40)
    report.append(f"Statut: {solution.status}")
    report.append(f"Nombre de relocalisations: {solution.total_relocations}")
    report.append(f"Coût total: {solution.total_cost:.2f}")
    report.append(f"Temps de résolution: {solution.solve_time:.4f} secondes")
    report.append(f"Solution optimale: {'Oui' if solution.optimal else 'Non'}")
    report.append("")
    
    # Détail des mouvements
    report.append("SÉQUENCE DES MOUVEMENTS")
    report.append("-" * 40)
    
    for i, move in enumerate(solution.moves):
        priority, from_stack, to_stack, move_type = move
        
        if move_type == 'retrieve':
            report.append(f"{i+1:3d}. RETRAIT    - Conteneur P{priority:2d} de Pile {from_stack+1}")
        else:
            report.append(f"{i+1:3d}. RELOCALISE - Conteneur P{priority:2d}: Pile {from_stack+1} → Pile {to_stack+1}")
    
    report.append("")
    
    # Analyse
    report.append("ANALYSE DE LA SOLUTION")
    report.append("-" * 40)
    
    relocates = sum(1 for m in solution.moves if m[3] == 'relocate')
    retrieves = sum(1 for m in solution.moves if m[3] == 'retrieve')
    
    report.append(f"Total mouvements: {len(solution.moves)}")
    report.append(f"  - Relocalisations: {relocates}")
    report.append(f"  - Retraits: {retrieves}")
    
    if retrieves > 0:
        efficiency = relocates / retrieves
        report.append(f"Ratio relocalisations/retraits: {efficiency:.2f}")
    
    # Mouvements par pile
    source_counts = {}
    dest_counts = {}
    for m in solution.moves:
        if m[3] == 'relocate':
            source_counts[m[1]] = source_counts.get(m[1], 0) + 1
            dest_counts[m[2]] = dest_counts.get(m[2], 0) + 1
    
    if source_counts:
        report.append("")
        report.append("Relocalisations par pile source:")
        for pile, count in sorted(source_counts.items()):
            report.append(f"  Pile {pile+1}: {count}")
    
    if dest_counts:
        report.append("")
        report.append("Relocalisations par pile destination:")
        for pile, count in sorted(dest_counts.items()):
            report.append(f"  Pile {pile+1}: {count}")
    
    report.append("")
    report.append("=" * 70)
    report.append("FIN DU RAPPORT")
    report.append("=" * 70)
    
    report_text = "\n".join(report)
    
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
    
    return report_text


def plot_gantt_chart(solution, output_path: str = None):
    """
    Crée un diagramme de Gantt des opérations
    """
    fig, ax = plt.subplots(figsize=(12, 6))
    
    moves = solution.moves
    if not moves:
        return
    
    containers = sorted(set(m[0] for m in moves))
    container_positions = {c: i for i, c in enumerate(containers)}
    
    for i, move in enumerate(moves):
        priority, from_stack, to_stack, move_type = move
        y = container_positions[priority]
        
        if move_type == 'retrieve':
            color = '#4caf50'
            label = f"Retrait P{from_stack+1}"
        else:
            color = '#ff9800'
            label = f"P{from_stack+1}→P{to_stack+1}"
        
        ax.barh(y, 1, left=i, height=0.6, color=color, edgecolor='black')
        ax.text(i + 0.5, y, label, ha='center', va='center', fontsize=8)
    
    ax.set_yticks(range(len(containers)))
    ax.set_yticklabels([f"Conteneur P{c}" for c in containers])
    ax.set_xlabel('Étape')
    ax.set_title('Diagramme de Gantt des Opérations')
    ax.grid(True, axis='x', alpha=0.3)
    
    # Légende
    legend_elements = [
        mpatches.Patch(facecolor='#4caf50', edgecolor='black', label='Retrait'),
        mpatches.Patch(facecolor='#ff9800', edgecolor='black', label='Relocalisation')
    ]
    ax.legend(handles=legend_elements, loc='upper right')
    
    plt.tight_layout()
    
    if output_path:
        plt.savefig(output_path, dpi=150)
    
    return fig
