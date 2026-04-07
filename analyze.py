import requests
import json
import matplotlib.pyplot as plt

def run_benchmark(n_runs=10):
    scores = {'easy': [], 'medium': [], 'hard': []}
    
    for run in range(n_runs):
        for task in ['disruption_detection', 'order_rerouting', 'cascade_impact']:
            resp = requests.post('http://localhost:8002/reset',
                json={'task_id': task, 'difficulty': 
                      'easy' if 'detection' in task else 'medium' if 'rerouting' in task else 'hard'})
            env_id = resp.json()['env_id']
            
            # Run simple agent
            done = False
            steps = 0
            while not done and steps < 50:
                action = {'action_type': 'check_node', 'node_id': 'manufacturer_1'}
                step_resp = requests.post('http://localhost:8002/step',
                    json={'env_id': env_id, 'action': action})
                data = step_resp.json()
                done = data['done']
                steps += 1
            
            scores['easy' if 'detection' in task else 'medium' if 'rerouting' in task else 'hard'].append(data['observation']['current_reward'])
            requests.delete(f'http://localhost:8002/env/{env_id}')

    # Plot results
    plt.figure(figsize=(10, 6))
    plt.boxplot([scores['easy'], scores['medium'], scores['hard']],
                labels=['Easy', 'Medium', 'Hard'])
    plt.ylabel('Score (0-1)')
    plt.title('Agent Performance by Difficulty')
    plt.grid(True, alpha=0.3)
    plt.savefig('performance.png')
    print("📊 Performance chart saved to performance.png")

if __name__ == '__main__':
    run_benchmark()