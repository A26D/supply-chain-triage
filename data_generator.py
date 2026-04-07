import csv
import random
from datetime import datetime

def generate_realistic_supply_chain():
    """Generate real-world supply chain data"""
    products = ['Laptops', 'Phones', 'Tablets', 'Monitors', 'Keyboards']
    cities = ['New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix']
    
    with open('supply_chain_data.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['OrderID', 'Product', 'From', 'To', 'Quantity', 'Deadline', 'Value'])
        
        for i in range(100):
            writer.writerow([
                f'ORD-{i:04d}',
                random.choice(products),
                random.choice(cities),
                random.choice(cities),
                random.randint(100, 10000),
                random.randint(24, 168),
                random.randint(1000, 100000)
            ])
    
    print("✅ Generated 100 real orders!")

generate_realistic_supply_chain()