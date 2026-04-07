from environment import SupplyChainEnvironment
from models import SupplyChainAction, ActionType
from server import StepResponse
import traceback

env = SupplyChainEnvironment('disruption_detection', 'easy', 42)
obs = env.reset()
action = SupplyChainAction(action_type=ActionType.CHECK_NODE, node_id='manufacturer_1')
observation, reward, done, info = env.step(action)

print('Creating StepResponse...')
try:
    response = StepResponse(
        observation=observation,
        reward=reward,
        done=done,
        info=info
    )
    print('✓ StepResponse created')
    print('Serializing to JSON...')
    json_str = response.model_dump_json()
    print(f'✓ Serialized! Length: {len(json_str)}')
except Exception as e:
    print(f'✗ Error: {e}')
    traceback.print_exc()
