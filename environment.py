"""Core Supply Chain Triage environment with real costs, SLAs, and cascade effects."""

import json
import random
from typing import Dict, List, Tuple, Optional, Any, Set
from copy import deepcopy
from collections import defaultdict

from models import (
    SupplyChainAction, SupplyChainObservation, SupplyChainState,
    NodeInfo, EdgeInfo, OrderInfo, DisruptionInfo, DisruptionType,
    OrderStatus, NodeType, ActionType, StakeholderType
)
from graders import get_grader


class SupplyChainEnvironment:
    """Main environment for supply chain disruption triage."""

    def __init__(self, task_id: str, difficulty: str, seed: int = 42):
        """Initialize environment with specific task configuration."""
        self.rng = random.Random(seed)
        self.task_id = task_id
        self.difficulty = difficulty
        self.max_steps = self._get_max_steps()

        # Build network with multiple alternative paths
        self.network = self._build_network()
        
        # Generate orders with dependencies
        self.orders = self._generate_orders()
        
        # Generate disruptions (random placement)
        self.disruptions = self._generate_disruptions()
        
        # Track which disruptions agent has discovered
        self.discovered_disruptions: Set[str] = set()
        
        # State tracking
        self.current_step = 0
        self.actions_taken: List[SupplyChainAction] = []
        self.notification_log: List[Dict[str, Any]] = []
        
        # Cost tracking (REAL costs)
        self.original_total_cost = self._calculate_path_cost_for_all_orders()
        self.current_total_cost = self.original_total_cost
        self.reroute_costs: Dict[str, float] = {}  # order_id -> additional cost
        
        # SLA tracking
        self.sla_breaches: List[str] = []  # order_ids that breached SLA
        self.orders_delivered_on_time = 0
        self.orders_delivered_late = 0
        
        # Cascade tracking
        self.cascade_affected_orders: Set[str] = set()
        self.cascade_mitigated: Set[str] = set()
        
        # Grader for final scoring
        self.grader = get_grader(task_id, difficulty)

    def _get_max_steps(self) -> int:
        """Get maximum steps based on difficulty."""
        if self.difficulty == "easy":
            return 30
        elif self.difficulty == "medium":
            return 50
        else:
            return 100

    def _build_network(self) -> Dict[str, Any]:
        """Build supply chain network with multiple alternative paths."""
        return {
            "nodes": {
                "Supplier1": {
                    "name": "Supplier 1",
                    "type": NodeType.SUPPLIER,
                    "capacity": 10000,
                    "inventory": 5000,
                    "status": "active",
                    "location": "China"
                },
                "Supplier2": {
                    "name": "Supplier 2",
                    "type": NodeType.SUPPLIER,
                    "capacity": 8000,
                    "inventory": 4000,
                    "status": "active",
                    "location": "China"
                },
                "Factory1": {
                    "name": "Factory 1",
                    "type": NodeType.MANUFACTURER,
                    "capacity": 8000,
                    "inventory": 3000,
                    "status": "active",
                    "location": "China"
                },
                "Factory2": {
                    "name": "Factory 2",
                    "type": NodeType.MANUFACTURER,
                    "capacity": 6000,
                    "inventory": 2000,
                    "status": "active",
                    "location": "China"
                },
                "Warehouse1": {
                    "name": "Warehouse NYC",
                    "type": NodeType.WAREHOUSE,
                    "capacity": 50000,
                    "inventory": 20000,
                    "status": "active",
                    "location": "NYC"
                },
                "Warehouse2": {
                    "name": "Warehouse LA",
                    "type": NodeType.WAREHOUSE,
                    "capacity": 40000,
                    "inventory": 15000,
                    "status": "active",
                    "location": "LA"
                },
                "Store1": {
                    "name": "Retail NYC",
                    "type": NodeType.RETAILER,
                    "capacity": 5000,
                    "inventory": 1000,
                    "status": "active",
                    "location": "New York"
                },
                "Store2": {
                    "name": "Retail LA",
                    "type": NodeType.RETAILER,
                    "capacity": 4000,
                    "inventory": 800,
                    "status": "active",
                    "location": "Los Angeles"
                }
            },
            "edges": {
                # Primary routes (cheaper, faster)
                "Supplier1→Factory1": {
                    "from": "Supplier1",
                    "to": "Factory1",
                    "cost_per_unit": 2.50,
                    "time_hours": 24,
                    "capacity_per_day": 2000,
                    "status": "active",
                    "route_type": "primary"
                },
                "Supplier2→Factory2": {
                    "from": "Supplier2",
                    "to": "Factory2",
                    "cost_per_unit": 3.00,
                    "time_hours": 36,
                    "capacity_per_day": 1500,
                    "status": "active",
                    "route_type": "alternative"
                },
                "Factory1→Warehouse1": {
                    "from": "Factory1",
                    "to": "Warehouse1",
                    "cost_per_unit": 5.00,
                    "time_hours": 48,
                    "capacity_per_day": 1500,
                    "status": "active",
                    "route_type": "primary"
                },
                "Factory2→Warehouse2": {
                    "from": "Factory2",
                    "to": "Warehouse2",
                    "cost_per_unit": 6.50,
                    "time_hours": 60,
                    "capacity_per_day": 1200,
                    "status": "active",
                    "route_type": "alternative"
                },
                "Warehouse1→Store1": {
                    "from": "Warehouse1",
                    "to": "Store1",
                    "cost_per_unit": 8.00,
                    "time_hours": 36,
                    "capacity_per_day": 1000,
                    "status": "active",
                    "route_type": "primary"
                },
                "Warehouse1→Store2": {
                    "from": "Warehouse1",
                    "to": "Store2",
                    "cost_per_unit": 12.00,
                    "time_hours": 72,
                    "capacity_per_day": 800,
                    "status": "active",
                    "route_type": "primary"
                },
                "Warehouse2→Store1": {
                    "from": "Warehouse2",
                    "to": "Store1",
                    "cost_per_unit": 10.00,
                    "time_hours": 48,
                    "capacity_per_day": 900,
                    "status": "active",
                    "route_type": "alternative"
                },
                "Warehouse2→Store2": {
                    "from": "Warehouse2",
                    "to": "Store2",
                    "cost_per_unit": 7.00,
                    "time_hours": 36,
                    "capacity_per_day": 1000,
                    "status": "active",
                    "route_type": "alternative"
                },
                # Cross routes for flexibility
                "Supplier1→Factory2": {
                    "from": "Supplier1",
                    "to": "Factory2",
                    "cost_per_unit": 4.00,
                    "time_hours": 48,
                    "capacity_per_day": 1000,
                    "status": "active",
                    "route_type": "cross"
                },
                "Supplier2→Factory1": {
                    "from": "Supplier2",
                    "to": "Factory1",
                    "cost_per_unit": 3.50,
                    "time_hours": 30,
                    "capacity_per_day": 1200,
                    "status": "active",
                    "route_type": "cross"
                },
                "Factory1→Warehouse2": {
                    "from": "Factory1",
                    "to": "Warehouse2",
                    "cost_per_unit": 7.00,
                    "time_hours": 54,
                    "capacity_per_day": 1000,
                    "status": "active",
                    "route_type": "cross"
                },
                "Factory2→Warehouse1": {
                    "from": "Factory2",
                    "to": "Warehouse1",
                    "cost_per_unit": 8.00,
                    "time_hours": 66,
                    "capacity_per_day": 800,
                    "status": "active",
                    "route_type": "cross"
                }
            }
        }

    def _get_all_paths(self, from_node: str, to_node: str) -> List[List[str]]:
        """Get all possible paths between two nodes using DFS."""
        paths = []
        stack = [(from_node, [from_node])]
        
        while stack:
            current, path = stack.pop()
            if current == to_node:
                paths.append(path)
                continue
            
            for edge_key, edge_data in self.network["edges"].items():
                if edge_data["from"] == current and edge_data["status"] == "active":
                    next_node = edge_data["to"]
                    if next_node not in path:  # Avoid cycles
                        stack.append((next_node, path + [next_node]))
        
        return paths

    def _get_path_cost(self, path: List[str], quantity: int) -> float:
        """Calculate total cost for a path."""
        total_cost = 0.0
        for i in range(len(path) - 1):
            edge_key = f"{path[i]}→{path[i+1]}"
            if edge_key in self.network["edges"]:
                edge = self.network["edges"][edge_key]
                total_cost += edge["cost_per_unit"] * quantity
        return total_cost

    def _get_path_time(self, path: List[str]) -> int:
        """Calculate total time for a path."""
        total_time = 0
        for i in range(len(path) - 1):
            edge_key = f"{path[i]}→{path[i+1]}"
            if edge_key in self.network["edges"]:
                edge = self.network["edges"][edge_key]
                total_time += edge["time_hours"]
        return total_time

    def _find_best_path(self, from_node: str, to_node: str, quantity: int, avoid_nodes: Set[str] = None, avoid_edges: Set[str] = None) -> Optional[Tuple[List[str], float, int]]:
        """Find the cheapest path avoiding disruptions."""
        if avoid_nodes is None:
            avoid_nodes = set()
        if avoid_edges is None:
            avoid_edges = set()
        
        all_paths = self._get_all_paths(from_node, to_node)
        valid_paths = []
        
        for path in all_paths:
            # Check if path uses any avoided nodes
            if any(node in avoid_nodes for node in path):
                continue
            
            # Check if path uses any avoided edges
            path_edges = [f"{path[i]}→{path[i+1]}" for i in range(len(path) - 1)]
            if any(edge in avoid_edges for edge in path_edges):
                continue
            
            cost = self._get_path_cost(path, quantity)
            time = self._get_path_time(path)
            valid_paths.append((path, cost, time))
        
        if not valid_paths:
            return None
        
        # Return cheapest path
        return min(valid_paths, key=lambda x: x[1])

    def _generate_orders(self) -> Dict[str, OrderInfo]:
        """Generate orders with dependencies and SLAs."""
        orders = {}
        
        if self.difficulty == "easy":
            # Simple: 2 orders, one affected by disruption
            order_configs = [
                ("ORD-001", "Supplier1", "Warehouse1", 500, 96, 10000, []),
                ("ORD-002", "Supplier1", "Store1", 300, 120, 15000, ["ORD-001"]),
            ]
        elif self.difficulty == "medium":
            # Medium: 4 orders, multiple affected, need rerouting
            order_configs = [
                ("ORD-001", "Supplier1", "Warehouse1", 800, 96, 16000, []),
                ("ORD-002", "Supplier1", "Store1", 600, 120, 30000, ["ORD-001"]),
                ("ORD-003", "Supplier2", "Store2", 400, 144, 20000, []),
                ("ORD-004", "Supplier1", "Store1", 300, 108, 15000, ["ORD-001", "ORD-002"]),
            ]
        else:  # hard
            # Hard: 6 orders with complex dependencies and cascade effects
            order_configs = [
                ("ORD-001", "Supplier1", "Warehouse1", 1000, 96, 20000, []),
                ("ORD-002", "Supplier1", "Store1", 800, 120, 60000, ["ORD-001"]),
                ("ORD-003", "Supplier2", "Store2", 600, 144, 30000, []),
                ("ORD-004", "Supplier1", "Store1", 500, 108, 25000, ["ORD-001", "ORD-002"]),
                ("ORD-005", "Supplier1", "Warehouse1", 400, 84, 20000, []),
                ("ORD-006", "Supplier2", "Store2", 300, 132, 18000, ["ORD-003"]),
            ]
        
        for order_id, from_node, to_node, qty, sla_hours, value, depends_on in order_configs:
            # Find best path
            path_info = self._find_best_path(from_node, to_node, qty)
            if path_info:
                path, cost, time = path_info
            else:
                path = [from_node, to_node]
                cost = 0.0
                time = 0
            
            orders[order_id] = OrderInfo(
                id=order_id,
                from_node=from_node,
                to_node=to_node,
                quantity=qty,
                status=OrderStatus.PENDING,
                original_deadline_hours=sla_hours,
                remaining_deadline_hours=sla_hours,
                current_path=path,
                value=value
            )
            # Store dependencies
            orders[order_id].depends_on = depends_on
            orders[order_id].original_cost = cost
        
        return orders

    def _generate_disruptions(self) -> List[DisruptionInfo]:
        """Generate disruptions with RANDOM placement."""
        disruptions = []
        
        if self.difficulty == "easy":
            # 1 random disruption
            candidates = [
                ("Factory1", DisruptionType.SHUTDOWN, 0.8, 48, ["ORD-001", "ORD-002", "ORD-004"]),
                ("Warehouse1", DisruptionType.CAPACITY, 0.6, 36, ["ORD-001", "ORD-002", "ORD-005"]),
            ]
            chosen = self.rng.choice(candidates)
            disruptions.append(DisruptionInfo(
                id="DIS-001",
                affected_node_or_edge=chosen[0],
                disruption_type=chosen[1],
                severity=chosen[2],
                detected=False,
                estimated_duration_hours=chosen[3],
                affected_orders=chosen[4]
            ))

        elif self.difficulty == "medium":
            # 2 disruptions
            disruptions.append(DisruptionInfo(
                id="DIS-001",
                affected_node_or_edge="Factory1",
                disruption_type=DisruptionType.CAPACITY,
                severity=0.6,
                detected=False,
                estimated_duration_hours=72,
                affected_orders=["ORD-001", "ORD-002", "ORD-004"]
            ))
            disruptions.append(DisruptionInfo(
                id="DIS-002",
                affected_node_or_edge="Warehouse1→Store1",
                disruption_type=DisruptionType.TRANSPORT,
                severity=0.5,
                detected=False,
                estimated_duration_hours=48,
                affected_orders=["ORD-002", "ORD-004"]
            ))

        else:  # hard
            # 3 disruptions with cascade potential
            disruptions.append(DisruptionInfo(
                id="DIS-001",
                affected_node_or_edge="Factory1",
                disruption_type=DisruptionType.SHUTDOWN,
                severity=0.9,
                detected=False,
                estimated_duration_hours=96,
                affected_orders=["ORD-001", "ORD-002", "ORD-004", "ORD-005"]
            ))
            disruptions.append(DisruptionInfo(
                id="DIS-002",
                affected_node_or_edge="Warehouse1→Store1",
                disruption_type=DisruptionType.TRANSPORT,
                severity=0.7,
                detected=False,
                estimated_duration_hours=60,
                affected_orders=["ORD-002", "ORD-004"]
            ))
            disruptions.append(DisruptionInfo(
                id="DIS-003",
                affected_node_or_edge="Supplier2",
                disruption_type=DisruptionType.DELAY,
                severity=0.5,
                detected=False,
                estimated_duration_hours=36,
                affected_orders=["ORD-003", "ORD-006"]
            ))
        
        return disruptions

    def _calculate_path_cost_for_all_orders(self) -> float:
        """Calculate total cost for all orders on their current paths."""
        total = 0.0
        for order in self.orders.values():
            order_cost = self._get_path_cost(order.current_path, order.quantity)
            total += order_cost
            order.original_cost = order_cost
        return total

    def _get_disrupted_nodes_and_edges(self) -> Tuple[Set[str], Set[str]]:
        """Get all disrupted nodes and edges."""
        disrupted_nodes = set()
        disrupted_edges = set()
        
        for disruption in self.disruptions:
            if disruption.affected_node_or_edge in self.network["nodes"]:
                disrupted_nodes.add(disruption.affected_node_or_edge)
            elif disruption.affected_node_or_edge in self.network["edges"]:
                disrupted_edges.add(disruption.affected_node_or_edge)
        
        return disrupted_nodes, disrupted_edges

    def reset(self) -> SupplyChainObservation:
        """Reset environment to initial state."""
        self.current_step = 0
        self.actions_taken = []
        self.notification_log = []
        self.discovered_disruptions = set()
        self.current_total_cost = self.original_total_cost
        self.reroute_costs = {}
        self.sla_breaches = []
        self.orders_delivered_on_time = 0
        self.orders_delivered_late = 0
        self.cascade_affected_orders = set()
        self.cascade_mitigated = set()
        
        # Reset orders
        for order in self.orders.values():
            order.status = OrderStatus.PENDING
            order.remaining_deadline_hours = order.original_deadline_hours
        
        # Reset disruptions to undetected
        for disruption in self.disruptions:
            disruption.detected = False
        
        return self._get_observation()

    def step(self, action: SupplyChainAction) -> Tuple[SupplyChainObservation, float, bool, Dict]:
        """Execute an action and return next state, reward, done, info."""
        self.current_step += 1
        self.actions_taken.append(action)
        
        # Process action
        self._process_action(action)
        
        # Advance time simulation
        self._advance_time()
        
        # Check for cascade effects
        self._check_cascade_effects()
        
        # Check if episode is done
        done = self._is_done()
        
        # Get current observation
        observation = self._get_observation()
        
        # Calculate incremental reward
        reward = self._calculate_incremental_reward()
        
        info = {
            "step": self.current_step,
            "actions_taken": len(self.actions_taken),
            "task_id": self.task_id,
            "difficulty": self.difficulty,
            "disruptions_found": len(self.discovered_disruptions),
            "total_disruptions": len(self.disruptions),
            "sla_breaches": len(self.sla_breaches),
            "cost_increase_pct": self._get_cost_increase_percentage()
        }
        
        return observation, reward, done, info

    def _process_action(self, action: SupplyChainAction) -> None:
        """Process an action with real effects."""
        disrupted_nodes, disrupted_edges = self._get_disrupted_nodes_and_edges()
        
        if action.action_type == ActionType.CHECK_NODE and action.node_id:
            # Check if node is disrupted
            if action.node_id in disrupted_nodes:
                # Agent discovered a disruption!
                for disruption in self.disruptions:
                    if disruption.affected_node_or_edge == action.node_id and not disruption.detected:
                        disruption.detected = True
                        self.discovered_disruptions.add(disruption.id)
                        break
        
        elif action.action_type == ActionType.CHECK_EDGE and action.edge_id:
            # Check if edge is disrupted
            if action.edge_id in disrupted_edges:
                for disruption in self.disruptions:
                    if disruption.affected_node_or_edge == action.edge_id and not disruption.detected:
                        disruption.detected = True
                        self.discovered_disruptions.add(disruption.id)
                        break
        
        elif action.action_type == ActionType.REPORT_DISRUPTION:
            # Agent reports a disruption they found
            for disruption in self.disruptions:
                if disruption.affected_node_or_edge == action.node_id and disruption.detected:
                    # Already detected, just confirming
                    pass
        
        elif action.action_type == ActionType.REROUTE_ORDER and action.order_id and action.new_path:
            if action.order_id in self.orders:
                order = self.orders[action.order_id]
                
                # Validate new path
                old_path = order.current_path
                old_cost = self._get_path_cost(old_path, order.quantity)
                new_cost = self._get_path_cost(action.new_path, order.quantity)
                new_time = self._get_path_time(action.new_path)
                
                # Check if new path avoids disruptions
                path_valid = True
                for node in action.new_path:
                    if node in disrupted_nodes:
                        path_valid = False
                        break
                
                for i in range(len(action.new_path) - 1):
                    edge_key = f"{action.new_path[i]}→{action.new_path[i+1]}"
                    if edge_key in disrupted_edges:
                        path_valid = False
                        break
                
                if path_valid:
                    # Apply reroute
                    order.current_path = action.new_path
                    order.status = OrderStatus.REROUTED
                    
                    # Update costs
                    additional_cost = new_cost - old_cost
                    self.reroute_costs[action.order_id] = additional_cost
                    self.current_total_cost = self.current_total_cost - old_cost + new_cost
                    
                    # Update deadline based on new path time
                    order.remaining_deadline_hours = max(order.remaining_deadline_hours, new_time)
                else:
                    # Invalid reroute - path still disrupted
                    pass
        
        elif action.action_type == ActionType.NOTIFY_STAKEHOLDER:
            self.notification_log.append({
                "stakeholder": action.stakeholder_type,
                "message": action.message,
                "step": self.current_step
            })
        
        elif action.action_type == ActionType.PREDICT_DELAY:
            # Agent predicts delay impact
            if action.order_id and action.order_id in self.orders:
                order = self.orders[action.order_id]
                # Store prediction for cascade scoring
                if not hasattr(self, 'predictions'):
                    self.predictions = {}
                self.predictions[action.order_id] = {
                    'predicted_delay': action.predicted_delay_hours,
                    'step': self.current_step
                }

    def _advance_time(self):
        """Advance simulation time with realistic progression."""
        for order in self.orders.values():
            if order.status in [OrderStatus.PENDING, OrderStatus.IN_TRANSIT, OrderStatus.REROUTED]:
                # Calculate time passed (each step = ~4 hours of progress)
                time_per_step = 4
                order.remaining_deadline_hours -= time_per_step
                
                # Check if order is affected by undiscovered disruptions
                disrupted_nodes, disrupted_edges = self._get_disrupted_nodes_and_edges()
                order_affected = False
                
                for disruption in self.disruptions:
                    if disruption.affected_node_or_edge in order.current_path:
                        order_affected = True
                        # Add delay penalty if disruption not mitigated
                        if not disruption.detected:
                            order.remaining_deadline_hours -= int(disruption.severity * 2)
                        break
                
                # Check SLA breach
                if order.remaining_deadline_hours <= 0 and order.status not in [OrderStatus.DELAYED, OrderStatus.CANCELLED]:
                    order.status = OrderStatus.DELAYED
                    if order.id not in self.sla_breaches:
                        self.sla_breaches.append(order.id)
                        self.orders_delivered_late += 1

    def _check_cascade_effects(self):
        """Check for cascade effects from disruptions."""
        for order in self.orders.values():
            if not hasattr(order, 'depends_on'):
                continue
            
            # Check if any dependency is delayed
            for dep_id in order.depends_on:
                if dep_id in self.orders:
                    dep_order = self.orders[dep_id]
                    if dep_order.status == OrderStatus.DELAYED:
                        self.cascade_affected_orders.add(order.id)
                        
                        # Cascade delay
                        if order.status not in [OrderStatus.DELAYED, OrderStatus.CANCELLED]:
                            order.remaining_deadline_hours -= 8  # Additional cascade delay
                        
                        if order.remaining_deadline_hours <= 0 and order.status not in [OrderStatus.DELAYED, OrderStatus.CANCELLED]:
                            order.status = OrderStatus.DELAYED
                            if order.id not in self.sla_breaches:
                                self.sla_breaches.append(order.id)
                                self.orders_delivered_late += 1

    def _is_done(self) -> bool:
        """Check if episode should end."""
        # Max steps reached
        if self.current_step >= self.max_steps:
            return True
        
        # All orders resolved (delivered or breached)
        all_resolved = all(
            o.status in [OrderStatus.DELAYED, OrderStatus.CANCELLED]
            for o in self.orders.values()
        )
        if all_resolved:
            return True
        
        # All disruptions discovered AND all orders rerouted (for easy task)
        if self.difficulty == "easy":
            all_discovered = all(d.detected for d in self.disruptions)
            if all_discovered and self.current_step > 10:
                return True
        
        return False

    def _get_observation(self) -> SupplyChainObservation:
        """Build current observation."""
        disrupted_nodes, disrupted_edges = self._get_disrupted_nodes_and_edges()
        
        nodes = {}
        for node_id, node_data in self.network["nodes"].items():
            is_disrupted = node_id in disrupted_nodes
            is_discovered = any(
                d.affected_node_or_edge == node_id and d.detected
                for d in self.disruptions
            )
            
            nodes[node_id] = NodeInfo(
                id=node_id,
                name=node_data["name"],
                type=node_data["type"],
                status="disrupted" if (is_disrupted and is_discovered) else node_data["status"],
                inventory=node_data["inventory"],
                capacity=node_data["capacity"],
                current_orders=len([o for o in self.orders.values() if node_id in o.current_path]),
                disruption_type=next((d.disruption_type for d in self.disruptions if d.affected_node_or_edge == node_id and d.detected), None),
                disruption_severity=next((d.severity for d in self.disruptions if d.affected_node_or_edge == node_id and d.detected), None)
            )
        
        edges = {}
        for edge_id, edge_data in self.network["edges"].items():
            is_disrupted = edge_id in disrupted_edges
            is_discovered = any(
                d.affected_node_or_edge == edge_id and d.detected
                for d in self.disruptions
            )
            
            edges[edge_id] = EdgeInfo(
                id=edge_id,
                from_node=edge_data["from"],
                to_node=edge_data["to"],
                cost=edge_data["cost_per_unit"],
                time_hours=edge_data["time_hours"],
                status="disrupted" if (is_disrupted and is_discovered) else edge_data["status"],
                current_orders=0,
                capacity_per_day=edge_data["capacity_per_day"]
            )
        
        cost_increase = self._get_cost_increase_percentage()
        
        return SupplyChainObservation(
            task_id=self.task_id,
            difficulty=self.difficulty,
            time_step=self.current_step,
            time_remaining_hours=self.max_steps - self.current_step,
            total_nodes=len(self.network["nodes"]),
            total_edges=len(self.network["edges"]),
            active_orders=len([o for o in self.orders.values() if o.status not in [OrderStatus.DELAYED, OrderStatus.CANCELLED]]),
            disrupted_nodes=[d.affected_node_or_edge for d in self.disruptions if d.detected],
            disrupted_edges=[d.affected_node_or_edge for d in self.disruptions if d.detected and d.affected_node_or_edge in self.network["edges"]],
            nodes=nodes,
            edges=edges,
            orders=self.orders,
            known_disruptions=[d for d in self.disruptions if d.detected],
            current_reward=self._calculate_cumulative_reward(),
            orders_delivered_on_time=self.orders_delivered_on_time,
            orders_delayed=self.orders_delivered_late,
            cost_increase_percentage=cost_increase,
            notifications_sent=len(self.notification_log)
        )

    def _get_cost_increase_percentage(self) -> float:
        """Calculate cost increase percentage."""
        if self.original_total_cost > 0:
            return ((self.current_total_cost - self.original_total_cost) / self.original_total_cost) * 100
        return 0.0

    def _calculate_incremental_reward(self) -> float:
        """Calculate reward for THIS step only (not cumulative)."""
        reward = 0.0
        
        # Reward for discovering disruptions
        if self.actions_taken:
            last_action = self.actions_taken[-1]
            
            if last_action.action_type == ActionType.CHECK_NODE and last_action.node_id:
                disrupted_nodes, _ = self._get_disrupted_nodes_and_edges()
                if last_action.node_id in disrupted_nodes:
                    reward += 0.3  # Found a disruption!
            
            elif last_action.action_type == ActionType.CHECK_EDGE and last_action.edge_id:
                _, disrupted_edges = self._get_disrupted_nodes_and_edges()
                if last_action.edge_id in disrupted_edges:
                    reward += 0.3  # Found a disruption!
            
            elif last_action.action_type == ActionType.REROUTE_ORDER and last_action.order_id:
                if last_action.order_id in self.orders:
                    order = self.orders[last_action.order_id]
                    if order.status == OrderStatus.REROUTED:
                        # Reward for successful reroute, penalize cost increase
                        old_cost = order.original_cost
                        new_cost = self._get_path_cost(order.current_path, order.quantity)
                        cost_increase = (new_cost - old_cost) / max(old_cost, 1)
                        
                        # Base reward for rerouting
                        reward += 0.2
                        # Penalize expensive reroutes
                        reward -= cost_increase * 0.1
            
            elif last_action.action_type == ActionType.NOTIFY_STAKEHOLDER:
                reward += 0.05  # Small reward for communication
        
        return reward

    def _calculate_cumulative_reward(self) -> float:
        """Calculate total reward using the grader."""
        state = SupplyChainState(
            task_id=self.task_id,
            difficulty=self.difficulty,
            network=self.network,
            orders=self.orders,
            disruptions=self.disruptions,
            time_step=self.current_step,
            max_steps=self.max_steps,
            reward_accumulated=0.0,
            actions_taken=self.actions_taken,
            notification_log=self.notification_log,
            simulation_active=True,
            original_total_cost=self.original_total_cost,
            current_total_cost=self.current_total_cost,
            orders_completed=self.orders_delivered_on_time,
            orders_failed=self.orders_delivered_late,
            sla_compliance=self._get_sla_compliance()
        )
        
        return self.grader.grade(state, self.actions_taken)

    def _get_sla_compliance(self) -> float:
        """Calculate SLA compliance rate."""
        total_orders = len(self.orders)
        if total_orders == 0:
            return 1.0
        
        compliant = total_orders - len(self.sla_breaches)
        return compliant / total_orders

    def state(self) -> SupplyChainState:
        """Return current internal state."""
        return SupplyChainState(
            task_id=self.task_id,
            difficulty=self.difficulty,
            network=self.network,
            orders=self.orders,
            disruptions=self.disruptions,
            time_step=self.current_step,
            max_steps=self.max_steps,
            reward_accumulated=self._calculate_cumulative_reward(),
            actions_taken=self.actions_taken,
            notification_log=self.notification_log,
            simulation_active=True,
            original_total_cost=self.original_total_cost,
            current_total_cost=self.current_total_cost,
            orders_completed=self.orders_delivered_on_time,
            orders_failed=self.orders_delivered_late,
            sla_compliance=self._get_sla_compliance()
        )


# Export the class
__all__ = ['SupplyChainEnvironment']
