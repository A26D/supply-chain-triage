"""Type-safe models for Supply Chain Triage environment."""

from enum import Enum
from typing import List, Dict, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field


# ============ Enums ============

class NodeType(str, Enum):
    SUPPLIER = "supplier"
    WAREHOUSE = "warehouse"
    MANUFACTURER = "manufacturer"
    RETAILER = "retailer"
    DISTRIBUTOR = "distributor"


class DisruptionType(str, Enum):
    SHUTDOWN = "shutdown"
    DELAY = "delay"
    QUALITY = "quality"
    CAPACITY = "capacity"
    LABOR = "labor"
    TRANSPORT = "transport"


class OrderStatus(str, Enum):
    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    DELAYED = "delayed"
    CANCELLED = "cancelled"
    REROUTED = "rerouted"


class StakeholderType(str, Enum):
    SUPPLIER_MANAGER = "supplier_manager"
    LOGISTICS_COORDINATOR = "logistics_coordinator"
    CUSTOMER_SERVICE = "customer_service"
    EXECUTIVE = "executive"
    WAREHOUSE_MANAGER = "warehouse_manager"


class ActionType(str, Enum):
    CHECK_NODE = "check_node"
    CHECK_EDGE = "check_edge"
    REPORT_DISRUPTION = "report_disruption"
    REROUTE_ORDER = "reroute_order"
    NOTIFY_STAKEHOLDER = "notify_stakeholder"
    PREDICT_DELAY = "predict_delay"
    ESCALATE = "escalate"
    PRIORITIZE_ORDER = "prioritize_order"
    ACCEPT_DELAY = "accept_delay"
    REBALANCE_INVENTORY = "rebalance_inventory"


# ============ Action Model ============

class SupplyChainAction(BaseModel):
    action_type: ActionType = Field(..., description="Type of action to perform")
    node_id: Optional[str] = Field(None, description="Node identifier")
    edge_id: Optional[str] = Field(None, description="Edge identifier")
    disruption_type: Optional[DisruptionType] = Field(None)
    disruption_severity: Optional[float] = Field(None, ge=0.0, le=1.0)
    order_id: Optional[str] = Field(None)
    new_path: Optional[List[str]] = Field(None, description="List of node IDs for new route")
    predicted_delay_hours: Optional[int] = Field(None, ge=0, le=168)
    priority_level: Optional[int] = Field(None, ge=1, le=5)
    inventory_amount: Optional[int] = Field(None, ge=0)
    stakeholder_type: Optional[StakeholderType] = Field(None)
    message: Optional[str] = Field(None, max_length=500)


# ============ Observation Models ============

class NodeInfo(BaseModel):
    id: str
    name: str
    type: NodeType
    status: str
    inventory: int
    capacity: int
    current_orders: int
    disruption_type: Optional[DisruptionType] = None
    disruption_severity: Optional[float] = None


class EdgeInfo(BaseModel):
    id: str
    from_node: str
    to_node: str
    cost: float
    time_hours: int
    status: str
    current_orders: int
    capacity_per_day: int


class OrderInfo(BaseModel):
    id: str
    from_node: str
    to_node: str
    quantity: int
    status: OrderStatus
    original_deadline_hours: int
    remaining_deadline_hours: int
    current_path: List[str]
    value: float
    original_cost: float = 0.0
    depends_on: List[str] = []
    
    class Config:
        use_enum_values = True


class DisruptionInfo(BaseModel):
    id: str
    affected_node_or_edge: str
    disruption_type: DisruptionType
    severity: float
    detected: bool
    estimated_duration_hours: int
    affected_orders: List[str]


class SupplyChainObservation(BaseModel):
    task_id: str
    difficulty: str
    time_step: int
    time_remaining_hours: int
    total_nodes: int
    total_edges: int
    active_orders: int
    disrupted_nodes: List[str]
    disrupted_edges: List[str]
    nodes: Dict[str, NodeInfo] = Field(default_factory=dict)
    edges: Dict[str, EdgeInfo] = Field(default_factory=dict)
    orders: Dict[str, OrderInfo] = Field(default_factory=dict)
    known_disruptions: List[DisruptionInfo] = Field(default_factory=list)
    current_reward: float
    orders_delivered_on_time: int
    orders_delayed: int
    cost_increase_percentage: float
    notifications_sent: int


# ============ State Model ============

class SupplyChainState(BaseModel):
    task_id: str
    difficulty: str
    network: Dict[str, Any]
    orders: Dict[str, OrderInfo]
    disruptions: List[DisruptionInfo]
    time_step: int
    max_steps: int = 100
    reward_accumulated: float
    actions_taken: List[SupplyChainAction]
    notification_log: List[Dict[str, Any]]
    simulation_active: bool
    original_total_cost: float
    current_total_cost: float
    orders_completed: int
    orders_failed: int
    sla_compliance: float


# ============ MULTI-AGENT MODELS ============

class AgentInfo(BaseModel):
    """Information about an AI agent."""
    agent_id: str
    agent_name: str
    team: Optional[str] = None
    strategy: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


class AgentScore(BaseModel):
    """Score for an agent on a task."""
    agent_id: str
    task_id: str
    difficulty: str
    score: float
    steps_taken: int
    reward_details: Optional[Dict[str, float]] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class LeaderboardEntry(BaseModel):
    """Entry in the leaderboard."""
    rank: int
    agent_id: str
    agent_name: str
    team: Optional[str]
    total_score: float
    easy_score: float
    medium_score: float
    hard_score: float
    attempts: int
    medal: Optional[str] = None