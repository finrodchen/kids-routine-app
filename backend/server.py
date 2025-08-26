from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import hashlib
import jwt
from passlib.context import CryptContext

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = "your-secret-key-here"  # In production, use environment variable
ALGORITHM = "HS256"

# Security
security = HTTPBearer()

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Models
class Parent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ParentCreate(BaseModel):
    name: str
    email: str
    password: str

class ParentLogin(BaseModel):
    email: str
    password: str

class Child(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    parent_id: str
    name: str
    age: int
    points: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ChildCreate(BaseModel):
    name: str
    age: int

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    child_id: str
    title: str
    points: int
    task_type: str = "once"  # "once" or "daily"
    is_completed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    last_completed_date: Optional[str] = None  # YYYY-MM-DD format for daily tasks

class TaskCreate(BaseModel):
    title: str
    points: int
    task_type: str = "once"

class TaskUpdate(BaseModel):
    is_completed: bool

# Utility functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def prepare_for_mongo(data):
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
    return data

def parse_from_mongo(item):
    if isinstance(item, dict):
        for key, value in item.items():
            if isinstance(value, str) and key.endswith('_at'):
                try:
                    item[key] = datetime.fromisoformat(value)
                except:
                    pass
    return item

# Authentication dependency
async def get_current_parent(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        parent_id: str = payload.get("sub")
        if parent_id is None:
            raise HTTPException(status_code=401, detail="無效的認證令牌")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="無效的認證令牌")
    
    parent = await db.parents.find_one({"id": parent_id})
    if parent is None:
        raise HTTPException(status_code=401, detail="找不到用戶")
    return Parent(**parent)

# Routes
@api_router.post("/parents/register")
async def register_parent(parent_data: ParentCreate):
    # Check if email already exists
    existing_parent = await db.parents.find_one({"email": parent_data.email})
    if existing_parent:
        raise HTTPException(status_code=400, detail="此電子郵件已被註冊")
    
    # Create new parent
    hashed_password = hash_password(parent_data.password)
    parent = Parent(
        name=parent_data.name,
        email=parent_data.email,
        password_hash=hashed_password
    )
    
    parent_dict = prepare_for_mongo(parent.dict())
    await db.parents.insert_one(parent_dict)
    
    # Create access token
    access_token = create_access_token(data={"sub": parent.id})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "parent": {
            "id": parent.id,
            "name": parent.name,
            "email": parent.email
        }
    }

@api_router.post("/parents/login")
async def login_parent(login_data: ParentLogin):
    parent = await db.parents.find_one({"email": login_data.email})
    if not parent or not verify_password(login_data.password, parent["password_hash"]):
        raise HTTPException(status_code=401, detail="帳號或密碼錯誤")
    
    access_token = create_access_token(data={"sub": parent["id"]})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "parent": {
            "id": parent["id"],
            "name": parent["name"],
            "email": parent["email"]
        }
    }

@api_router.get("/children", response_model=List[Child])
async def get_children(current_parent: Parent = Depends(get_current_parent)):
    children = await db.children.find({"parent_id": current_parent.id}).to_list(length=None)
    return [Child(**parse_from_mongo(child)) for child in children]

@api_router.post("/children", response_model=Child)
async def create_child(child_data: ChildCreate, current_parent: Parent = Depends(get_current_parent)):
    child = Child(
        parent_id=current_parent.id,
        name=child_data.name,
        age=child_data.age
    )
    
    child_dict = prepare_for_mongo(child.dict())
    await db.children.insert_one(child_dict)
    
    return child

@api_router.delete("/children/{child_id}")
async def delete_child(child_id: str, current_parent: Parent = Depends(get_current_parent)):
    # Verify child belongs to parent
    child = await db.children.find_one({"id": child_id, "parent_id": current_parent.id})
    if not child:
        raise HTTPException(status_code=404, detail="找不到此孩子")
    
    # Delete child and all associated tasks
    await db.children.delete_one({"id": child_id})
    await db.tasks.delete_many({"child_id": child_id})
    
    return {"message": "孩子資料已刪除"}

