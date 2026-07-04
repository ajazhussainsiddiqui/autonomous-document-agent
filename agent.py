from langgraph.graph import StateGraph, START, END
from models import AgentState, ExecutionPlan, FeedbackNode
from config import model
from document_builder import build_word_document
from loguru import logger


def generate_execution_plan(state: AgentState):

    user_request = state["messages"][-1].content
    planner_prompt = f"""
    You are an expert project planner and operations agent.
    Analyze the following user request and generate a structured outline/execution plan
    for a professional business or technical document.
    Break it down into logical sequential sections (tasks) required to complete the file.

    User Request: "{user_request}"
    """
    structured_model = model.with_structured_output(ExecutionPlan)
    plan: ExecutionPlan = structured_model.invoke(planner_prompt)

    logger.info(f"[PLANNER] Generated document plan: '{plan.document_title}'")
    for i, t in enumerate(plan.tasks, 1):
        logger.info(f"    {i}. {t.title}")
        logger.info(f"          - {t.description}")
    logger.info("=" * 50)

    return {"plan": plan, "completed_sections": [], "current_task_index": 0}


def execute_task(state: AgentState):
    
    plan: ExecutionPlan = state["plan"]
    idx = state["current_task_index"]
    task = plan.tasks[idx]
    feedback = state.get("feedback", "")

    history = ""
    if state["completed_sections"]:
        for prev in state["completed_sections"]:
            lines = prev.split("\n", 1)
            history += f"- {lines[0]}"

    if feedback:
        writer_prompt = f"""
        You are an elite corporate technical writer.
        The previous draft for the section "{task.title}" was rejected by the QA reviewer.
        Reviewer Feedback: {feedback}
        Please rewrite the section to address the feedback while maintaining the original goal.
        Section Context/Goal: {task.description}
        Provide deep, professional, markdown-structured paragraphs.
        """
    else:
        writer_prompt = f"""
        You are an elite corporate technical writer and domain expert.
        We are generating a comprehensive document titled: "{plan.document_title}".
        Your current objective is to write the complete content for the section: **{task.title}**.
        Section Context/Goal: {task.description}
        Previously generated section summaries for alignment:
        {history}

        RULES:
        - Provide deep, professional, markdown-structured paragraphs.
        - Do NOT include introductory conversational filler. Start directly with the text.
        - Do NOT repeat the section title in the body.
        """

    content = model.invoke(writer_prompt).content
    section_output = f"{task.title}{content}"

    logger.info(
        f"[WRITER] {'Revised' if feedback else 'Completed'} section "
        f"{idx + 1}/{len(plan.tasks)}: '{task.title}'"
    )

    return {"last_section": section_output, "feedback": ""}


def review_section(state: AgentState):
   
    plan = state["plan"]
    idx = state["current_task_index"]
    task = plan.tasks[idx]
    last_section = state["last_section"]

    feedback_prompt = f"""
    You are an expert quality assurance reviewer.
    Evaluate the following generated section for a document.

    Task Title: {task.title}
    Task Description: {task.description}

    Generated Section:
    {last_section}

    Does the generated section adequately fulfill the task description?
    Is it professional, detailed, and well-structured?
    """

    structured_model = model.with_structured_output(FeedbackNode)
    feedback: FeedbackNode = structured_model.invoke(feedback_prompt)

    if feedback.is_pass:
        logger.success(f"[REVIEWER] Section '{task.title}' PASSED review.")
        return {
            "completed_sections": [last_section],
            "last_section": "",
            "current_task_index": idx + 1,
            "feedback": "",
        }
    else:
        logger.warning(
            f"[REVIEWER] Section '{task.title}' FAILED review. "
            f"Reason: {feedback.feedback}"
        )
        return {"feedback": feedback.feedback}


def route_after_review(state: AgentState):
   
    if state.get("feedback"):
        return "revise"
    if state["current_task_index"] < len(state["plan"].tasks):
        return "continue_writing"
    return "build_document"


# Build the Graph
workflow = StateGraph(AgentState)
workflow.add_node("planner", generate_execution_plan)
workflow.add_node("writer", execute_task)
workflow.add_node("reviewer", review_section)
workflow.add_node("builder", build_word_document)

workflow.add_edge(START, "planner")
workflow.add_edge("planner", "writer")
workflow.add_edge("writer", "reviewer")
workflow.add_conditional_edges("reviewer", route_after_review, {"revise": "writer", "continue_writing": "writer", "build_document": "builder"})
workflow.add_edge("builder", END)

app = workflow.compile()