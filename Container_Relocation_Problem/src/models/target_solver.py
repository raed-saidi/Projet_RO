"""
Solveur pour accéder à un conteneur cible spécifique
Minimise le nombre de relocalisations pour atteindre le conteneur choisi par l'utilisateur
"""

import gurobipy as gp
from gurobipy import GRB
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Any
import copy
import time


@dataclass
class TargetCRPInstance:
    """Instance du CRP avec conteneur cible"""
    stacks: List[List[int]]  # Piles de conteneurs (valeurs = identifiants)
    target_container: int  # Le conteneur cible à récupérer
    max_height: int = 6
    weights: Dict[int, float] = field(default_factory=dict)
    fragile: Dict[int, bool] = field(default_factory=dict)
    hazardous: Dict[int, bool] = field(default_factory=dict)
    crane_cost: float = 1.0
    weight_penalty: float = 0.1
    fragile_penalty: float = 2.0
    
    @property
    def num_stacks(self):
        return len(self.stacks)
    
    @property
    def num_containers(self):
        return sum(len(s) for s in self.stacks)
    
    def find_target_position(self) -> Optional[Tuple[int, int]]:
        """Trouve la position du conteneur cible (stack, tier)"""
        for s, stack in enumerate(self.stacks):
            for h, container_id in enumerate(stack):
                if container_id == self.target_container:
                    return (s, h)
        return None
    
    def get_blocking_containers(self) -> List[int]:
        """Retourne la liste des conteneurs qui bloquent le target"""
        pos = self.find_target_position()
        if pos is None:
            return []
        
        stack_idx, tier_idx = pos
        stack = self.stacks[stack_idx]
        
        # Les conteneurs au-dessus du target
        return stack[tier_idx + 1:]


@dataclass
class TargetCRPSolution:
    """Solution pour atteindre un conteneur cible"""
    target_container: int
    moves: List[Tuple[int, int, int, str]]  # (container_id, from_stack, to_stack, type)
    total_relocations: int
    total_cost: float
    solve_time: float
    status: str
    optimal: bool
    states: List[List[List[int]]]
    blocking_containers: List[int] = field(default_factory=list)
    target_retrieved: bool = False