@api_router.get("/children/{child_id}/tasks", response_model=List[Task])
async def get_child_tasks(child_id: str, current_parent: Parent = Depends(get_current_parent)):
    # Verify child belongs to parent
    child = await db.children.find_one({"id": child_id, "parent_id": current_parent.id})
    if not child:
        raise HTTPException(status_code=404, detail="找不到此孩子")
    
    tasks = await db.tasks.find({"child_id": child_id}).to_list(length=None)
    return [Task(**parse_from_mongo(task)) for task in tasks]

@api_router.post("/children/{child_id}/tasks", response_model=Task)
async def create_task(child_id: str, task_data: TaskCreate, current_parent: Parent = Depends(get_current_parent)):
    # Verify child belongs to parent
    child = await db.children.find_one({"id": child_id, "parent_id": current_parent.id})
    if not child:
        raise HTTPException(status_code=404, detail="找不到此孩子")
    
    task = Task(
        child_id=child_id,
        title=task_data.title,
        points=task_data.points,
        task_type=task_data.task_type
    )
    
    task_dict = prepare_for_mongo(task.dict())
    await db.tasks.insert_one(task_dict)
    
    return task

@api_router.put("/tasks/{task_id}")
async def update_task(task_id: str, task_update: TaskUpdate, current_parent: Parent = Depends(get_current_parent)):
    # Find task and verify ownership
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="找不到此任務")
    
    child = await db.children.find_one({"id": task["child_id"], "parent_id": current_parent.id})
    if not child:
        raise HTTPException(status_code=404, detail="無權限操作此任務")
    
    today = datetime.now(timezone.utc).date().isoformat()
    
    # Handle different task types
    if task.get("task_type") == "daily":
        # Daily repeatable task
        if task_update.is_completed:
            # Check if already completed today
            if task.get("last_completed_date") == today:
                raise HTTPException(status_code=400, detail="今日已完成此任務")
            
            # Mark as completed for today and add points
            update_data = {
                "last_completed_date": today
            }
            await db.children.update_one(
                {"id": task["child_id"]},
                {"$inc": {"points": task["points"]}}
            )
            message = f"任務完成！+{task['points']} 分"
        else:
            # For daily tasks, we don't allow "uncompleting" - they reset daily
            raise HTTPException(status_code=400, detail="每日任務無法取消完成，明天會自動重置")
    else:
        # One-time task (original logic)
        update_data = {"is_completed": task_update.is_completed}
        if task_update.is_completed and not task["is_completed"]:
            # Task was just completed - add points to child and set completion time
            update_data["completed_at"] = datetime.now(timezone.utc).isoformat()
            await db.children.update_one(
                {"id": task["child_id"]},
                {"$inc": {"points": task["points"]}}
            )
            message = f"任務完成！+{task['points']} 分"
        elif not task_update.is_completed and task["is_completed"]:
            # Task was uncompleted - remove points from child
            update_data["completed_at"] = None
            await db.children.update_one(
                {"id": task["child_id"]},
                {"$inc": {"points": -task["points"]}}
            )
            message = "任務已取消完成"
        else:
            message = "任務狀態未改變"
    
    await db.tasks.update_one({"id": task_id}, {"$set": update_data})
    
    # Get updated child points
    updated_child = await db.children.find_one({"id": task["child_id"]})
    
    return {
        "message": message,
        "child_points": updated_child["points"],
        "task_type": task.get("task_type", "once"),
        "completed_today": task.get("task_type") == "daily" and update_data.get("last_completed_date") == today
    }

@api_router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, current_parent: Parent = Depends(get_current_parent)):
    # Find task and verify ownership
    task = await db.tasks.find_one({"id": task_id})
    if not task:
        raise HTTPException(status_code=404, detail="找不到此任務")
    
    child = await db.children.find_one({"id": task["child_id"], "parent_id": current_parent.id})
    if not child:
        raise HTTPException(status_code=404, detail="無權限操作此任務")
    
    # If task was completed, remove points from child
    if task["is_completed"]:
        await db.children.update_one(
            {"id": task["child_id"]},
            {"$inc": {"points": -task["points"]}}
        )
    
    await db.tasks.delete_one({"id": task_id})
    
    return {"message": "任務已刪除"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()