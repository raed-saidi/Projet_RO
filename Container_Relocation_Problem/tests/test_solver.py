"""
Tests unitaires pour le solveur CRP
"""

import unittest
import sys
import os

# Ajouter le chemin src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from models.simple_solver import SimpleCRPInstance, SimpleCRPSolver, create_random_instance


class TestSimpleCRPInstance(unittest.TestCase):
    """Tests pour la classe SimpleCRPInstance"""
    
    def test_creation(self):
        """Test de création d'une instance"""
        stacks = [[3, 1], [2, 4]]
        instance = SimpleCRPInstance(stacks=stacks, max_height=5)
        
        self.assertEqual(instance.num_stacks, 2)
        self.assertEqual(instance.num_containers, 4)
        self.assertEqual(instance.max_height, 5)
    
    def test_all_containers(self):
        """Test de récupération de tous les conteneurs"""
        stacks = [[3, 1], [2]]
        instance = SimpleCRPInstance(stacks=stacks)
        
        containers = instance.all_containers
        self.assertEqual(len(containers), 3)
        
        priorities = [c[0] for c in containers]
        self.assertIn(1, priorities)
        self.assertIn(2, priorities)
        self.assertIn(3, priorities)


class TestSimpleCRPSolver(unittest.TestCase):
    """Tests pour le solveur CRP"""
    
    def test_simple_case(self):
        """Test d'un cas simple sans relocalisation nécessaire"""
        # Pile déjà ordonnée: 1 au sommet, 2 en bas
        stacks = [[2, 1]]
        instance = SimpleCRPInstance(stacks=stacks)
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        self.assertEqual(solution.total_relocations, 0)
        self.assertEqual(len([m for m in solution.moves if m[3] == 'retrieve']), 2)
    
    def test_one_relocation(self):
        """Test d'un cas avec une relocalisation"""
        # Conteneur 1 bloqué par 2
        stacks = [[1, 2], []]
        instance = SimpleCRPInstance(stacks=stacks, max_height=5)
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        # On doit relocaliser le 2 pour accéder au 1
        self.assertEqual(solution.total_relocations, 1)
    
    def test_multiple_stacks(self):
        """Test avec plusieurs piles"""
        stacks = [[4, 2, 6], [3, 8, 1], [7, 5], [9, 10]]
        instance = SimpleCRPInstance(stacks=stacks, max_height=6)
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        # Vérifier que la solution est valide
        self.assertIsNotNone(solution)
        self.assertGreaterEqual(solution.total_relocations, 0)
        
        # Vérifier que tous les conteneurs sont retirés
        retrieves = [m[0] for m in solution.moves if m[3] == 'retrieve']
        self.assertEqual(len(retrieves), 10)
        
        # Vérifier l'ordre des retraits
        expected_order = list(range(1, 11))
        self.assertEqual(retrieves, expected_order)
    
    def test_solution_states(self):
        """Test que les états sont correctement générés"""
        stacks = [[2, 1], [3]]
        instance = SimpleCRPInstance(stacks=stacks)
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        # Premier état = configuration initiale
        self.assertEqual(solution.states[0], stacks)
        
        # Dernier état = toutes les piles vides
        last_state = solution.states[-1]
        for stack in last_state:
            self.assertEqual(len(stack), 0)


class TestRandomInstance(unittest.TestCase):
    """Tests pour la génération d'instances aléatoires"""
    
    def test_random_generation(self):
        """Test de génération aléatoire"""
        instance = create_random_instance(
            num_stacks=4,
            max_height=5,
            fill_ratio=0.6,
            seed=42
        )
        
        self.assertEqual(instance.num_stacks, 4)
        self.assertLessEqual(
            max(len(s) for s in instance.stacks),
            instance.max_height
        )
    
    def test_reproducibility(self):
        """Test de reproductibilité avec seed"""
        instance1 = create_random_instance(seed=123)
        instance2 = create_random_instance(seed=123)
        
        self.assertEqual(instance1.stacks, instance2.stacks)


class TestConstraints(unittest.TestCase):
    """Tests pour les contraintes avancées"""
    
    def test_max_height_respected(self):
        """Test que la hauteur maximale est respectée"""
        stacks = [[1, 2, 3], [4, 5], []]
        instance = SimpleCRPInstance(stacks=stacks, max_height=4)
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        # Vérifier que chaque état respecte la hauteur max
        for state in solution.states:
            for stack in state:
                self.assertLessEqual(len(stack), instance.max_height)
    
    def test_weight_attributes(self):
        """Test que les attributs de poids sont pris en compte"""
        # Cas avec relocalisation nécessaire (1 bloqué par 2)
        stacks = [[1, 2], []]
        weights = {1: 50.0, 2: 10.0}
        instance = SimpleCRPInstance(
            stacks=stacks,
            max_height=5,
            weights=weights,
            weight_penalty=0.1
        )
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve()
        
        # Le coût devrait inclure les pénalités de poids (relocalisation de 2)
        self.assertGreater(solution.total_cost, 0)
        self.assertEqual(solution.total_relocations, 1)


class TestPerformance(unittest.TestCase):
    """Tests de performance"""
    
    def test_large_instance_heuristic(self):
        """Test d'une grande instance avec l'heuristique"""
        instance = create_random_instance(
            num_stacks=8,
            max_height=10,
            fill_ratio=0.7
        )
        
        solver = SimpleCRPSolver(instance)
        solution = solver.solve(method="heuristic")
        
        # Doit terminer en moins de 5 secondes
        self.assertLess(solution.solve_time, 5.0)
        self.assertIsNotNone(solution.moves)


if __name__ == '__main__':
    unittest.main(verbosity=2)
