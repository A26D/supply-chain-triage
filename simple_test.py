import requests
import json

BASE = "http://localhost:8002"

print("Step 1: Reset")
r1 = requests.post(f"{BASE}/reset", json={"task_id": "disruption_detection", "difficulty": "easy", "seed": 42})
print(f"Status: {r1.status_code}")
if r1.status_code == 200:
    data = r1.json()
    env_id = data["env_id"]
    print(f"Env ID: {env_id[:40]}...")
    
    print("\nStep 2: First action")
    action = {"action_type": "check_node", "node_id": "manufacturer_1"}
    r2 = requests.post(f"{BASE}/step", json={"env_id": env_id, "action": action})
    print(f"Status: {r2.status_code}")
    print(f"Response: {r2.text[:300]}")
    
    if r2.status_code == 200:
        step_data = r2.json()
        print(f"Reward: {step_data['reward']}")
        print(f"Score: {step_data['observation']['current_reward']}")
    
    requests.delete(f"{BASE}/env/{env_id}")
else:
    print(f"Error: {r1.text}")
