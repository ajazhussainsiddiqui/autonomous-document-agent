from typing import List, Annotated
from pydantic import BaseModel, Field
from langgraph.graph.message import MessagesState
import operator


class TaskItem(BaseModel):
    title: str = Field(description="The section title")
    description: str = Field(description="What this section should cover")


class ExecutionPlan(BaseModel):
    document_title: str = Field(description="The overall document title")
    tasks: List[TaskItem] = Field(description="Ordered list of sections to write")


class FeedbackNode(BaseModel):
    is_pass: bool = Field(
        description="Does the generated section adequately fulfill the task description?"
    )
    feedback: str = Field(
        default="",
        description="If doesn't pass then give very brief reason"
    )


class AgentState(MessagesState):
    plan: ExecutionPlan = None
    current_task_index: int = 0
    last_section: str = ""
    completed_sections: Annotated[List[str], operator.add] = []
    final_doc_path: str = ""
    feedback: str = ""


class AgentRequest(BaseModel):
    request: str