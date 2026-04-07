"""Multi-Agent Competition Manager for Supply Chain Triage."""

import requests
import json
import time
import threading
from typing import Dict, List, Any
from datetime import datetime
import random

API_BASE_URL = "http://localhost:8002"


class SupplyChainAgent:
    """Base class for AI agents."""
    
    def __init__(self, name: str, team: str = None):
        self.name = name
        self.team = team
        self.agent_id = None
        self.scores = []
    
    def register(self):
        """Register with the competition server."""
        response = requests.post(
            f"{API_BASE_URL}/agent/register",
            json={"agent_name": self.name, "team": self.team}
        )
        if response.status_code == 200:
            self.agent_id = response.json()["agent_id"]
            print(f"✅ {self.name} registered! ID: {self.agent_id}")
            return True
        else:
            print(f"❌ Failed to register {self.name}")
            return False
    
    def decide_action(self, observation: Dict) -> Dict:
        """Override this method for custom agent behavior."""
        # Default: random actions
        actions = [
            {"action_type": "check_node", "node_id": "manufacturer_1"},
            {"action_type": "check_node", "node_id": "supplier_a"},
            {"action_type": "check_edge", "edge_id": "manufacturer_1→warehouse_chi"},
            {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "shutdown"},
            {"action_type": "reroute_order", "order_id": "ORD-002", "new_path": ["supplier_a", "warehouse_chi"]},
        ]
        return random.choice(actions)
    
    def run_task(self, task_id: str, difficulty: str) -> float:
        """Run a single task and return score."""
        # Reset environment
        resp = requests.post(
            f"{API_BASE_URL}/reset",
            json={"task_id": task_id, "difficulty": difficulty, "seed": 42}
        )
        
        if resp.status_code != 200:
            return 0.0
        
        data = resp.json()
        env_id = data["env_id"]
        observation = data["observation"]
        
        done = False
        steps = 0
        max_steps = 50
        
        while not done and steps < max_steps:
            steps += 1
            action = self.decide_action(observation)

            step_resp = requests.post(
                f"{API_BASE_URL}/step",
                json={"env_id": env_id, "action": action}
            )

            if step_resp.status_code != 200:
                break

            step_data = step_resp.json()
            observation = step_data["observation"]
            done = step_data["done"]
            final_reward = step_data["reward"]  # Track the actual reward from step response

        # Clean up
        requests.delete(f"{API_BASE_URL}/env/{env_id}")

        final_score = final_reward if 'final_reward' in locals() else observation.get("current_reward", 0.0)
        
        # Submit score
        requests.post(
            f"{API_BASE_URL}/competition/submit/{self.agent_id}",
            json={"task_id": task_id, "difficulty": difficulty, "score": final_score, "steps": steps}
        )
        
        return final_score
    
    def compete(self):
        """Run all tasks and compete."""
        print(f"\n🏆 {self.name} is competing!")
        
        tasks = [
            ("disruption_detection", "easy"),
            ("order_rerouting", "medium"),
            ("cascade_impact", "hard"),
        ]
        
        total_score = 0
        for task_id, difficulty in tasks:
            score = self.run_task(task_id, difficulty)
            total_score += score
            print(f"  {difficulty}: {score:.3f}")
        
        avg_score = total_score / len(tasks)
        print(f"  TOTAL: {avg_score:.3f}")
        return avg_score


class GreedyAgent(SupplyChainAgent):
    """Agent that always checks manufacturer_1 first."""
    
    def decide_action(self, observation: Dict) -> Dict:
        if observation.get("time_step", 0) < 3:
            return {"action_type": "check_node", "node_id": "manufacturer_1"}
        elif observation.get("time_step", 0) == 3:
            return {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "shutdown"}
        else:
            return {"action_type": "reroute_order", "order_id": "ORD-002", "new_path": ["supplier_a", "manufacturer_1", "warehouse_chi"]}


class ExplorerAgent(SupplyChainAgent):
    """Agent that checks all nodes before reporting."""
    
    def decide_action(self, observation: Dict) -> Dict:
        nodes = list(observation.get("nodes", {}).keys())
        time_step = observation.get("time_step", 0)
        
        if time_step < len(nodes):
            return {"action_type": "check_node", "node_id": nodes[time_step % len(nodes)]}
        elif time_step == len(nodes):
            return {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "shutdown"}
        else:
            return {"action_type": "reroute_order", "order_id": "ORD-002", "new_path": ["supplier_a", "warehouse_chi"]}


class CautiousAgent(SupplyChainAgent):
    """Agent that notifies stakeholders and checks edges."""
    
    def decide_action(self, observation: Dict) -> Dict:
        time_step = observation.get("time_step", 0)
        
        if time_step == 0:
            return {"action_type": "notify_stakeholder", "stakeholder_type": "supplier_manager", "message": "Starting investigation"}
        elif time_step < 3:
            return {"action_type": "check_edge", "edge_id": "manufacturer_1→warehouse_chi"}
        elif time_step == 3:
            return {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "capacity"}
        else:
            return {"action_type": "reroute_order", "order_id": "ORD-002", "new_path": ["supplier_a", "warehouse_chi"]}


def run_competition():
    """Run a full competition with multiple agents."""
    print("=" * 60)
    print("🤖 SUPPLY CHAIN MULTI-AGENT COMPETITION")
    print("=" * 60)
    
    # Register agents
    agents = [
        GreedyAgent("Greedy Gus", "Team Alpha"),
        ExplorerAgent("Explorer Emma", "Team Beta"),
        CautiousAgent("Cautious Carl", "Team Alpha"),
        SupplyChainAgent("Random Randy", "Team Gamma"),
    ]
    
    for agent in agents:
        if not agent.register():
            print(f"Failed to register {agent.name}")
            return
    
    # Start competition
    resp = requests.post(f"{API_BASE_URL}/competition/start")
    print(f"\n🚀 Competition started! {resp.json()}")
    
    # Run all agents
    results = []
    for agent in agents:
        score = agent.compete()
        results.append((agent.name, score))
        time.sleep(1)  # Space out requests
    
    # Get final leaderboard
    print("\n" + "=" * 60)
    print("📊 FINAL LEADERBOARD")
    print("=" * 60)
    
    leaderboard_resp = requests.get(f"{API_BASE_URL}/leaderboard")
    leaderboard = leaderboard_resp.json()
    
    for entry in leaderboard["leaderboard"][:5]:
        print(f"  #{entry['rank']}: {entry['agent_name']} ({entry.get('team', 'No Team')})")
        print(f"     Total: {entry['total_score']:.3f}")
        print(f"     Easy: {entry['easy_avg']:.3f} | Medium: {entry['medium_avg']:.3f} | Hard: {entry['hard_avg']:.3f}")
    
    # Announce winner
    if leaderboard["leaderboard"]:
        winner = leaderboard["leaderboard"][0]
        print(f"\n🏆 WINNER: {winner['agent_name']} with {winner['total_score']:.3f} points!")


if __name__ == "__main__":
    run_competition()