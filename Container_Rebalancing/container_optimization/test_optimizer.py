"""
Tests unitaires pour le module d'optimisation.
"""

import unittest
import sys
import os

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from optimizer import ContainerOptimizer


class TestContainerOptimizer(unittest.TestCase):
    """Tests pour la classe ContainerOptimizer."""
    
    def setUp(self):
        """Prépare les données de test."""
        self.optimizer = ContainerOptimizer()
        
        # Données de test simples
        self.test_data = {
            'items': [0, 1],
            'containers': [0, 1],
            'quantities': {0: 50, 1: 60},
            'capacities': {0: 80, 1: 80},
            'initial_allocation': {
                (0, 0): 30, (0, 1): 20,
                (1, 0): 40, (1, 1): 20
            },
            'movement_costs': {
                (0, 0, 1): 2.0, (0, 1, 0): 2.0,
                (1, 0, 1): 2.0, (1, 1, 0): 2.0,
                (0, 0, 0): 0.0, (0, 1, 1): 0.0,
                (1, 0, 0): 0.0, (1, 1, 1): 0.0
            },
            'access_costs': {
                (0, 0): 1.0, (0, 1): 1.5,
                (1, 0): 1.2, (1, 1): 1.0
            },
            'fixed_costs': {0: 50, 1: 50},
            'BigM': 1e6
        }
    
    def test_optimizer_initialization(self):
        """Teste l'initialisation de l'optimiseur."""
        self.assertIsNotNone(self.optimizer)
        self.assertIsNone(self.optimizer.model)
        self.assertIsNone(self.optimizer.results)
    
    def test_solve_feasible_problem(self):
        """Teste la résolution d'un problème faisable."""
        results = self.optimizer.solve(self.test_data)
        
        self.assertIsNotNone(results)
        self.assertEqual(results['status'], 'optimal')
        self.assertIn('objective_value', results)
        self.assertIn('solve_time', results)
        self.assertGreater(results['solve_time'], 0)
    
    def test_solve_with_callback(self):
        """Teste la résolution avec fonction de callback."""
        messages = []
        
        def callback(msg):
            messages.append(msg)
        
        results = self.optimizer.solve(self.test_data, callback)
        
        self.assertGreater(len(messages), 0)
        self.assertEqual(results['status'], 'optimal')
    
    def test_infeasible_problem(self):
        """Teste un problème infaisable."""
        infeasible_data = self.test_data.copy()
        # Capacités insuffisantes
        infeasible_data['capacities'] = {0: 20, 1: 20}
        
        results = self.optimizer.solve(infeasible_data)
        
        self.assertIn(results['status'], ['infeasible', 'other'])
    
    def test_result_structure(self):
        """Teste la structure des résultats."""
        results = self.optimizer.solve(self.test_data)
        
        if results['status'] == 'optimal':
            required_keys = [
                'status', 'objective_value', 'solve_time',
                'x', 'y', 'z', 'gap', 'num_vars', 'num_constraints',
                'movement_cost', 'access_cost', 'fixed_cost'
            ]
            
            for key in required_keys:
                self.assertIn(key, results)
    
    def test_solution_summary(self):
        """Teste la génération du résumé de solution."""
        results = self.optimizer.solve(self.test_data)
        
        if results['status'] == 'optimal':
            summary = self.optimizer.get_solution_summary()
            self.assertIsInstance(summary, str)
            self.assertGreater(len(summary), 0)
            self.assertIn('RÉSUMÉ', summary)
    
    def test_quantity_conservation(self):
        """Teste la conservation des quantités."""
        results = self.optimizer.solve(self.test_data)
        
        if results['status'] == 'optimal':
            for item in self.test_data['items']:
                total_allocated = sum(
                    results['x'].get((item, cont), 0)
                    for cont in self.test_data['containers']
                )
                expected = self.test_data['quantities'][item]
                self.assertAlmostEqual(total_allocated, expected, places=2)
    
    def test_capacity_constraints(self):
        """Teste le respect des capacités."""
        results = self.optimizer.solve(self.test_data)
        
        if results['status'] == 'optimal':
            for cont in self.test_data['containers']:
                if results['z'][cont] == 1:
                    total_used = sum(
                        results['x'].get((item, cont), 0)
                        for item in self.test_data['items']
                    )
                    capacity = self.test_data['capacities'][cont]
                    self.assertLessEqual(total_used, capacity + 0.01)


class TestDataValidation(unittest.TestCase):
    """Tests pour la validation des données."""
    
    def test_empty_items(self):
        """Teste avec liste d'items vide."""
        data = {
            'items': [],
            'containers': [0, 1],
            'quantities': {},
            'capacities': {0: 100, 1: 100},
            'initial_allocation': {},
            'movement_costs': {},
            'access_costs': {},
            'fixed_costs': {0: 50, 1: 50}
        }
        
        optimizer = ContainerOptimizer()
        results = optimizer.solve(data)
        
        # Devrait gérer gracieusement ou retourner une erreur
        self.assertIn('status', results)
    
    def test_negative_quantities(self):
        """Teste avec quantités négatives."""
        data = {
            'items': [0],
            'containers': [0],
            'quantities': {0: -10},
            'capacities': {0: 100},
            'initial_allocation': {(0, 0): 0},
            'movement_costs': {(0, 0, 0): 0},
            'access_costs': {(0, 0): 1},
            'fixed_costs': {0: 50}
        }
        
        optimizer = ContainerOptimizer()
        results = optimizer.solve(data)
        
        # Devrait détecter l'infaisabilité ou l'erreur
        self.assertIn('status', results)


def run_tests():
    """Exécute tous les tests."""
    print("=" * 60)
    print("TESTS UNITAIRES - Optimisation de Conteneurs")
    print("=" * 60)
    print()
    
    # Créer une suite de tests
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestContainerOptimizer))
    suite.addTests(loader.loadTestsFromTestCase(TestDataValidation))
    
    # Exécuter les tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print()
    print("=" * 60)
    print(f"Tests exécutés: {result.testsRun}")
    print(f"Réussites: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Échecs: {len(result.failures)}")
    print(f"Erreurs: {len(result.errors)}")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
