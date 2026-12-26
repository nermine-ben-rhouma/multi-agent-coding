from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Demo Tasks API")


class TaskIn(BaseModel):
    title: str


class Task(TaskIn):
    id: int
    done: bool = False


tasks: dict[int, Task] = {}
next_id = 1


@app.get("/tasks")
def list_tasks():
    return list(tasks.values())


@app.post("/tasks", status_code=201)
def create_task(payload: TaskIn):
    global next_id
    task = Task(id=next_id, title=payload.title)
    tasks[next_id] = task
    next_id += 1
    return task


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]


@app.patch("/tasks/{task_id}/done")
def mark_task_done(task_id: int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    task = tasks[task_id]
    task.done = True
    return task


@app.get("/health")
def health():
    return {"status": "ok"}
