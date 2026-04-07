#!/usr/bin/env python3
"""Baseline inference script for Supply Chain Triage environment."""

import os
import json
import time
import requests
from datetime import datetime
from typing import Dict, Any, List, Optional
from openai import OpenAI

# Required environment variables
API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-3.5-turbo")
HF_TOKEN = os.getenv("HF_TOKEN")

if HF_TOKEN is None:
    raise ValueError("HF_TOKEN environment variable is required")

# Initialize OpenAI client
client = OpenAI(
    base_url=API_BASE_URL,
    api_key=HF_TOKEN
)

# Environment server URL (your Hugging Face Space or localhost)
ENV_URL = os.getenv("ENV_URL", "http://localhost:8002")

# Tasks to evaluate
TASKS = [
    {"id": "disruption_detection", "difficulty": "easy"},
    {"id": "order_rerouting", "difficulty": "medium"},
    {"id": "cascade_impact", "difficulty": "hard"}
]


class SupplyChainAgent:
    """Simple baseline agent using OpenAI."""

    def __init__(self):
        self.conversation_history = []

    def get_action(self, observation: Dict[str, Any]) -> Dict[str, Any]:
        """Get action from LLM based on observation."""

        prompt = self._build_prompt(observation)

        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": """You are a supply chain manager. Your job is to:
1. Detect disruptions in the supply chain
2. Reroute orders to avoid delays
3. Notify stakeholders about issues
4. Predict cascade impacts

Available actions (respond with JSON only):
- {"action_type": "check_node", "node_id": "node_name"}
- {"action_type": "check_edge", "edge_id": "edge_name"}
- {"action_type": "report_disruption", "node_id": "node_name", "disruption_type": "shutdown/delay/capacity"}
- {"action_type": "reroute_order", "order_id": "ORD-001", "new_path": ["node1", "node2", "node3"]}
- {"action_type": "notify_stakeholder", "stakeholder_type": "supplier_manager", "message": "alert message"}
- {"action_type": "predict_delay", "order_id": "ORD-001", "predicted_delay_hours": 24}

Always respond with ONLY a JSON object, no other text."""},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=300
            )

            action_text = response.choices[0].message.content.strip()
            if action_text.startswith("```json"):
                action_text = action_text[7:]
            if action_text.startswith("```"):
                action_text = action_text[3:]
            if action_text.endswith("```"):
                action_text = action_text[:-3]
            action_text = action_text.strip()

            action = json.loads(action_text)
            return action, None

        except Exception as e:
            # Fallback action
            fallback = {"action_type": "check_node", "node_id": "Factory1"}
            return fallback, str(e)

    def _build_prompt(self, observation: Dict[str, Any]) -> str:
        """Build prompt from observation."""
        return f"""
Current supply chain status:
- Task: {observation.get('task_id', 'unknown')} ({observation.get('difficulty', 'unknown')})
- Time step: {observation.get('time_step', 0)}
- Active orders: {observation.get('active_orders', 0)}
- Disrupted nodes detected: {observation.get('disrupted_nodes', [])}
- Current reward: {observation.get('current_reward', 0):.3f}
- Orders delayed: {observation.get('orders_delayed', 0)}
- Cost increase: {observation.get('cost_increase_percentage', 0):.1f}%

Known nodes: {list(observation.get('nodes', {}).keys())}
Known orders: {list(observation.get('orders', {}).keys())}

