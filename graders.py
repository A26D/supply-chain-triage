"""Task-specific graders for Supply Chain Triage with REAL cost + SLA scoring."""

from typing import Dict, List, Tuple, Any
from models import SupplyChainState, SupplyChainAction, ActionType, OrderStatus


class TaskGrader:
    """Base grader class."""

    def __init__(self, task_id: str, difficulty: str):
        self.task_id = task_id
        self.difficulty = difficulty

    def grade(self, state: SupplyChainState, actions: List[SupplyChainAction]) -> float:
        """Return score between 0.0 and 1.0."""
        raise NotImplementedError


class EasyTaskGrader(TaskGrader):
    """Task 1: Identify the disrupted node in the graph.
    
    Scoring:
    - 60%: Disruption detection accuracy
    - 20%: Speed of detection
    - 20%: Efficiency (fewer wasted checks)
    """

    def __init__(self):
        super().__init__("disruption_detection", "easy")

    def grade(self, state: SupplyChainState, actions: List[SupplyChainAction]) -> float:
        if not state.disruptions:
            return 1.0  # No disruptions to find
        
        # Detection accuracy (60%)
        disruptions_found = sum(1 for d in state.disruptions if d.detected)
        detection_score = disruptions_found / len(state.disruptions)
        
        # Speed bonus (20%)
        first_detection_step = None
        for i, action in enumerate(actions):
            if action.action_type in [ActionType.CHECK_NODE, ActionType.CHECK_EDGE]:
                # Check if this action found something
                for d in state.disruptions:
                    if d.affected_node_or_edge in [action.node_id, action.edge_id] and d.detected:
                        first_detection_step = i + 1
                        break
                if first_detection_step:
                    break
        
        speed_score = 0.0
        if first_detection_step:
            # Faster is better: 5 steps = 1.0, 15 steps = 0.5, 30 steps = 0.0
            speed_score = max(0.0, 1.0 - (first_detection_step / state.max_steps))
        
        # Efficiency (20%)
        check_actions = [a for a in actions if a.action_type in [ActionType.CHECK_NODE, ActionType.CHECK_EDGE]]
        unique_checks = len(set([a.node_id or a.edge_id for a in check_actions if a.node_id or a.edge_id]))
        
        efficiency_score = 0.0
        if disruptions_found > 0:
            # Fewer checks to find disruption = better
            efficiency_score = min(1.0, disruptions_found / max(1, unique_checks))
        
        # Weighted final score
        final_score = (detection_score * 0.6) + (speed_score * 0.2) + (efficiency_score * 0.2)
        
        return min(1.0, max(0.0, final_score))


class MediumTaskGrader(TaskGrader):
    """Task 2: Re-route orders with minimum cost delta.
    
    Scoring:
    - 40%: SLA compliance (orders delivered on time)
    - 35%: Cost efficiency (minimize cost increase)
    - 15%: All disruptions detected
    - 10%: Stakeholder communication
    """

    def __init__(self):
        super().__init__("order_rerouting", "medium")

    def grade(self, state: SupplyChainState, actions: List[SupplyChainAction]) -> float:
        # SLA compliance (40%)
        sla_score = state.sla_compliance
        
        # Cost efficiency (35%)
        if state.original_total_cost > 0:
            cost_increase = (state.current_total_cost - state.original_total_cost) / state.original_total_cost
            # 0% increase = 1.0, 50% increase = 0.0
            cost_score = max(0.0, 1.0 - (cost_increase * 2))
        else:
            cost_score = 1.0
        
        # Disruption detection (15%)
        if state.disruptions:
            disruptions_found = sum(1 for d in state.disruptions if d.detected)
            detection_score = disruptions_found / len(state.disruptions)
        else:
            detection_score = 1.0
        
        # Communication (10%)
        notifications = [a for a in actions if a.action_type == ActionType.NOTIFY_STAKEHOLDER]
        unique_stakeholders = len(set([n.stakeholder_type for n in notifications if n.stakeholder_type]))
        comm_score = min(1.0, unique_stakeholders / 3.0)  # 3 stakeholder types = perfect
        
        # Weighted final score
        final_score = (sla_score * 0.4) + (cost_score * 0.35) + (detection_score * 0.15) + (comm_score * 0.1)
        
        return min(1.0, max(0.0, final_score))


class HardTaskGrader(TaskGrader):
    """Task 3: Cascade impact across dependent orders.
    
    Scoring:
    - 35%: SLA compliance (minimize breaches including cascades)
    - 25%: Cost efficiency
    - 20%: Cascade mitigation (saved dependent orders)
    - 10%: Prediction accuracy
    - 10%: Communication coverage
    """

    def __init__(self):
        super().__init__("cascade_impact", "hard")

    def grade(self, state: SupplyChainState, actions: List[SupplyChainAction]) -> float:
        # SLA compliance (35%)
        sla_score = state.sla_compliance
        
        # Cost efficiency (25%)
        if state.original_total_cost > 0:
            cost_increase = (state.current_total_cost - state.original_total_cost) / state.original_total_cost
            cost_score = max(0.0, 1.0 - (cost_increase * 2))
        else:
            cost_score = 1.0
        
        # Cascade mitigation (20%)
        cascade_affected = state.orders.get('cascade_affected_orders', set()) if hasattr(state, 'orders') else set()
        cascade_mitigated = state.orders.get('cascade_mitigated', set()) if hasattr(state, 'orders') else set()
        
        if cascade_affected:
            cascade_score = len(cascade_mitigated) / len(cascade_affected)
        else:
            cascade_score = 1.0
        
        # Prediction accuracy (10%)
        predictions = [a for a in actions if a.action_type == ActionType.PREDICT_DELAY]
        if state.disruptions and predictions:
            # Reward for predicting delays in affected orders
            prediction_score = min(1.0, len(predictions) / len(state.disruptions))
        else:
            prediction_score = 0.0
        
        # Communication coverage (10%)
        notifications = [a for a in actions if a.action_type == ActionType.NOTIFY_STAKEHOLDER]
        unique_stakeholders = len(set([n.stakeholder_type for n in notifications if n.stakeholder_type]))
        comm_score = min(1.0, unique_stakeholders / 4.0)
        
        # Weighted final score
        final_score = (sla_score * 0.35) + (cost_score * 0.25) + (cascade_score * 0.2) + (prediction_score * 0.1) + (comm_score * 0.1)
        
        return min(1.0, max(0.0, final_score))


def get_grader(task_id: str, difficulty: str) -> TaskGrader:
    """Factory function to get the appropriate grader."""
    if difficulty == "easy":
        return EasyTaskGrader()
    elif difficulty == "medium":
        return MediumTaskGrader()
    elif difficulty == "hard":
        return HardTaskGrader()
    else:
        raise ValueError(f"Unknown difficulty: {difficulty}")
