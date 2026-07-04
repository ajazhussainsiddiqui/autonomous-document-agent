import os
from fastapi import FastAPI
from fastapi.responses import FileResponse
import uvicorn


from models import AgentRequest
from agent import app as agent_app

app = FastAPI(title="Autonomous Document Agent")



@app.post("/agent")
async def run_agent(req: AgentRequest):

    config = {"configurable": {"thread_id": "session_1"}}
    final_state = agent_app.invoke({"messages": [{"role": "user", "content": req.request}]}, config=config)

    file_path = final_state["final_doc_path"]
    plan = final_state["plan"]

    headers = {
        "Document-Title": plan.document_title,
        "Total-Sections": str(len(plan.tasks)),
        "Task-List": ", ".join([t.title for t in plan.tasks]),
        "Status": "success",
        "Message": "Document planned, written, reviewed, and built successfully.",
    }

    return FileResponse(
        path=file_path,
        filename=os.path.basename(file_path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=headers,
    )


if __name__ == "__main__":
    uvicorn.run("main:fast_api", host="0.0.0.0", port=8000, reload=True)