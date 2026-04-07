"""Speed run challenges for agents"""

CHALLENGES = {
    'speed_demon': {'max_steps': 10, 'bonus': 0.5, 'description': 'Complete task in 10 steps or less'},
    'perfectionist': {'target_score': 0.95, 'bonus': 0.3, 'description': 'Achieve 95%+ score'},
    'efficient': {'max_cost_increase': 5, 'bonus': 0.2, 'description': 'Keep cost increase under 5%'}
}

def evaluate_challenge(agent_actions, final_state, challenge_name):
    """
    Evaluate agent performance for a specific challenge.
    
    Args:
        agent_actions: List of actions taken by the agent
        final_state: Final SupplyChainState after episode
        challenge_name: Name of the challenge to evaluate
    
    Returns:
        Tuple of (challenge_passed: bool, bonus_earned: float, details: dict)
    """
    if challenge_name not in CHALLENGES:
        raise ValueError(f"Unknown challenge: {challenge_name}")
    
    challenge = CHALLENGES[challenge_name]
    details = {}
    
    if challenge_name == 'speed_demon':
        steps_taken = final_state.time_step
        details['steps_taken'] = steps_taken
        details['max_allowed'] = challenge['max_steps']
        passed = steps_taken <= challenge['max_steps']
        bonus = challenge['bonus'] if passed else 0.0
        
    elif challenge_name == 'perfectionist':
        # Calculate final score using grader
        from graders import get_grader
        grader = get_grader(final_state.task_id, final_state.difficulty)
        final_score = grader.grade(final_state, agent_actions)
        
        details['final_score'] = final_score
        details['target_score'] = challenge['target_score']
        passed = final_score >= challenge['target_score']
        bonus = challenge['bonus'] if passed else 0.0
        
    elif challenge_name == 'efficient':
        original_cost = final_state.original_total_cost
        current_cost = final_state.current_total_cost
        
        if original_cost > 0:
            cost_increase_pct = ((current_cost - original_cost) / original_cost) * 100
        else:
            cost_increase_pct = 0.0
        
        details['cost_increase_percentage'] = cost_increase_pct
        details['max_allowed'] = challenge['max_cost_increase']
        passed = cost_increase_pct <= challenge['max_cost_increase']
        bonus = challenge['bonus'] if passed else 0.0
    
    else:
        passed = False
        bonus = 0.0
    
    return passed, bonus, details