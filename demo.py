"""Simple visual demo of your supply chain environment"""

import requests
import time
import os

# Clear screen function
def clear():
    os.system('cls' if os.name == 'nt' else 'clear')

# Colors (for Windows)
try:
    from colorama import init, Fore, Style
    init()
    GREEN = Fore.GREEN
    RED = Fore.RED
    YELLOW = Fore.YELLOW
    RESET = Style.RESET_ALL
except:
    GREEN = RED = YELLOW = RESET = ""

print("=" * 60)
print("SUPPLY CHAIN VISUALIZATION")
print("=" * 60)
print("\nStarting server connection...")

# Connect to server
try:
    response = requests.get("http://localhost:8002/", timeout=2)
    print(f"{GREEN}✓ Connected to server{RESET}")
except:
    print(f"{RED}✗ Server not running!{RESET}")
    print("Start server first: python server.py")
    exit()

# Reset environment
print("\n🔄 Resetting environment...")
resp = requests.post("http://localhost:8002/reset",
    json={"task_id": "disruption_detection", "difficulty": "easy"})

data = resp.json()
obs = data["observation"]

print(f"\n{GREEN}✓ Environment ready!{RESET}")
print(f"  Task: {obs['task_id']}")
print(f"  Difficulty: {obs['difficulty']}")
print(f"  Environment ID: {data['env_id'][:20]}...")

# Draw the supply chain
print("\n" + "=" * 60)
print("🏭 SUPPLY CHAIN NETWORK")
print("=" * 60)

# Show nodes
nodes = obs.get('nodes', {})
for node_id, node_info in nodes.items():
    status = node_info.get('status', 'unknown')
    if status == 'disrupted':
        status_icon = f"{RED}⚠️ DISRUPTED{RESET}"
    elif status == 'active':
        status_icon = f"{GREEN}✅ ACTIVE{RESET}"
    else:
        status_icon = f"{YELLOW}❓ UNKNOWN{RESET}"
    
    print(f"\n  📍 {node_id.upper()}")
    print(f"     Name: {node_info.get('name', 'N/A')}")
    print(f"     Status: {status_icon}")
    print(f"     Inventory: {node_info.get('inventory', 0)} units")

# Draw connections
print("\n" + "-" * 40)
print("🔗 CONNECTIONS:")
edges = obs.get('edges', {})
for edge_id, edge_info in edges.items():
    status = edge_info.get('status', 'unknown')
    if status == 'disrupted':
        status_icon = f"{RED}⚠️{RESET}"
    else:
        status_icon = f"{GREEN}✅{RESET}"
    
    print(f"  {edge_info.get('from_node')} → {edge_info.get('to_node')} {status_icon}")

# Show orders
print("\n" + "-" * 40)
print("📦 ACTIVE ORDERS:")
orders = obs.get('orders', {})
for order_id, order_info in orders.items():
    deadline = order_info.get('remaining_deadline_hours', 0)
    if deadline < 24:
        urgency = f"{RED}URGENT{RESET}"
    elif deadline < 48:
        urgency = f"{YELLOW}WARNING{RESET}"
    else:
        urgency = f"{GREEN}OK{RESET}"
    
    print(f"  {order_id}: {order_info.get('quantity')} units")
    print(f"    From: {order_info.get('from_node')} → To: {order_info.get('to_node')}")
    print(f"    Time left: {deadline} hours [{urgency}]")

# Show disruptions
disruptions = obs.get('known_disruptions', [])
if disruptions:
    print("\n" + "-" * 40)
    print(f"{RED}⚠️ KNOWN DISRUPTIONS:{RESET}")
    for d in disruptions:
        print(f"  {d.get('affected_node_or_edge')}: {d.get('disruption_type')} (severity: {d.get('severity')})")
else:
    print("\n" + "-" * 40)
    print(f"{YELLOW}🔍 No disruptions detected yet...{RESET}")
    print("   The agent must investigate to find them!")

print("\n" + "=" * 60)
print("🎮 HOW TO PLAY:")
print("=" * 60)
print("""
The AI agent can:
  1. CHECK_NODE - Investigate a facility
  2. CHECK_EDGE - Check a shipping route  
  3. REPORT_DISRUPTION - Report what it found
  4. REROUTE_ORDER - Find alternative paths
  5. NOTIFY_STAKEHOLDER - Alert people
  6. PREDICT_DELAY - Estimate impact

Each action gives PARTIAL REWARDS (0.0 to 1.0)
The goal: Get the highest total score!
""")

print(f"{GREEN}✓ Your environment is WORKING!{RESET}")
print(f"\nRun 'python mock_inference.py' to see an AI agent play the game!")