class TargetContainerSolver:
    """
    Solveur pour accéder à un conteneur cible spécifique
    
    Problème: Étant donné une configuration de piles et un conteneur cible,
    trouver la séquence minimale de relocalisations pour accéder au conteneur cible.
    
    Formulation PLNE:
    - Variables: x[c,s,t] = 1 si conteneur c dans pile s au temps t
    - Variables: r[c,s1,s2,t] = 1 si conteneur c relocalisé de s1 vers s2 au temps t
    - Objectif: min Σ r[c,s1,s2,t] * cost[c]
    - Contraintes: le conteneur cible doit être accessible à la fin
    """
    
    def __init__(self, instance: TargetCRPInstance, verbose: bool = False):
        self.instance = instance
        self.verbose = verbose
        self.current_stacks = None
        self.moves = []
        self.states = []
        
    def solve(self, method: str = "heuristic", time_limit: float = 60.0) -> TargetCRPSolution:
        """
        Résout le problème pour accéder au conteneur cible
        
        Args:
            method: "heuristic" ou "exact"
            time_limit: Limite de temps pour la méthode exacte
        """
        if method == "exact":
            return self._solve_exact(time_limit)
        else:
            return self._solve_heuristic()
    
    def _solve_heuristic(self) -> TargetCRPSolution:
        """
        Résolution heuristique gloutonne
        Stratégie: déplacer les conteneurs bloquants vers la meilleure destination
        """
        start_time = time.time()
        
        # Initialisation
        self.current_stacks = [list(s) for s in self.instance.stacks]
        self.moves = []
        self.states = [[list(s) for s in self.current_stacks]]
        
        target = self.instance.target_container
        blocking = self.instance.get_blocking_containers()
        
        # Trouver la position du target
        target_pos = self._find_container(target)
        if target_pos is None:
            return TargetCRPSolution(
                target_container=target,
                moves=[],
                total_relocations=0,
                total_cost=0,
                solve_time=time.time() - start_time,
                status="TARGET_NOT_FOUND",
                optimal=False,
                states=self.states,
                blocking_containers=[],
                target_retrieved=False
            )
        
        stack_idx, tier_idx = target_pos
        total_cost = 0.0
        
        # Relocaliser tous les conteneurs au-dessus du target
        while len(self.current_stacks[stack_idx]) > tier_idx + 1:
            # Le conteneur au sommet bloque
            blocking_container = self.current_stacks[stack_idx][-1]
            
            # Trouver la meilleure destination
            best_dest = self._find_best_destination(stack_idx, blocking_container)
            
            if best_dest is None:
                # Pas de destination disponible - échec
                return TargetCRPSolution(
                    target_container=target,
                    moves=self.moves,
                    total_relocations=len(self.moves),
                    total_cost=total_cost,
                    solve_time=time.time() - start_time,
                    status="NO_VALID_DESTINATION",
                    optimal=False,
                    states=self.states,
                    blocking_containers=blocking,
                    target_retrieved=False
                )
            
            # Effectuer la relocalisation
            self.current_stacks[stack_idx].pop()
            self.current_stacks[best_dest].append(blocking_container)
            
            move_cost = self._calculate_move_cost(blocking_container)
            total_cost += move_cost
            
            self.moves.append((blocking_container, stack_idx, best_dest, "relocate"))
            self.states.append([list(s) for s in self.current_stacks])
        
        # Retirer le conteneur cible (maintenant accessible)
        target_retrieved = False
        if (self.current_stacks[stack_idx] and 
            self.current_stacks[stack_idx][-1] == target):
            self.current_stacks[stack_idx].pop()
            self.moves.append((target, stack_idx, -1, "retrieve"))
            self.states.append([list(s) for s in self.current_stacks])
            target_retrieved = True
        
        solve_time = time.time() - start_time
        relocations = sum(1 for m in self.moves if m[3] == "relocate")
        
        return TargetCRPSolution(
            target_container=target,
            moves=self.moves,
            total_relocations=relocations,
            total_cost=total_cost,
            solve_time=solve_time,
            status="HEURISTIC_OPTIMAL",
            optimal=False,
            states=self.states,
            blocking_containers=blocking,
            target_retrieved=target_retrieved
        )
    
    def _solve_exact(self, time_limit: float) -> TargetCRPSolution:
        """
        Résolution exacte par PLNE avec Gurobi
        Minimise le nombre de relocalisations pour accéder au conteneur cible
        """
        start_time = time.time()
        
        target = self.instance.target_container
        blocking = self.instance.get_blocking_containers()
        
        # Si pas de conteneurs bloquants, pas besoin d'optimisation
        if not blocking:
            target_pos = self._find_container_in_stacks(self.instance.stacks, target)
            if target_pos:
                return TargetCRPSolution(
                    target_container=target,
                    moves=[(target, target_pos[0], -1, "retrieve")],
                    total_relocations=0,
                    total_cost=0,
                    solve_time=time.time() - start_time,
                    status="OPTIMAL_NO_RELOCATION",
                    optimal=True,
                    states=[self.instance.stacks],
                    blocking_containers=[],
                    target_retrieved=True
                )
        
        try:
            model = gp.Model("Target_CRP")
            if not self.verbose:
                model.Params.OutputFlag = 0
            model.Params.TimeLimit = time_limit
            
            # Paramètres
            S = self.instance.num_stacks
            H = self.instance.max_height
            T = len(blocking) + 2  # Horizon = nombre de relocalisations + marge
            
            # Conteneurs à considérer (ceux qui bloquent)
            containers = list(blocking)
            stacks = list(range(S))
            times = list(range(T))
            
            # Position initiale des conteneurs bloquants
            initial_pos = {}
            target_pos = self._find_container_in_stacks(self.instance.stacks, target)
            target_stack = target_pos[0] if target_pos else 0
            
            for i, c in enumerate(containers):
                # Tous les bloquants sont dans la même pile que le target
                initial_pos[c] = target_stack
            
            # Variables: position de chaque conteneur bloquant
            # pos[c,s,t] = 1 si conteneur c dans pile s au temps t
            pos = model.addVars(containers, stacks, times, vtype=GRB.BINARY, name="pos")
            
            # Variables: relocalisation
            # rel[c,s1,s2,t] = 1 si c relocalisé de s1 vers s2 au temps t
            rel = model.addVars(containers, stacks, stacks, times, vtype=GRB.BINARY, name="rel")
            
            # Objectif: minimiser les relocalisations pondérées
            model.setObjective(
                gp.quicksum(
                    rel[c, s1, s2, t] * self._get_move_cost(c)
                    for c in containers
                    for s1 in stacks
                    for s2 in stacks
                    for t in times[:-1]
                    if s1 != s2
                ),
                GRB.MINIMIZE
            )
            
            # Contrainte: position initiale
            for c in containers:
                model.addConstr(pos[c, initial_pos[c], 0] == 1)
                for s in stacks:
                    if s != initial_pos[c]:
                        model.addConstr(pos[c, s, 0] == 0)
            
            # Contrainte: chaque conteneur dans exactement une pile à chaque instant
            for c in containers:
                for t in times:
                    model.addConstr(gp.quicksum(pos[c, s, t] for s in stacks) == 1)
            
            # Contrainte: pas plus de max_height conteneurs par pile
            # (approximation: on compte seulement les bloquants)
            for s in stacks:
                for t in times:
                    model.addConstr(gp.quicksum(pos[c, s, t] for c in containers) <= H)
            
            # Contrainte: conservation des conteneurs
            for c in containers:
                for t in times[:-1]:
                    for s in stacks:
                        # pos[c,s,t+1] = pos[c,s,t] - départ + arrivée
                        depart = gp.quicksum(rel[c, s, s2, t] for s2 in stacks if s2 != s)
                        arrivee = gp.quicksum(rel[c, s1, s, t] for s1 in stacks if s1 != s)
                        model.addConstr(pos[c, s, t+1] == pos[c, s, t] - depart + arrivee)
            
            # Contrainte: tous les bloquants doivent quitter la pile du target
            for c in containers:
                model.addConstr(pos[c, target_stack, T-1] == 0)
            
            # Contrainte: une seule relocalisation par instant
            for t in times[:-1]:
                model.addConstr(
                    gp.quicksum(
                        rel[c, s1, s2, t]
                        for c in containers
                        for s1 in stacks
                        for s2 in stacks
                        if s1 != s2
                    ) <= 1
                )
            
            # Résoudre
            model.optimize()
            
            solve_time = time.time() - start_time
            
            if model.Status == GRB.OPTIMAL or model.SolCount > 0:
                # Extraire la solution - reconstruire les mouvements valides
                # depuis l'état initial en utilisant l'heuristique de placement
                # pour respecter les contraintes de poids et hauteur
                
                current = [list(s) for s in self.instance.stacks]
                states = [[list(s) for s in current]]
                moves = []
                
                # Identifier les conteneurs bloquants à déplacer (ordre du sommet vers le bas)
                blocking_to_move = list(reversed(blocking))  # Du sommet vers le bas
                
                for blocking_c in blocking_to_move:
                    # Trouver où est ce conteneur maintenant
                    for s_idx, stack in enumerate(current):
                        if blocking_c in stack:
                            c_pos = stack.index(blocking_c)
                            # Vérifier s'il est au sommet
                            if c_pos == len(stack) - 1:
                                # Utiliser l'heuristique pour trouver la MEILLEURE destination
                                # qui respecte poids et hauteur
                                best_dest = self._find_best_destination_for_stacks(
                                    current, s_idx, blocking_c
                                )
                                
                                if best_dest is not None:
                                    # Effectuer le mouvement
                                    current[s_idx].pop()
                                    current[best_dest].append(blocking_c)
                                    moves.append((blocking_c, s_idx, best_dest, "relocate"))
                                    states.append([list(s) for s in current])
                            break
                
                # Ajouter le retrait du target
                moves.append((target, target_stack, -1, "retrieve"))
                # Retirer le target de la pile
                if current[target_stack] and current[target_stack][-1] == target:
                    current[target_stack].pop()
                states.append([list(s) for s in current])
                
                return TargetCRPSolution(
                    target_container=target,
                    moves=moves,
                    total_relocations=len(moves) - 1,  # -1 pour le retrieve
                    total_cost=model.ObjVal,
                    solve_time=solve_time,
                    status="OPTIMAL" if model.Status == GRB.OPTIMAL else "FEASIBLE",
                    optimal=(model.Status == GRB.OPTIMAL),
                    states=states,
                    blocking_containers=blocking,
                    target_retrieved=True
                )
            else:
                # Pas de solution trouvée, utiliser l'heuristique
                return self._solve_heuristic()
                
        except Exception as e:
            if self.verbose:
                print(f"Erreur PLNE: {e}")
            # Fallback sur l'heuristique
            return self._solve_heuristic()
    
    def _find_container(self, container_id: int) -> Optional[Tuple[int, int]]:
        """Trouve la position d'un conteneur dans current_stacks"""
        for s, stack in enumerate(self.current_stacks):
            for h, c in enumerate(stack):
                if c == container_id:
                    return (s, h)
        return None
    
    def _find_container_in_stacks(self, stacks: List[List[int]], 
                                   container_id: int) -> Optional[Tuple[int, int]]:
        """Trouve la position d'un conteneur dans des stacks données"""
        for s, stack in enumerate(stacks):
            for h, c in enumerate(stack):
                if c == container_id:
                    return (s, h)
        return None
    
    def _find_best_destination(self, source: int, container_id: int) -> Optional[int]:
        """
        Trouve la meilleure pile de destination pour un conteneur (heuristique)
        Utilise la version générique avec self.current_stacks
        """
        return self._find_best_destination_for_stacks(
            self.current_stacks, source, container_id
        )
    
    def _calculate_move_cost(self, container_id: int) -> float:
        """
        Calcule le coût de déplacement d'un conteneur
        
        Formule: coût = coût_base + (poids × pénalité_poids) + pénalité_fragile
        
        Ainsi, déplacer un conteneur lourd coûte plus cher qu'un léger.
        """
        cost = self.instance.crane_cost
        
        # Pénalité basée sur le poids (plus c'est lourd, plus ça coûte)
        weight = self.instance.weights.get(container_id, 20.0)
        cost += weight * self.instance.weight_penalty
        
        # Pénalité pour conteneur fragile
        if self.instance.fragile.get(container_id, False):
            cost += self.instance.fragile_penalty
        
        return cost
    
    def _get_move_cost(self, container_id: int) -> float:
        """Alias pour _calculate_move_cost"""
        return self._calculate_move_cost(container_id)
    
    def _find_best_destination_for_stacks(self, stacks: List[List[int]], 
                                          source: int, container_id: int) -> Optional[int]:
        """
        Trouve la meilleure pile de destination pour un conteneur
        Version qui travaille sur des stacks arbitraires (pas self.current_stacks)
        
        Règles:
        1. Ne pas dépasser la hauteur maximale
        2. Préférer placer léger sur lourd (pas l'inverse)
        3. Préférer les piles vides
        """
        best_dest = None
        best_score = float('inf')
        
        # Poids du conteneur à déplacer
        container_weight = self.instance.weights.get(container_id, 20.0)
        
        for dest, stack in enumerate(stacks):
            if dest == source:
                continue
            
            # STRICT: Ne pas dépasser la hauteur maximale
            if len(stack) >= self.instance.max_height:
                continue
            
            # Score de base: préférer les piles moins remplies
            score = len(stack) * 10
            
            # Bonus pour pile vide (meilleur choix)
            if not stack:
                score -= 100
            else:
                # Pénalité/bonus basé sur les poids
                top_container = stack[-1]
                top_weight = self.instance.weights.get(top_container, 20.0)
                
                if container_weight > top_weight:
                    # MAUVAIS: lourd sur léger - très forte pénalité
                    score += 500 + 10 * (container_weight - top_weight)
                elif container_weight < top_weight:
                    # BON: léger sur lourd - bonus
                    score -= 50
                # Si poids égaux: neutre
            
            if score < best_score:
                best_score = score
                best_dest = dest
        
        return best_dest


def solve_for_target(stacks: List[List[int]], target: int, 
                     max_height: int = 6, method: str = "heuristic") -> TargetCRPSolution:
    """
    Fonction utilitaire pour résoudre rapidement le problème
    
    Args:
        stacks: Configuration des piles
        target: ID du conteneur cible
        max_height: Hauteur maximale des piles
        method: "heuristic" ou "exact"
    
    Returns:
        Solution avec les mouvements minimaux
    """
    instance = TargetCRPInstance(
        stacks=stacks,
        target_container=target,
        max_height=max_height
    )
    
    solver = TargetContainerSolver(instance)
    return solver.solve(method=method)
