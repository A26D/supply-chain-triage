import requests

# Get the current state
resp = requests.post("http://localhost:8002/reset", 
    json={"task_id": "disruption_detection", "difficulty": "easy"})

data = resp.json()
obs = data["observation"]

print("\n" + "="*50)
print("SUPPLY CHAIN MAP")
print("="*50)

# Draw the network
print("\n   supplier_a")
print("        |")
print("        v")
print("   manufacturer_1  " + ("⚠️ DISRUPTED!" if "manufacturer_1" in obs["disrupted_nodes"] else "✅ OK"))
print("        |")
print("        v")
print("   warehouse_chi")
print("        |")
print("        v")
print("   retailer_nyc")
print("\n" + "="*50)