from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import ollama
import json
from typing import List, Optional
import time
import statistics

app = FastAPI(title="Local AI API", version="1.0.0")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    role: str  # "user" or "assistant"
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]
    model: Optional[str] = "llama3"
    options: Optional[dict] = None
    stream: Optional[bool] = True
    max_history: Optional[int] = 6  # Limit history for faster response

@app.get("/")
async def root():
    return {"message": "Local AI API is running", "status": "ok"}

@app.get("/api/models")
async def list_models():
    """List available Ollama models"""
    try:
        response = ollama.list()
        # Handle both old and new API formats
        models = response.get("models", []) if isinstance(response, dict) else []
        model_names = []
        for m in models:
            if isinstance(m, dict):
                name = m.get("name") or m.get("model", "")
            else:
                name = str(m)
            if name:
                model_names.append(name)
        return {"models": model_names}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list models: {str(e)}")

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """Chat endpoint - supports both streaming and non-streaming"""
    
    # Convert messages to list of dicts
    all_messages = [{"role": m.role, "content": m.content} for m in request.messages]
    
    # Limit history for faster response
    max_hist = request.max_history or 6
    if len(all_messages) > max_hist:
        messages = all_messages[-max_hist:]
    else:
        messages = all_messages
    
    # Faster inference options
    default_options = {
        "num_ctx": 2048,
        "num_predict": 256,
        "num_thread": 8,
        "temperature": 0.7,
    }
    options = {**default_options, **(request.options or {})}
    
    # Non-streaming mode - faster for short responses
    if not request.stream:
        try:
            response = ollama.chat(
                model=request.model,
                messages=messages,
                stream=False,
                options=options
            )
            if hasattr(response, 'message'):
                content = response.message.content if hasattr(response.message, 'content') else ""
            elif isinstance(response, dict):
                content = response.get("message", {}).get("content", "")
            else:
                content = str(response)
            return {"content": content, "done": True}
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    # Streaming mode
    def generate():
        try:
            stream = ollama.chat(
                model=request.model,
                messages=messages,
                stream=True,
                options=options
            )
            
            for chunk in stream:
                if hasattr(chunk, 'message'):
                    content = chunk.message.content if hasattr(chunk.message, 'content') else ""
                elif isinstance(chunk, dict):
                    content = chunk.get("message", {}).get("content", "")
                else:
                    content = ""
                    
                if content:
                    yield f"data: {json.dumps({'content': content})}\n\n"
            
            yield f"data: {json.dumps({'done': True})}\n\n"
            
        except GeneratorExit:
            pass
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        iter(generate()),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )

@app.post("/api/chat/sync")
async def chat_sync(request: ChatRequest):
    """Non-streaming chat endpoint for testing"""
    try:
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        
        response = ollama.chat(
            model=request.model,
            messages=messages,
            stream=False
        )
        
        # Handle both dict and object response formats
        if hasattr(response, 'message'):
            content = response.message.content if hasattr(response.message, 'content') else ""
        elif isinstance(response, dict):
            content = response.get("message", {}).get("content", "")
        else:
            content = str(response)
        
        return {
            "content": content,
            "model": request.model
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/speedtest")
async def speedtest(model: str = "llama3", runs: int = 3):
    """
    Speed test suite - like unit tests for performance
    Tests different scenarios and reports timing statistics
    """
    
    results = {
        "model": model,
        "runs_per_test": runs,
        "tests": [],
        "summary": {}
    }
    
    # Test cases
    test_cases = [
        {
            "name": "simple_greeting",
            "messages": [{"role": "user", "content": "hi"}],
            "options": {"num_predict": 20}
        },
        {
            "name": "short_question",
            "messages": [{"role": "user", "content": "What is 2+2?"}],
            "options": {"num_predict": 30}
        },
        {
            "name": "medium_question",
            "messages": [{"role": "user", "content": "Explain Python in one sentence."}],
            "options": {"num_predict": 50}
        },
        {
            "name": "with_context",
            "messages": [
                {"role": "user", "content": "My name is John."},
                {"role": "assistant", "content": "Nice to meet you, John!"},
                {"role": "user", "content": "What is my name?"}
            ],
            "options": {"num_predict": 30}
        },
        {
            "name": "longer_context",
            "messages": [
                {"role": "user", "content": "I like pizza."},
                {"role": "assistant", "content": "Pizza is delicious!"},
                {"role": "user", "content": "I also like pasta."},
                {"role": "assistant", "content": "Italian food is great!"},
                {"role": "user", "content": "What foods do I like?"}
            ],
            "options": {"num_predict": 50}
        }
    ]
    
    all_times = []
    
    for test in test_cases:
        test_result = {
            "name": test["name"],
            "messages_count": len(test["messages"]),
            "max_tokens": test["options"]["num_predict"],
            "runs": [],
            "status": "PASS"
        }
        
        times = []
        for i in range(runs):
            start = time.time()
            try:
                options = {"num_ctx": 2048, "num_thread": 8, **test["options"]}
                resp = ollama.chat(
                    model=model,
                    messages=test["messages"],
                    stream=False,
                    options=options
                )
                elapsed = time.time() - start
                times.append(elapsed)
                
                # Get response content
                if hasattr(resp, 'message'):
                    content = resp.message.content if hasattr(resp.message, 'content') else ""
                elif isinstance(resp, dict):
                    content = resp.get("message", {}).get("content", "")
                else:
                    content = str(resp)
                
                test_result["runs"].append({
                    "run": i + 1,
                    "time_seconds": round(elapsed, 3),
                    "response_length": len(content)
                })
            except Exception as e:
                test_result["status"] = "FAIL"
                test_result["error"] = str(e)
                break
        
        if times:
            test_result["stats"] = {
                "min": round(min(times), 3),
                "max": round(max(times), 3),
                "avg": round(statistics.mean(times), 3),
                "median": round(statistics.median(times), 3)
            }
            all_times.extend(times)
        
        results["tests"].append(test_result)
    
    # Summary
    passed = sum(1 for t in results["tests"] if t["status"] == "PASS")
    failed = len(results["tests"]) - passed
    
    results["summary"] = {
        "total_tests": len(results["tests"]),
        "passed": passed,
        "failed": failed,
        "total_time_seconds": round(sum(all_times), 3) if all_times else 0,
        "avg_time_per_request": round(statistics.mean(all_times), 3) if all_times else 0,
        "status": "ALL PASS ✅" if failed == 0 else f"{failed} FAILED ❌"
    }
    
    return results


@app.get("/api/speedtest/quick")
async def speedtest_quick(model: str = "llama3"):
    """Quick single-run speed test"""
    
    tests = [
        ("ping", [{"role": "user", "content": "hi"}], 10),
        ("short", [{"role": "user", "content": "Say hello"}], 20),
        ("medium", [{"role": "user", "content": "What is Python?"}], 50),
    ]
    
    results = []
    for name, messages, max_tokens in tests:
        start = time.time()
        try:
            resp = ollama.chat(
                model=model,
                messages=messages,
                stream=False,
                options={"num_ctx": 2048, "num_predict": max_tokens, "num_thread": 8}
            )
            elapsed = time.time() - start
            results.append({
                "test": name,
                "time": round(elapsed, 3),
                "status": "✅"
            })
        except Exception as e:
            results.append({
                "test": name,
                "time": 0,
                "status": "❌",
                "error": str(e)
            })
    
    total = sum(r["time"] for r in results)
    return {
        "model": model,
        "tests": results,
        "total_time": round(total, 3),
        "avg_time": round(total / len(results), 3) if results else 0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
