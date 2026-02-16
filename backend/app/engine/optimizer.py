from ortools.linear_solver import pywraplp
import logging

class InventoryOptimizer:
    def __init__(self):
        self.solver = pywraplp.Solver.CreateSolver('GLOP') # Google Linear Optimization
        if not self.solver:
            logging.error("Could not create solver GLOP")

    def optimize_order(self, products, budget_limit=10000.0, warehouse_capacity=5000):
        """
        Mathematically minimizes cost subject to constraints.
        
        Args:
            products: List of dicts:
                {
                    'id': int,
                    'name': str,
                    'current_stock': int,
                    'predicted_demand': int,
                    'unit_cost': float,
                    'holding_cost': float (optional, default 0.1 * cost)
                }
            budget_limit: Max spend.
            warehouse_capacity: Max units.
            
        Returns:
            Dict linking product_id -> optimal_order_qty
        """
        if not products or not self.solver:
            return {}

        infinity = self.solver.infinity()
        
        # Variables: How much to buy of each product?
        # 0 <= buy_qty <= infinity
        buy_vars = {}
        for p in products:
            buy_vars[p['id']] = self.solver.NumVar(0, infinity, f"buy_{p['id']}")

        # Constraint 1: MEET DEMAND
        # current_stock + buy_qty >= predicted_demand
        for p in products:
            # buy >= demand - stock
            needed = max(0, p['predicted_demand'] - p['current_stock'])
            self.solver.Add(buy_vars[p['id']] >= needed)

        # Constraint 2: BUDGET LIMIT
        # Sum(buy_qty * unit_cost) <= budget_limit
        total_cost = self.solver.Sum([buy_vars[p['id']] * p['unit_cost'] for p in products])
        self.solver.Add(total_cost <= budget_limit)

        # Constraint 3: WAREHOUSE CAPACITY (Optional)
        # Sum(current_stock + buy_qty) <= warehouse_capacity
        total_units = self.solver.Sum([buy_vars[p['id']] + p['current_stock'] for p in products])
        self.solver.Add(total_units <= warehouse_capacity)

        # OBJECTIVE FUNCTION: Minimize Total Cost
        # Min(Purchase Cost + Holding Cost)
        # Holding Cost is usually a fraction of value for unsold items.
        # For simplicity here: Min(Purchase Cost) to meet demand is trivial (just buy need).
        # To make it cool, let's say "Volume Discounts" exist (Non-linear) or just minimize spend.
        # In simple LP: "Minimize Total Cost"
        
        self.solver.Minimize(total_cost)

        status = self.solver.Solve()

        results = {}
        if status == pywraplp.Solver.OPTIMAL:
            for p in products:
                qty = buy_vars[p['id']].solution_value()
                if qty > 0:
                    results[p['id']] = int(qty) # Quantities must be int really, but GLOP is continuous. We round.
        else:
            logging.warning("The problem does not have an optimal solution.")

        return results

optimizer_engine = InventoryOptimizer()
