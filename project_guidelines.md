The following design guidelines dictate the architectural, stylistic, and structural standards for this codebase. Adherence to these principles is mandatory for all current and future modifications to ensure maintainability, readability, and system stability. 

### 1. Separation of Concerns
Code must strictly separate transport layers (HTTP routing) from business logic and data access layers. Route handlers exist solely to parse incoming requests, delegate to service functions, and format the outgoing response.

**Incorrect: Coupling routing with business logic**
```python
@app.post("/users/")
def create_user(user_data: dict):
    # Route handler directly managing data validation and database operations
    if "email" not in user_data:
         return {"error": "Missing email"}, 400
    db_connection = connect_to_db()
    db_connection.execute("INSERT INTO users ...", user_data)
    return {"status": "success"}
```

**Correct: Delegating to a service layer**
```python
@app.post("/users/")
def create_user(user_in: UserCreateSchema):
    # Route handler delegates to business logic layer
    try:
        new_user = user_service.create_new_user(user_in)
        return new_user
    except UserAlreadyExistsException:
        raise HTTPException(status_code=409, detail="User already exists.")
```

### 2. Explicit Typing and Data Validation
Dynamic typing limits static analysis and increases runtime exceptions. All function signatures, data models, and dependency injections must utilize explicit type hints. When accepting external data, rely on validation schemas (e.g., Pydantic models or standard library dataclasses) rather than raw dictionaries.

**Incorrect: Ambiguous inputs and outputs**
```python
def calculate_discount(price, discount_rate):
    # Types are unknown; susceptible to TypeErrors at runtime
    return price - (price * discount_rate)
```

**Correct: Strict type hinting**
```python
def calculate_discount(price: float, discount_rate: float) -> float:
    if not (0.0 <= discount_rate <= 1.0):
        raise ValueError("Discount rate must be between 0.0 and 1.0")
    return price - (price * discount_rate)
```

### 3. Idempotent and Semantic HTTP Status Codes
APIs must utilize standard HTTP status codes to indicate the precise outcome of a request. Do not mask errors by returning HTTP 200 OK with an error payload. 

**Incorrect: Masking errors**
```python
@app.get("/items/{item_id}")
def get_item(item_id: int):
    item = database.get_item(item_id)
    if not item:
        # Returning a 200 OK for a failed retrieval
        return {"status": "error", "message": "Item not found"} 
    return item
```

**Correct: Utilizing proper HTTP semantics**
```python
@app.get("/items/{item_id}", status_code=200)
def get_item(item_id: int):
    item = database.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
```

### 4. Configuration Management
Configuration parameters, credentials, and environment-specific variables must never be hardcoded within the application logic. They must be loaded dynamically from environment variables or secure configuration files.

**Incorrect: Hardcoded configuration**
```python
class DatabaseConfig:
    # Hardcoded credentials in source control
    host = "192.168.1.10"
    password = "super_secret_password"
```

**Correct: Environment-based configuration**
```python
import os

class DatabaseConfig:
    # Loaded from the environment
    host: str = os.getenv("DB_HOST", "localhost")
    password: str = os.environ["DB_PASSWORD"] # Will raise KeyError if missing, failing fast
```

### 5. Naming Conventions and Code Style
Code must adhere strictly to PEP 8 standards. Naming must be descriptive, unambiguous, and convey the exact purpose of the variable or function.

*   `snake_case` for variables, functions, and modules.
*   `PascalCase` for classes.
*   `UPPER_SNAKE_CASE` for constants.

**Incorrect: Ambiguous and inconsistent naming**
```python
class user_manager:
    def DoStuff(self, x, y):
        Val = x + y
        return Val
```

**Correct: Standardized and descriptive naming**
```python
class UserManager:
    def calculate_user_retention(self, active_users: int, total_users: int) -> float:
        retention_rate = active_users / total_users
        return retention_rate
```

### 6. Centralized Error Handling
Do not clutter business logic with excessive, repetitive try-except blocks that handle the same generic errors. Implement centralized exception handlers at the application level to catch and format specific domain exceptions.

**Incorrect: Redundant handling**
```python
@app.get("/resource/1")
def get_resource_one():
    try:
        return service.get_one()
    except DatabaseConnectionError:
        return {"error": "Database offline"}, 503

@app.get("/resource/2")
def get_resource_two():
    try:
        return service.get_two()
    except DatabaseConnectionError:
        return {"error": "Database offline"}, 503
```

**Correct: Centralized handling**
```python
# Defined once at the application level
@app.exception_handler(DatabaseConnectionError)
def handle_db_error(request, exc):
    return JSONResponse(
        status_code=503,
        content={"detail": "Service unavailable due to database connectivity."}
    )
```
