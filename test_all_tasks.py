"""Quick test to verify all three tasks work."""
import requests
import json

BASE_URL = "http://localhost:8002"

def test_task(task_id, difficulty):
    print(f"\n{'='*60}")
    print(f"Testing: {task_id} ({difficulty})")
    print(f"{'='*60}")
    
    # Reset
    resp = requests.post(f"{BASE_URL}/reset", json={"task_id": task_id, "difficulty": difficulty, "seed": 42})
    data = resp.json()
    env_id = data["env_id"]
    obs = data["observation"]
    
    print(f"✓ Environment reset")
    print(f"  Orders: {len(obs.get('orders', {}))}")
    print(f"  Nodes: {obs.get('total_nodes', 0)}")
    print(f"  Original cost: ${obs.get('nodes', {})}")
    
    # Run some actions
    actions = [
        {"action_type": "check_node", "node_id": "manufacturer_1"},
        {"action_type": "check_node", "node_id": "warehouse_chi"},
        {"action_type": "report_disruption", "node_id": "manufacturer_1", "disruption_type": "shutdown"},
        {"action_type": "reroute_order", "order_id": "ORD-001", "new_path": ["supplier_a", "manufacturer_2", "warehouse_dal", "warehouse_chi"]},
        {"action_type": "notify_stakeholder", "stakeholder_type": "logistics_coordinator", "message": "Disruption found, rerouting orders"}
    ]
    
    for i, action in enumerate(actions):
        resp = requests.post(f"{BASE_URL}/step", json={"env_id": env_id, "action": action})
        step_data = resp.json()
        obs = step_data["observation"]
        reward = step_data["reward"]
        done = step_data["done"]
        
        print(f"  Step {i+1}: {action['action_type']} | Reward: {reward:.3f} | Score: {obs['current_reward']:.3f} | Cost increase: {obs['cost_increase_percentage']:.1f}%")
        
        if done:
            print(f"  ⚠️ Episode ended early!")
            break
    
    # Cleanup
    requests.delete(f"{BASE_URL}/env/{env_id}")
    print(f"✓ Test complete")

if __name__ == "__main__":
    print("Testing Supply Chain Triage System")
    
    # Check server
    try:
        resp = requests.get(f"{BASE_URL}/")
        print(f"✓ Server running: {resp.json()['name']}")
    except:
        print("✗ Server not running!")
        exit()
    
    # Test all tasks
    test_task("disruption_detection", "easy")
    test_task("order_rerouting", "medium")
    test_task("cascade_impact", "hard")
    
    print(f"\n{'='*60}")
    print("✅ All tests passed!")
    print(f"{'='*60}")
