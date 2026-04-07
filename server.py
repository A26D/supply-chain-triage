"""FastAPI server for Supply Chain Triage OpenEnv environment."""

import os
import json
from typing import List, Dict
from datetime import datetime
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from models import (
    SupplyChainAction, SupplyChainObservation, SupplyChainState,
    AgentInfo, AgentScore, LeaderboardEntry
)
from environment import SupplyChainEnvironment

# Create FastAPI app
app = FastAPI(title="Supply Chain Triage Environment", version="2.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files
app.mount("/static", StaticFiles(directory="."), name="static")

# Store active environments
environments: Dict[str, SupplyChainEnvironment] = {}

# ============ MULTI-AGENT STORAGE ============
class CompetitionState:
    """Manages competition state to avoid global variable issues."""
    def __init__(self):
        self.active = False
        self.competition_id: Optional[str] = None
        self.start_time: Optional[datetime] = None
    
    def start(self):
        self.active = True
        self.competition_id = f"comp_{int(datetime.now().timestamp())}"
        self.start_time = datetime.now()
        return self.competition_id
    
    def stop(self):
        was_active = self.active
        self.active = False
        return was_active
    
    def reset(self):
        self.active = False
        self.competition_id = None
        self.start_time = None
    
    def status(self):
        return {
            "active": self.active,
            "competition_id": self.competition_id,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "duration_seconds": (datetime.now() - self.start_time).total_seconds() if self.start_time and self.active else 0
        }

agents: Dict[str, AgentInfo] = {}
agent_scores: Dict[str, List[AgentScore]] = {}
competition = CompetitionState()

# ============ REQUEST/RESPONSE MODELS ============

class ResetRequest(BaseModel):
    task_id: str
    difficulty: str
    seed: Optional[int] = 42


class ResetResponse(BaseModel):
    env_id: str
    observation: SupplyChainObservation


class StepRequest(BaseModel):
    env_id: str
    action: SupplyChainAction


class StepResponse(BaseModel):
    observation: SupplyChainObservation
    reward: float
    done: bool
    info: Dict[str, Any]


class StateRequest(BaseModel):
    env_id: str


class StateResponse(BaseModel):
    state: SupplyChainState


class RegisterAgentRequest(BaseModel):
    agent_name: str
    team: Optional[str] = None
    strategy: Optional[str] = None


class SubmitScoreRequest(BaseModel):
    task_id: str
    difficulty: str
    score: float
    steps_taken: int
    reward_details: Optional[Dict[str, float]] = None


# ============ FRONTEND ROUTES ============

@app.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    """Serve the main dashboard HTML."""
    return FileResponse("dashboard.html")


@app.get("/leaderboard-ui", response_class=HTMLResponse)
async def serve_leaderboard():
    """Serve the leaderboard HTML."""
    return FileResponse("leaderboard.html")


# ============ CORE ENDPOINTS ============

@app.get("/test")
async def test_endpoint():
    """Test endpoint to verify server is working."""
    try:
        from environment import SupplyChainEnvironment
        from models import SupplyChainAction, ActionType
        
        env = SupplyChainEnvironment('disruption_detection', 'easy', 42)
        obs = env.reset()
        action = SupplyChainAction(action_type=ActionType.CHECK_NODE, node_id='Factory1')
        observation, reward, done, info = env.step(action)
        
        return {
            "status": "ok",
            "reward": reward,
            "score": observation.current_reward,
            "done": done
        }
    except Exception as e:
        import traceback
        return {
            "status": "error",
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@app.get("/api")
async def root_api():
    """Health check endpoint."""
    return {
        "name": "Supply Chain Triage Environment",
        "version": "2.0.0",
        "endpoints": ["/reset", "/step", "/state", "/tasks", "/agent/register", "/competition/start", "/leaderboard"],
        "multi_agent_support": True,
        "frontend": "http://localhost:8002/",
        "leaderboard_ui": "http://localhost:8002/leaderboard-ui"
    }


@app.get("/tasks")
async def list_tasks():
    """List available tasks with descriptions."""
    return {
        "tasks": [
            {
                "id": "disruption_detection",
                "difficulty": "easy",
                "description": "Identify the disrupted node in the supply chain graph",
                "max_steps": 30,
                "success_criteria": "Correctly identify all disruptions",
                "reward_weights": {"accuracy": 0.6, "speed": 0.2, "efficiency": 0.2}
            },
            {
                "id": "order_rerouting",
                "difficulty": "medium",
                "description": "Re-route orders around disruptions with minimum cost increase",
                "max_steps": 50,
                "success_criteria": "All orders delivered within SLA at <15% cost increase",
                "reward_weights": {"cost": 0.35, "sla": 0.35, "reroute": 0.15, "communication": 0.15}
            },
            {
                "id": "cascade_impact",
                "difficulty": "hard",
                "description": "Predict cascade impact across dependent orders and mitigate",
                "max_steps": 100,
                "success_criteria": "Prediction accuracy >80% with full mitigation",
                "reward_weights": {"prediction": 0.4, "mitigation": 0.3, "communication": 0.15, "cascade": 0.15}
            }
        ]
    }


@app.post("/reset", response_model=ResetResponse)
async def reset_environment(request: ResetRequest):
    """Reset environment to initial state."""
    env_id = f"{request.task_id}_{request.difficulty}_{request.seed}_{datetime.now().timestamp()}"
    
    # Create new environment
    env = SupplyChainEnvironment(
        task_id=request.task_id,
        difficulty=request.difficulty,
        seed=request.seed
    )
    
    # Get initial observation
    observation = env.reset()
    
    # Store environment
    environments[env_id] = env
    
    return ResetResponse(env_id=env_id, observation=observation)


@app.post("/step", response_model=StepResponse)
async def step_environment(request: StepRequest):
    """Execute an action and return next state."""
    if request.env_id not in environments:
        raise HTTPException(status_code=404, detail="Environment not found")

    try:
        env = environments[request.env_id]
        
        # Execute step
        observation, reward, done, info = env.step(request.action)
        
        return StepResponse(
            observation=observation,
            reward=reward,
            done=done,
            info=info
        )
    except Exception as e:
        import traceback
        error_detail = f"{str(e)}\n{traceback.format_exc()}"
        raise HTTPException(status_code=500, detail=error_detail)


@app.post("/state", response_model=StateResponse)
async def get_state(request: StateRequest):
    """Get current environment state."""
    if request.env_id not in environments:
        raise HTTPException(status_code=404, detail="Environment not found")
    
    env = environments[request.env_id]
    state = env.state()
    
    return StateResponse(state=state)


@app.delete("/env/{env_id}")
async def delete_environment(env_id: str):
    """Clean up an environment."""
    if env_id in environments:
        del environments[env_id]
        return {"status": "deleted", "env_id": env_id}
    return {"status": "not_found", "env_id": env_id}


# ============ MULTI-AGENT ENDPOINTS ============

@app.post("/agent/register")
async def register_agent(request: RegisterAgentRequest):
    """Register a new AI agent for competition."""
    agent_id = f"agent_{len(agents) + 1}_{int(datetime.now().timestamp())}"
    
    agent = AgentInfo(
        agent_id=agent_id,
        agent_name=request.agent_name,
        team=request.team,
        created_at=datetime.now()
    )
    
    agents[agent_id] = agent
    agent_scores[agent_id] = []
    
    return {
        "agent_id": agent_id,
        "agent_name": request.agent_name,
        "team": request.team,
        "message": f"Successfully registered {request.agent_name}!",
        "total_agents": len(agents)
    }


@app.get("/agents/list")
async def list_agents():
    """List all registered agents."""
    return {
        "total_agents": len(agents),
        "agents": [
            {
                "agent_id": aid,
                "agent_name": a.agent_name,
                "team": a.team,
                "created_at": a.created_at.isoformat(),
                "scores_submitted": len(agent_scores.get(aid, []))
            }
            for aid, a in agents.items()
        ]
    }


@app.get("/agent/{agent_id}/stats")
async def get_agent_stats(agent_id: str):
    """Get detailed stats for a specific agent."""
    if agent_id not in agents:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    scores = agent_scores.get(agent_id, [])
    
    easy_scores = [s.score for s in scores if s.difficulty == "easy"]
    medium_scores = [s.score for s in scores if s.difficulty == "medium"]
    hard_scores = [s.score for s in scores if s.difficulty == "hard"]
    
    return {
        "agent": {
            "agent_id": agent_id,
            "agent_name": agents[agent_id].agent_name,
            "team": agents[agent_id].team
        },
        "statistics": {
            "total_attempts": len(scores),
            "easy_avg": sum(easy_scores) / max(1, len(easy_scores)),
            "medium_avg": sum(medium_scores) / max(1, len(medium_scores)),
            "hard_avg": sum(hard_scores) / max(1, len(hard_scores)),
            "best_easy": max(easy_scores) if easy_scores else 0,
            "best_medium": max(medium_scores) if medium_scores else 0,
            "best_hard": max(hard_scores) if hard_scores else 0
        }
    }


@app.post("/competition/start")
async def start_competition():
    """Start a multi-agent competition."""
    if len(agents) == 0:
        raise HTTPException(status_code=400, detail="No agents registered. Register agents first!")
    
    # If already active, restart
    if competition.active:
        competition.reset()
    
    comp_id = competition.start()
    
    return {
        "competition_id": comp_id,
        "status": "started",
        "agents_registered": len(agents),
        "start_time": competition.start_time.isoformat(),
        "message": f"Competition started with {len(agents)} agents!"
    }


@app.post("/competition/stop")
async def stop_competition():
    """Stop the current competition."""
    if not competition.active:
        raise HTTPException(status_code=400, detail="No active competition")
    
    was_active = competition.stop()
    duration = (datetime.now() - competition.start_time).total_seconds() if competition.start_time else 0
    
    return {
        "competition_id": competition.competition_id,
        "status": "stopped",
        "duration_seconds": duration
    }


@app.post("/competition/submit/{agent_id}")
async def submit_score(agent_id: str, request: SubmitScoreRequest):
    """Submit a score for an agent."""
    if agent_id not in agents:
        raise HTTPException(status_code=404, detail="Agent not found")

    if not competition.active:
        # Still record scores, but warn
        pass

    agent_score = AgentScore(
        agent_id=agent_id,
        task_id=request.task_id,
        difficulty=request.difficulty,
        score=request.score,
        steps_taken=request.steps_taken,
        timestamp=datetime.now()
    )

    agent_scores[agent_id].append(agent_score)

    # Check if this is a personal best
    existing_scores = [s for s in agent_scores[agent_id]
                      if s.task_id == request.task_id and s.difficulty == request.difficulty]
    is_personal_best = request.score >= max([s.score for s in existing_scores], default=0)

    return {
        "message": "Score recorded",
        "agent_name": agents[agent_id].agent_name,
        "task": request.task_id,
        "difficulty": request.difficulty,
        "score": request.score,
        "is_personal_best": is_personal_best,
        "competition_active": competition.active
    }


@app.get("/leaderboard")
async def get_leaderboard():
    """Get the current leaderboard with rankings."""
    leaderboard_entries = []
    
    for agent_id, scores in agent_scores.items():
        if not scores:
            continue
            
        easy_scores = [s.score for s in scores if s.difficulty == "easy"]
        medium_scores = [s.score for s in scores if s.difficulty == "medium"]
        hard_scores = [s.score for s in scores if s.difficulty == "hard"]
        
        easy_avg = sum(easy_scores) / max(1, len(easy_scores))
        medium_avg = sum(medium_scores) / max(1, len(medium_scores))
        hard_avg = sum(hard_scores) / max(1, len(hard_scores))
        
        # Weighted total (hard counts more)
        total_score = (easy_avg * 0.2) + (medium_avg * 0.3) + (hard_avg * 0.5)
        
        leaderboard_entries.append({
            "agent_id": agent_id,
            "agent_name": agents[agent_id].agent_name,
            "team": agents[agent_id].team,
            "total_score": total_score,
            "easy_avg": easy_avg,
            "medium_avg": medium_avg,
            "hard_avg": hard_avg,
            "attempts": len(scores),
            "last_active": max([s.timestamp for s in scores], default=datetime.now()).isoformat()
        })
    
    # Sort by total score (descending)
    leaderboard_entries.sort(key=lambda x: x["total_score"], reverse=True)
    
    # Add ranks
    for i, entry in enumerate(leaderboard_entries):
        entry["rank"] = i + 1
        
        # Add medal emoji
        if i == 0:
            entry["medal"] = "🥇"
        elif i == 1:
            entry["medal"] = "🥈"
        elif i == 2:
            entry["medal"] = "🥉"
        else:
            entry["medal"] = ""
    
    return {
        "leaderboard": leaderboard_entries,
        "competition_active": competition.active,
        "competition_id": competition.competition_id,
        "total_agents": len([a for a in leaderboard_entries]),
        "updated_at": datetime.now().isoformat()
    }


@app.get("/leaderboard/top/{n}")
async def get_top_agents(n: int = 5):
    """Get top N agents from leaderboard."""
    leaderboard = await get_leaderboard()
    return {
        "top_agents": leaderboard["leaderboard"][:n],
        "competition_active": competition.active
    }


@app.get("/competition/status")
async def get_competition_status():
    """Get current competition status."""
    return competition.status()


if __name__ == "__main__":
    import uvicorn
    import logging
    port = int(os.getenv("PORT", 8002))
    
    # Configure logging to file
    logging.basicConfig(
        filename='server.log',
        level=logging.ERROR,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    uvicorn.run(app, host="0.0.0.0", port=port)