What action should you take? Respond with JSON only.
"""


def format_action_str(action: Dict[str, Any]) -> str:
    """Format action as a string for output."""
    action_type = action.get("action_type", "unknown")
    if action_type == "check_node":
        return f"check_node('{action.get('node_id', '')}')"
    elif action_type == "check_edge":
        return f"check_edge('{action.get('edge_id', '')}')"
    elif action_type == "report_disruption":
        return f"report_disruption('{action.get('node_id', '')}', '{action.get('disruption_type', '')}')"
    elif action_type == "reroute_order":
        return f"reroute_order('{action.get('order_id', '')}', {action.get('new_path', [])})"
    elif action_type == "notify_stakeholder":
        return f"notify_stakeholder('{action.get('stakeholder_type', '')}')"
    elif action_type == "predict_delay":
        return f"predict_delay('{action.get('order_id', '')}', {action.get('predicted_delay_hours', 0)})"
    else:
        return str(action)


def run_environment(task_id: str, difficulty: str, agent: SupplyChainAgent) -> Dict[str, Any]:
    """Run a single episode."""

    base_url = ENV_URL.rstrip('/')
    rewards_list = []
    steps = 0
    success = False
    last_error = None

    # Reset environment
    try:
        reset_response = requests.post(
            f"{base_url}/reset",
            json={"task_id": task_id, "difficulty": difficulty, "seed": 42},
            timeout=30
        )

        if reset_response.status_code != 200:
            print(f"[START] task={task_id} env=supply-chain-triage model={MODEL_NAME}")
            print(f"[END] success=false steps=0 rewards=")
            return {"error": "Reset failed", "score": 0.0}

        reset_data = reset_response.json()
        env_id = reset_data["env_id"]
        observation = reset_data["observation"]

    except Exception as e:
        print(f"[START] task={task_id} env=supply-chain-triage model={MODEL_NAME}")
        print(f"[END] success=false steps=0 rewards=")
        return {"error": str(e), "score": 0.0}

    # Print START line
    print(f"[START] task={task_id} env=supply-chain-triage model={MODEL_NAME}")

    done = False
    max_steps = 50 if difficulty == "easy" else 80 if difficulty == "medium" else 120

    while not done and steps < max_steps:
        steps += 1

        # Get action from agent
        action, error = agent.get_action(observation)
        action_str = format_action_str(action)

        # Send action to environment
        try:
            step_response = requests.post(
                f"{base_url}/step",
                json={"env_id": env_id, "action": action},
                timeout=30
            )

            if step_response.status_code != 200:
                error_msg = f"Step failed: {step_response.status_code}"
                done_bool = "false"
                reward_val = 0.00
                print(f"[STEP] step={steps} action={action_str} reward={reward_val:.2f} done={done_bool} error={error_msg}")
                rewards_list.append(reward_val)
                break

            step_data = step_response.json()
            observation = step_data["observation"]
            reward = step_data["reward"]
            done = step_data["done"]
            error_msg = step_data.get("info", {}).get("error", None)

            rewards_list.append(reward)
            done_bool = "true" if done else "false"
            error_display = error_msg if error_msg else "null"

            print(f"[STEP] step={steps} action={action_str} reward={reward:.2f} done={done_bool} error={error_display}")

        except Exception as e:
            last_error = str(e)
            print(f"[STEP] step={steps} action={action_str} reward=0.00 done=false error={last_error}")
            rewards_list.append(0.00)
            break

        time.sleep(0.1)

    # Clean up
    try:
        requests.delete(f"{base_url}/env/{env_id}")
    except:
        pass

    # Calculate success
    final_reward = rewards_list[-1] if rewards_list else 0.0
    success = final_reward > 0.5

    # Format rewards
    rewards_str = ",".join([f"{r:.2f}" for r in rewards_list])
    success_bool = "true" if success else "false"

    print(f"[END] success={success_bool} steps={steps} rewards={rewards_str}")

    return {
        "task_id": task_id,
        "difficulty": difficulty,
        "score": final_reward,
        "steps": steps,
        "rewards": rewards_list
    }


def main():
    """Main entry point."""
    print("=" * 60)
    print("Supply Chain Triage - Baseline Evaluation")
    print("=" * 60)
    print(f"ENV URL: {ENV_URL}")
    print(f"API URL: {API_BASE_URL}")
    print(f"Model: {MODEL_NAME}")
    print()

    # Create agent
    agent = SupplyChainAgent()

    # Run all tasks
    results = []
    for task in TASKS:
        result = run_environment(
            task_id=task["id"],
            difficulty=task["difficulty"],
            agent=agent
        )
        results.append(result)

    # Print summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    total_score = 0.0
    for result in results:
        score = result.get("score", 0.0)
        total_score += score
        status = "✓" if score > 0.5 else "⚠️"
        print(f"{status} {result['difficulty'].upper()}: {result['task_id']} - Score: {score:.2f} ({result['steps']} steps)")

    avg_score = total_score / len(results)
    print(f"\nAVERAGE SCORE: {avg_score:.2f} / 1.0")

    # Save results
    output = {
        "timestamp": datetime.now().isoformat(),
        "model": MODEL_NAME,
        "results": results,
        "average_score": avg_score
    }

    with open("baseline_results.json", "w") as f:
        json.dump(output, f, indent=2)

    print("\nResults saved to baseline_results.json")


if __name__ == "__main__":
    main()
