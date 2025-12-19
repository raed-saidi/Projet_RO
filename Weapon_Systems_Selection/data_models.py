"""
Data Models and Default Configurations
Operations Research Project - INSAT
"""


class WeaponSystemsData:
    """Data model for weapon systems optimization problem"""
    
    def __init__(self, n_systems=10):
        self.n_systems = n_systems
        self.init_default_data()
    
    def init_default_data(self):
        """Initialize with realistic default data"""
        self.system_names = [
            "F-35 Fighter Jet",
            "Patriot Missile System",
            "M1 Abrams Tank",
            "Apache Helicopter",
            "Aegis Destroyer",
            "THAAD Defense",
            "Predator Drone",
            "Howitzer Artillery",
            "Submarine",
            "Radar System"
        ]
        
        self.categories_list = [
            "Air Superiority",
            "Air Defense",
            "Ground Forces",
            "Air Support",
            "Naval",
            "Missile Defense",
            "Reconnaissance",
            "Artillery",
            "Naval",
            "Intelligence"
        ]
        
        # Costs in millions USD
        self.costs = [100, 150, 8, 50, 1800, 200, 20, 5, 2000, 30]
        
        # Effectiveness scores (0-100)
        self.effectiveness = [95, 90, 85, 88, 92, 85, 75, 70, 90, 80]
        
        # Strategic importance (1-10)
        self.strategic_importance = [9, 8, 7, 8, 9, 9, 7, 6, 10, 8]
        
        # Capabilities (operational capacity units)
        self.capabilities = [100, 120, 80, 90, 150, 130, 60, 50, 140, 70]
        
        # Maximum quantities
        self.max_quantities = [50, 20, 200, 40, 5, 15, 100, 150, 3, 50]
        
        # Budget in millions USD
        self.budget = 5000
        
        # Minimum total capability requirement (single number instead of per category)
        self.min_requirements = {
            "total": 800  # Minimum total operational capability
        }
        
        # Compatibility matrix (1 = compatible, 0 = incompatible)
        self.compatibility_matrix = [[1]*self.n_systems for _ in range(self.n_systems)]
        # Example: Some systems might be incompatible due to tech standards
        self.compatibility_matrix[0][6] = 0  # Fighter vs Drone conflict
        self.compatibility_matrix[6][0] = 0
