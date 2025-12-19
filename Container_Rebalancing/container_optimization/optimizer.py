"""
Module d'optimisation pour le problème de rééquilibrage de conteneurs.
"""

from gurobipy import Model, GRB
import time


class ContainerOptimizer:
    """Classe pour résoudre le problème d'optimisation de conteneurs."""
    
    def __init__(self):
        self.model = None
        self.results = None
        self.status = None
        self.solve_time = 0
        
    def solve(self, data, callback=None):
        """
        Résout le problème d'optimisation.
        
        Args:
            data: Dictionnaire contenant les données du problème
            callback: Fonction de rappel pour les messages de progression
            
        Returns:
            dict: Résultats de l'optimisation
        """
        try:
            start_time = time.time()
            
            if callback:
                callback("Initialisation du modèle Gurobi...")
            
            # Extraction des données
            I = data['items']
            J = data['containers']
            q = data['quantities']
            cap = data['capacities']
            init = data['initial_allocation']
            cost_move = data['movement_costs']
            access_cost = data['access_costs']
            fixed_open = data['fixed_costs']
            BigM = data.get('BigM', 1e6)
            
            # Création du modèle
            m = Model("ContainerRebalancing")
            m.setParam('OutputFlag', 0)  # Désactiver la sortie console
            
            if callback:
                callback("Création des variables de décision...")
            
            # Variables de décision
            x = m.addVars(I, J, name="x", lb=0)
            y = m.addVars(I, J, J, name="y", lb=0)
            z = m.addVars(J, name="z", vtype=GRB.BINARY)
            
            if callback:
                callback("Définition de la fonction objectif...")
            
            # Fonction objectif
            obj_move = sum(cost_move.get((i,j,k), 0) * y[i,j,k] 
                          for i in I for j in J for k in J)
            obj_access = sum(access_cost.get((i,j), 0) * x[i,j] 
                            for i in I for j in J)
            obj_fixed = sum(fixed_open.get(j, 0) * z[j] for j in J)
            
            m.setObjective(obj_move + obj_access + obj_fixed, GRB.MINIMIZE)
            
            if callback:
                callback("Ajout des contraintes...")
            
            # Contrainte (1): Conservation des quantités
            for i in I:
                m.addConstr(sum(x[i,j] for j in J) == q[i], 
                           name=f"quantity_conservation_{i}")
            
            # Contrainte (2): Limites de capacité
            for j in J:
                m.addConstr(sum(x[i,j] for i in I) <= cap[j] * z[j], 
                           name=f"capacity_limit_{j}")
            
            # Contrainte (3): Équilibre des flux
            for i in I:
                for j in J:
                    m.addConstr(
                        x[i,j] == init.get((i,j), 0) + 
                        sum(y[i,k,j] for k in J) - sum(y[i,j,k] for k in J),
                        name=f"flow_balance_{i}_{j}"
                    )
            
            # Contrainte (4): Liaison binaire
            for i in I:
                for j in J:
                    m.addConstr(x[i,j] <= BigM * z[j], 
                               name=f"binary_link_{i}_{j}")
            
            if callback:
                callback("Résolution en cours...")
            
            # Optimisation
            m.optimize()
            
            self.solve_time = time.time() - start_time
            self.model = m
            self.status = m.status
            
            if m.status == GRB.OPTIMAL:
                if callback:
                    callback("Solution optimale trouvée !")
                
                # Extraction des résultats
                self.results = {
                    'status': 'optimal',
                    'objective_value': m.objVal,
                    'solve_time': self.solve_time,
                    'x': {(i,j): x[i,j].X for i in I for j in J if x[i,j].X > 1e-6},
                    'y': {(i,j,k): y[i,j,k].X for i in I for j in J for k in J if y[i,j,k].X > 1e-6},
                    'z': {j: int(z[j].X) for j in J},
                    'gap': m.MIPGap if hasattr(m, 'MIPGap') else 0,
                    'num_vars': m.NumVars,
                    'num_constraints': m.NumConstrs,
                    'movement_cost': sum(cost_move.get((i,j,k), 0) * y[i,j,k].X 
                                        for i in I for j in J for k in J),
                    'access_cost': sum(access_cost.get((i,j), 0) * x[i,j].X 
                                      for i in I for j in J),
                    'fixed_cost': sum(fixed_open.get(j, 0) * z[j].X for j in J)
                }
                
            elif m.status == GRB.INFEASIBLE:
                if callback:
                    callback("Problème infaisable !")
                self.results = {
                    'status': 'infeasible',
                    'message': 'Le problème est infaisable. Vérifiez les contraintes.'
                }
            else:
                if callback:
                    callback(f"Statut: {m.status}")
                self.results = {
                    'status': 'other',
                    'message': f'Statut du solveur: {m.status}'
                }
                
            return self.results
            
        except Exception as e:
            if callback:
                callback(f"Erreur: {str(e)}")
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def get_solution_summary(self):
        """Retourne un résumé textuel de la solution."""
        if not self.results or self.results['status'] != 'optimal':
            return "Aucune solution optimale disponible."
        
        r = self.results
        summary = []
        summary.append("=" * 50)
        summary.append("RÉSUMÉ DE LA SOLUTION OPTIMALE")
        summary.append("=" * 50)
        summary.append(f"\n📊 Valeur de l'objectif: {r['objective_value']:.2f}")
        summary.append(f"   - Coûts de mouvement: {r['movement_cost']:.2f}")
        summary.append(f"   - Coûts d'accès: {r['access_cost']:.2f}")
        summary.append(f"   - Coûts fixes: {r['fixed_cost']:.2f}")
        summary.append(f"\n⏱️  Temps de résolution: {r['solve_time']:.3f} secondes")
        summary.append(f"📈 Gap d'optimalité: {r['gap']*100:.4f}%")
        summary.append(f"🔢 Variables: {r['num_vars']} | Contraintes: {r['num_constraints']}")
        
        # Conteneurs utilisés
        active_containers = [j for j, val in r['z'].items() if val == 1]
        summary.append(f"\n📦 Conteneurs utilisés: {len(active_containers)}")
        summary.append(f"   {', '.join(map(str, active_containers))}")
        
        # Mouvements
        if r['y']:
            summary.append(f"\n🔄 Nombre de mouvements: {len(r['y'])}")
            summary.append("\nPrincipaux mouvements:")
            sorted_moves = sorted(r['y'].items(), key=lambda x: x[1], reverse=True)[:10]
            for (i,j,k), qty in sorted_moves:
                summary.append(f"   Item {i}: {j} → {k} (quantité: {qty:.2f})")
        
        return "\n".join(summary)
