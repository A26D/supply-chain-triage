"""Mock inference script - no API key needed for testing."""

import os
import json
import time
import requests
from datetime import datetime
from typing import Dict, Any, List
import random

API_BASE_URL = "http://localhost:8002"

TASKS = [
    {"id": "disruption_detection", "difficulty": "easy"},
    {"id": "order_rerouting", "difficulty": "medium"},
    {"id": "cascade_impact", "difficulty": "hard"}
]

class MockAgent:
    def get_action(self, observation: Dict[str, Any]) -> Dict[str, Any]:
        time_step = observation.get('time_step', 0)
        
        if time_step < 5:
            nodes = list(observation.get('nodes', {}).keys())
            if nodes:
                return {"action_type": "check_node", "node_id": random.choice(nodes)}
        
        if 5 <= time_step < 10:
            return {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "shutdown"}
        
        orders = list(observation.get('orders', {}).keys())
        if orders:
            return {"action_type": "reroute_order", "order_id": orders[0], "new_path": ["supplier_a", "manufacturer_1", "warehouse_chi"]}
        
        return {"action_type": "check_node", "node_id": "manufacturer_1"}

def run_environment(task_id: str, difficulty: str, agent: MockAgent):
    base_url = API_BASE_URL.rstrip('/')
    
    reset_response = requests.post(f"{base_url}/reset", json={"task_id": task_id, "difficulty": difficulty, "seed": 42})
    if reset_response.status_code != 200:
        return {"error": "Reset failed", "score": 0.0}
    
    reset_data = reset_response.json()
    env_id = reset_data["env_id"]
    observation = reset_data["observation"]
    
    done = False
    steps = 0
    max_steps = 30
    
    print(f"\n[START] Task: {task_id} ({difficulty})")
    
    while not done and steps < max_steps:
        steps += 1
        action = agent.get_action(observation)

        step_response = requests.post(f"{base_url}/step", json={"env_id": env_id, "action": action})
        if step_response.status_code != 200:
            break

        step_data = step_response.json()
        observation = step_data["observation"]
        reward = step_data["reward"]
        done = step_data["done"]
        final_reward = reward  # Track the actual reward

        print(f"[STEP] step={steps}, reward={reward:.3f}, done={done}")
        time.sleep(0.1)

    requests.delete(f"{base_url}/env/{env_id}")
    final_score = final_reward if 'final_reward' in locals() else observation.get('current_reward', 0.0)
    print(f"[END] final_score={final_score:.3f}, steps={steps}")
    
    return {"task_id": task_id, "difficulty": difficulty, "score": final_score, "steps": steps}

def main():
    print("=" * 60)
    print("Supply Chain Triage - Mock Agent Evaluation")
    print("=" * 60)
    print(f"API URL: {API_BASE_URL}")
    
    try:
        requests.get(f"{API_BASE_URL}/", timeout=5)
        print("✓ Server is running")
    except:
        print("ERROR: Server not running. Start with: python server.py")
        return
    
    agent = MockAgent()
    results = []
    for task in TASKS:
        results.append(run_environment(task["id"], task["difficulty"], agent))
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    total_score = 0.0
    for r in results:
        total_score += r["score"]
        print(f"{r['difficulty'].upper()}: {r['task_id']} - Score: {r['score']:.3f}")
    
    print(f"\nAVERAGE SCORE: {total_score/len(results):.3f} / 1.0")

if __name__ == "__main__":
    main()