# Operations Research Projects - INSAT

## Projects

### 1. Parallel_Machine_Scheduling
Job scheduling on parallel machines with constraints:
- Machine capacity limits
- Job due dates with tardiness penalty
- Job precedence constraints
- Machine unavailability windows

**Run:** `python main.py`

---

### 2. Container_Rebalancing
Container rebalancing optimization with Gurobi solver.
- Item and container data input
- Non-blocking optimization
- Result visualization

**Run:** `python main.py`

---

### 3. Container_Relocation_Problem
Port container relocation problem (CRP) solver.
- Minimize container movements to access a target container
- Stack-based container storage simulation
- MILP formulation with Gurobi

**Run:** `python src/main.py`

---

### 4. Facility_Location_Problem
Uncapacitated Facility Location (UFL) problem.
- Factory-to-market assignment
- Minimize opening + transport + production costs
- Capacity and demand constraints

**Run:** `python Backend/Gurobi.py`

---

### 5. Weapon_Systems_Selection
Defense weapon systems portfolio optimization.
- Maximize effectiveness under budget
- Integer linear programming
- Capability and quantity constraints

**Run:** `python main.py`

---

## Requirements

```bash
pip install -r requirements.txt
```

Dependencies: PyQt5/PyQt6, Gurobi, pandas, matplotlib
