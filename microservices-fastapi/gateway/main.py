# gateway/main.py

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
from typing import Any
from jose import jwt, JWTError
from datetime import datetime, timedelta
import time

app = FastAPI(title="API Gateway", version="1.0.0")

# ----------------------------
# Service URLs
# ----------------------------
SERVICES = {
    "student": "http://localhost:8001",
    "course": "http://localhost:8002"
}

# ----------------------------
# JWT CONFIG (Activity 2)
# ----------------------------
security = HTTPBearer()

SECRET_KEY = "CHANGE_THIS_TO_A_RANDOM_SECRET_KEY_12345"
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# ----------------------------
# LOGIN ROUTE (Get JWT Token)
# ----------------------------
@app.post("/auth/login")
def login():
    # Demo login (no DB). You can improve later.
    token = create_access_token({"sub": "user"})
    return {"access_token": token, "token_type": "bearer"}


# ----------------------------
# LOGGING MIDDLEWARE (Activity 3)
# ----------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start) * 1000
    print(f"[GATEWAY] {request.method} {request.url.path} -> {response.status_code} ({duration_ms:.2f}ms)")
    return response


# ----------------------------
# Forward Request Function
# ----------------------------
async def forward_request(service: str, path: str, method: str, **kwargs) -> Any:
    """Forward request to the appropriate microservice"""

    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Service not found")

    url = f"{SERVICES[service]}{path}"

    # Activity 4: timeout + better errors
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            if method == "GET":
                response = await client.get(url, **kwargs)
            elif method == "POST":
                response = await client.post(url, **kwargs)
            elif method == "PUT":
                response = await client.put(url, **kwargs)
            elif method == "DELETE":
                response = await client.delete(url, **kwargs)
            else:
                raise HTTPException(status_code=405, detail="Method not allowed")

            return JSONResponse(
                content=response.json() if response.text else None,
                status_code=response.status_code
            )

        except httpx.ConnectError:
            raise HTTPException(status_code=503, detail=f"{service} service is down (connection failed)")
        except httpx.TimeoutException:
            raise HTTPException(status_code=504, detail=f"{service} service timeout")
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")


# ----------------------------
# Root Route
# ----------------------------
@app.get("/")
def read_root():
    return {
        "message": "API Gateway is running",
        "available_services": list(SERVICES.keys())
    }


# =========================================================
# STUDENT ROUTES (Protected by JWT)
# =========================================================
@app.get("/gateway/students")
async def get_all_students(token=Depends(verify_token)):
    return await forward_request("student", "/api/students", "GET")


@app.get("/gateway/students/{student_id}")
async def get_student(student_id: int, token=Depends(verify_token)):
    return await forward_request("student", f"/api/students/{student_id}", "GET")


@app.post("/gateway/students")
async def create_student(request: Request, token=Depends(verify_token)):
    body = await request.json()
    return await forward_request("student", "/api/students", "POST", json=body)


@app.put("/gateway/students/{student_id}")
async def update_student(student_id: int, request: Request, token=Depends(verify_token)):
    body = await request.json()
    return await forward_request("student", f"/api/students/{student_id}", "PUT", json=body)


@app.delete("/gateway/students/{student_id}")
async def delete_student(student_id: int, token=Depends(verify_token)):
    return await forward_request("student", f"/api/students/{student_id}", "DELETE")


# =========================================================
# COURSE ROUTES (Protected by JWT)
# =========================================================
@app.get("/gateway/courses")
async def get_all_courses(token=Depends(verify_token)):
    return await forward_request("course", "/api/courses", "GET")


@app.get("/gateway/courses/{course_id}")
async def get_course(course_id: int, token=Depends(verify_token)):
    return await forward_request("course", f"/api/courses/{course_id}", "GET")


@app.post("/gateway/courses")
async def create_course(request: Request, token=Depends(verify_token)):
    body = await request.json()
    return await forward_request("course", "/api/courses", "POST", json=body)


@app.put("/gateway/courses/{course_id}")
async def update_course(course_id: int, request: Request, token=Depends(verify_token)):
    body = await request.json()
    return await forward_request("course", f"/api/courses/{course_id}", "PUT", json=body)


@app.delete("/gateway/courses/{course_id}")
async def delete_course(course_id: int, token=Depends(verify_token)):
    return await forward_request("course", f"/api/courses/{course_id}", "DELETE")