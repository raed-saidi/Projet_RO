"""
Configuration et paramètres de l'application.
"""

# Configuration de l'interface
UI_CONFIG = {
    'window_title': 'Optimisation de Rééquilibrage de Conteneurs',
    'window_width': 1400,
    'window_height': 900,
    'theme': 'fusion',
}

# Couleurs du thème
COLORS = {
    'primary': '#3498db',      # Bleu
    'success': '#27ae60',      # Vert
    'danger': '#e74c3c',       # Rouge
    'warning': '#f39c12',      # Orange
    'info': '#16a085',         # Turquoise
    'secondary': '#95a5a6',    # Gris
    'dark': '#2c3e50',         # Bleu foncé
    'light': '#ecf0f1',        # Gris clair
}

# Configuration Gurobi
GUROBI_CONFIG = {
    'output_flag': 0,          # Désactiver la sortie console
    'mip_gap': 0.01,          # Gap d'optimalité acceptable (1%)
    'time_limit': 300,         # Limite de temps en secondes (5 min)
    'threads': 0,              # 0 = utiliser tous les threads disponibles
}

# Valeurs par défaut pour les nouveaux problèmes
DEFAULTS = {
    'num_items': 3,
    'num_containers': 3,
    'default_quantity': 100,
    'default_capacity': 150,
    'default_fixed_cost': 50,
    'default_access_cost': 1.0,
    'default_movement_cost_per_unit': 2.0,
    'BigM': 1e6,
}

# Configuration des visualisations
VIZ_CONFIG = {
    'figure_size': (10, 8),
    'dpi': 100,
    'export_dpi': 300,
    'color_maps': {
        'heatmap': 'YlOrRd',
        'bars': 'viridis',
    },
    'font_sizes': {
        'title': 11,
        'label': 10,
        'tick': 9,
        'legend': 9,
    }
}

# Messages de l'interface
MESSAGES = {
    'optimization_started': '🚀 Démarrage de l\'optimisation...',
    'optimization_success': '✅ Optimisation terminée avec succès!',
    'optimization_failed': '❌ Optimisation échouée',
    'data_loaded': 'Données chargées avec succès',
    'data_exported': 'Données exportées avec succès',
    'infeasible_warning': 'Attention: Le problème pourrait être infaisable',
}

# Validation des données
VALIDATION = {
    'min_items': 1,
    'max_items': 100,
    'min_containers': 1,
    'max_containers': 100,
    'min_quantity': 0,
    'max_quantity': 10000,
    'min_capacity': 0,
    'max_capacity': 10000,
    'min_cost': 0,
    'max_cost': 10000,
}

# Format d'export
EXPORT_CONFIG = {
    'json_indent': 2,
    'csv_separator': ',',
    'decimal_places': 2,
}
