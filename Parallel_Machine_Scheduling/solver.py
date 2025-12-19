"""
Step 1: Basic Parallel Machine Scheduler
Assigns jobs to machines to minimize completion time
Using PuLP (open-source LP solver)
"""

import pulp


class Scheduler:
    def __init__(self, jobs, num_machines, machine_capacities=None, due_dates=None, 
                 precedence=None, unavailable_windows=None):
        """
        jobs: List of dicts {'id': int, 'duration': float}
        num_machines: Number of machines (int)
        machine_capacities: List of max capacity per machine (or None for unlimited)
        due_dates: List of due dates per job (or None)
        precedence: List of tuples (job_i, job_j) meaning job_i before job_j
        unavailable_windows: Dict {machine_id: [(start, end), ...]}
        """
        self.jobs = jobs
        self.num_machines = num_machines
        self.machine_capacities = machine_capacities or [float('inf')] * num_machines
        self.due_dates = due_dates or [float('inf')] * len(jobs)
        self.precedence = precedence or []
        self.unavailable_windows = unavailable_windows or {}
    
    def solve(self):
        """Build and solve the scheduling problem"""
        # Create problem
        prob = pulp.LpProblem("Scheduling", pulp.LpMinimize)
        
        n_jobs = len(self.jobs)
        n_machines = self.num_machines
        
        # Decision variables: x[i,j] = 1 if job i on machine j
        x = {}
        for i in range(n_jobs):
            for j in range(n_machines):
                x[i, j] = pulp.LpVariable(f"x_{i}_{j}", cat='Binary')
        
        # Start times and completion times
        S = [pulp.LpVariable(f"S_{i}", lowBound=0) for i in range(n_jobs)]
        C = [pulp.LpVariable(f"C_{i}", lowBound=0) for i in range(n_jobs)]
        
        # Tardiness
        T = [pulp.LpVariable(f"T_{i}", lowBound=0) for i in range(n_jobs)]
        
        # Makespan
        Cmax = pulp.LpVariable("Cmax", lowBound=0)
        
        # Binary variables for precedence: y[i,k,j] = 1 if job i before job k on machine j
        y = {}
        for i in range(n_jobs):
            for k in range(n_jobs):
                if i != k:
                    for j in range(n_machines):
                        y[i, k, j] = pulp.LpVariable(f"y_{i}_{k}_{j}", cat='Binary')
        
        self.model = prob
        
        # Each job assigned to exactly one machine
        for i in range(n_jobs):
            prob += pulp.lpSum([x[i, j] for j in range(n_machines)]) == 1
        
        # Completion time = Start time + Duration
        for i in range(n_jobs):
            prob += C[i] == S[i] + self.jobs[i]['duration']
        
        # No job overlaps on same machine using precedence variables
        M = sum(job['duration'] for job in self.jobs)  # Big M
        for i in range(n_jobs):
            for k in range(n_jobs):
                if i != k:
                    for j in range(n_machines):
                        # If both on machine j: either i before k or k before i
                        prob += y[i, k, j] + y[k, i, j] >= x[i, j] + x[k, j] - 1
                        # If i before k: i's completion <= k's start
                        prob += C[i] <= S[k] + M * (1 - y[i, k, j])
        
        # Makespan is max completion time
        for i in range(n_jobs):
            prob += Cmax >= C[i]
        
        # CONSTRAINT 1: Machine Capacity
        for j in range(n_machines):
            if self.machine_capacities[j] < float('inf'):
                prob += pulp.lpSum([self.jobs[i]['duration'] * x[i, j] for i in range(n_jobs)]) <= self.machine_capacities[j]
        
        # CONSTRAINT 2: Job Due Dates & Tardiness
        for i in range(n_jobs):
            if self.due_dates[i] < float('inf'):
                prob += T[i] >= C[i] - self.due_dates[i]
        
        # CONSTRAINT 3: Job Precedence (Job i must complete before Job j starts)
        for (job_i, job_j) in self.precedence:
            prob += C[job_i] <= S[job_j]
        
        # CONSTRAINT 4: Machine Unavailability
        for machine_id, windows in self.unavailable_windows.items():
            for (start, end) in windows:
                for i in range(n_jobs):
                    # If job i is on this machine, it must finish before start
                    prob += C[i] <= start + M * (1 - x[i, machine_id])
        
        # Objective: Minimize makespan (primary) + tardiness (secondary)
        prob += Cmax + 0.1 * pulp.lpSum([T[i] for i in range(n_jobs)])
        
        # Solve
        prob.solve(pulp.PULP_CBC_CMD(msg=0))
        
        if pulp.LpStatus[prob.status] == 'Optimal':
            return self._extract_solution(x, S, C, T, prob.objective.value())
        else:
            return None

    
    def _extract_solution(self, x, S, C, T, objective_value):
        """Extract solution from solver"""
        n_jobs = len(self.jobs)
        n_machines = self.num_machines
        
        # Get assignments
        schedule = {}
        machine_loads = {j: 0 for j in range(n_machines)}
        
        for i in range(n_jobs):
            for j in range(n_machines):
                if x[i, j].varValue > 0.5:
                    schedule[i] = j
                    machine_loads[j] += self.jobs[i]['duration']
        
        # Get start and end times from LP solution
        start_times = {}
        end_times = {}
        
        for i in range(n_jobs):
            start_times[i] = S[i].varValue if S[i].varValue is not None else 0
            end_times[i] = C[i].varValue if C[i].varValue is not None else start_times[i] + self.jobs[i]['duration']
        
        # Get tardiness
        tardiness = {}
        for i in range(n_jobs):
            tardiness[i] = max(0, T[i].varValue if T[i].varValue else 0)
        
        return {
            'makespan': max([end_times[i] for i in range(n_jobs)]) if end_times else 0,
            'objective_value': objective_value,
            'schedule': schedule,  # job_id -> machine_id
            'start_times': start_times,
            'end_times': end_times,
            'machine_loads': machine_loads,
            'tardiness': tardiness
        }

