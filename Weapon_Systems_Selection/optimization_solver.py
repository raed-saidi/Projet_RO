"""
Optimization Solver Module
Contains the optimization logic and threading implementation
Operations Research Project - INSAT
"""

import gurobipy as gp
from gurobipy import GRB
from PyQt5.QtCore import QThread, pyqtSignal


class OptimizationThread(QThread):
    """Thread for running optimization without blocking the UI"""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    progress = pyqtSignal(int)
    
    def __init__(self, data):
        super().__init__()
        self.data = data
        
    def run(self):
        try:
            self.progress.emit(10)
            result = self.solve_optimization()
            self.progress.emit(100)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))
    
    def solve_optimization(self):
        """
        Solve the weapon systems selection problem using Gurobi
        
        Decision Variables:
        x[i] = number of units of weapon system i to purchase
        
        Objective:
        Maximize total effectiveness score
        
        Constraints:
        1. Budget constraint: total cost must not exceed budget
        2. Maximum quantity per system
        3. Minimum total capability requirement
        """
        
        # Extract data
        n_systems = self.data['n_systems']
        costs = self.data['costs']
        effectiveness = self.data['effectiveness']
        budget = self.data['budget']
        categories = self.data['categories']
        capabilities = self.data['capabilities']
        min_requirements = self.data['min_requirements']
        max_quantities = self.data['max_quantities']
        strategic_importance = self.data['strategic_importance']
        
        self.progress.emit(20)
        
        # Create optimization model
        model = gp.Model("WeaponSystemsSelection")
        model.setParam('OutputFlag', 0)  # Suppress Gurobi output
        
        # Decision variables: x[i] = number of units of system i to purchase
        x = model.addVars(n_systems, vtype=GRB.INTEGER, lb=0, name="x")
        
        self.progress.emit(40)
        
        # Objective: Maximize total effectiveness
        model.setObjective(
            gp.quicksum(effectiveness[i] * x[i] for i in range(n_systems)),
            GRB.MAXIMIZE
        )
        
        self.progress.emit(50)
        
        # Constraint 1: Budget constraint
        # Total spending must not exceed available budget
        model.addConstr(
            gp.quicksum(costs[i] * x[i] for i in range(n_systems)) <= budget,
            name="budget"
        )
        
        self.progress.emit(60)
        
        # Constraint 2: Maximum quantity per system
        # Cannot purchase more than max available for each system
        for i in range(n_systems):
            model.addConstr(x[i] <= max_quantities[i], name=f"max_qty_{i}")
        
        self.progress.emit(70)
        
        # Constraint 3: Minimum total capability requirement
        # Total operational capability must meet minimum threshold
        total_min_capability = sum(min_requirements.values()) if min_requirements else 0
        if total_min_capability > 0:
            model.addConstr(
                gp.quicksum(capabilities[i] * x[i] for i in range(n_systems)) >= total_min_capability,
                name="min_total_capability"
            )
        
        self.progress.emit(80)
        
        self.progress.emit(80)
        
        # Solve the model
        model.optimize()
        
        self.progress.emit(90)
        
        # Extract results
        if model.status == GRB.OPTIMAL:
            solution = {
                'status': 'optimal',
                'objective_value': model.objVal,
                'selected_systems': [],
                'quantities': [],
                'total_cost': 0,
                'budget_used_pct': 0,
                'category_distribution': {},
                'total_effectiveness': 0
            }
            
            total_cost = 0
            for i in range(n_systems):
                qty = int(x[i].X)
                if qty > 0:
                    solution['selected_systems'].append(i)
                    solution['quantities'].append(qty)
                    total_cost += costs[i] * qty
                    
                    # Track category distribution
                    cat = categories[i]
                    if cat not in solution['category_distribution']:
                        solution['category_distribution'][cat] = 0
                    solution['category_distribution'][cat] += qty
            
            solution['total_cost'] = total_cost
            solution['budget_used_pct'] = (total_cost / budget) * 100 if budget > 0 else 0
            solution['total_effectiveness'] = model.objVal
            
            return solution
        elif model.status == GRB.INFEASIBLE:
            # Compute IIS to help diagnose the problem
            model.computeIIS()
            infeasible_constraints = []
            for c in model.getConstrs():
                if c.IISConstr:
                    infeasible_constraints.append(c.ConstrName)
            
            message = 'No feasible solution found.\n\n'
            message += 'Possible issues:\n'
            message += '• Budget may be too low for minimum requirements\n'
            message += '• Minimum capability requirements may be too high\n'
            message += '• Incompatible systems may be required by constraints\n'
            if infeasible_constraints:
                message += f'\nConflicting constraints: {", ".join(infeasible_constraints[:5])}'
            
            return {
                'status': 'infeasible',
                'message': message
            }
        else:
            return {
                'status': 'error',
                'message': f'Solver status: {model.status}. Try adjusting the problem parameters.'
            }
