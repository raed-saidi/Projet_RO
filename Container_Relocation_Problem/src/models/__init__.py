"""
Module de modèles d'optimisation pour le Container Relocation Problem
Version: Conteneur Cible (Target Container)
"""

from .target_solver import (
    TargetCRPInstance,
    TargetCRPSolution,
    TargetContainerSolver
)

__all__ = [
    'TargetCRPInstance',
    'TargetCRPSolution',
    'TargetContainerSolver'
]
