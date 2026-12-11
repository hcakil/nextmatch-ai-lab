"""Alfred's email workflow from the HF Agents Course, Unit 2.3 (LangGraph).

Follows the course code. Differences from the course:
- Gemini (langchain-google-genai) instead of OpenAI (langchain_openai).
- A plain Python file with `uv` instead of a Colab notebook, so there is no
  `%pip install` and the API key comes from `learning/.env`.
- Gemini returns `response.content` as a list of blocks, so the nodes read
  `response.text` (a plain string) instead.
"""

import os
from typing import Any, Dict, List, Literal, Optional, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from langfuse import get_client
from langfuse.langchain import CallbackHandler
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

# The course reads the key from Colab secrets; here it comes from learning/.env
# (see .env.example: GEMINI_API_KEY and GEMINI_MODEL).
load_dotenv()


# Step 1: Define our state
class EmailState(TypedDict):
    # The email being processed
    email: Dict[str, Any]  # Contains subject, sender, body, etc.

    # Category of the email (inquiry, complaint, etc.)
    email_category: Optional[str]

    # Reason why the email was marked as spam
    spam_reason: Optional[str]

    # Analysis and decisions
    is_spam: Optional[bool]

    # Response generation
    email_draft: Optional[str]

    # Processing metadata
    messages: List[Dict[str, Any]]  # Track conversation with LLM for analysis


# Step 2: Define our nodes
# Initialize our LLM. The course uses ChatOpenAI(temperature=0); we use Gemini.
# gemini-2.5-flash ignores `temperature` (it warns), so it is left out here.
model = ChatGoogleGenerativeAI(
    model=os.environ["GEMINI_MODEL"],
    google_api_key=os.environ["GEMINI_API_KEY"],
)


class Classification(BaseModel):
    """What the LLM must return for each email."""

    is_spam: bool = Field(description="True only if the email is spam or a scam")
    spam_reason: Optional[str] = Field(
        default=None, description="Why it is spam; null when legitimate"
    )
    category: Optional[Literal["inquiry", "complaint", "thank you", "request", "information", "other"]] = Field(
        default=None, description="Category when legitimate; null when spam"
    )


# Ask Gemini for JSON that matches `Classification` instead of free text.
classifier = model.with_structured_output(Classification)


def read_email(state: EmailState):
    """Alfred reads and logs the incoming email"""
    email = state["email"]

    # Here we might do some initial preprocessing
    print(f"Alfred is processing an email from {email['sender']} with subject: {email['subject']}")

    # No state changes needed here
    return {}


def classify_email(state: EmailState):
    """Alfred uses an LLM to determine if the email is spam or legitimate"""
    email = state["email"]

    # Prepare our prompt for the LLM
    prompt = f"""
    As Alfred the butler, analyze this email and determine if it is spam or legitimate.

    Email:
    From: {email['sender']}
    Subject: {email['subject']}
    Body: {email['body']}

    First, determine if this email is spam. If it is spam, explain why.
    If it is legitimate, categorize it (inquiry, complaint, thank you, etc.).
    """

    # Call the LLM. The course parses free text with `"spam" in text`, which
    # misfires when a legitimate email's analysis mentions the word "spam"
    # ("no spam indicators", "isn't spam"). Structured output removes the parsing.
    messages = [HumanMessage(content=prompt)]
    result = classifier.invoke(messages)

    # Update messages for tracking
    new_messages = state.get("messages", []) + [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": result.model_dump_json()},
    ]

    # Return state updates
    return {
        "is_spam": result.is_spam,
        "spam_reason": result.spam_reason if result.is_spam else None,
        "email_category": None if result.is_spam else result.category,
        "messages": new_messages,
    }


def handle_spam(state: EmailState):
    """Alfred discards spam email with a note"""
    print(f"Alfred has marked the email as spam. Reason: {state['spam_reason']}")
    print("The email has been moved to the spam folder.")

    # We're done processing this email
    return {}


def draft_response(state: EmailState):
    """Alfred drafts a preliminary response for legitimate emails"""
    email = state["email"]
    category = state["email_category"] or "general"

    # Prepare our prompt for the LLM
    prompt = f"""
    As Alfred the butler, draft a polite preliminary response to this email.

    Email:
    From: {email['sender']}
    Subject: {email['subject']}
    Body: {email['body']}

    This email has been categorized as: {category}

    Draft a brief, professional response that Mr. Hugg can review and personalize before sending.
    """

    # Call the LLM
    messages = [HumanMessage(content=prompt)]
    response = model.invoke(messages)

    # Update messages for tracking
    new_messages = state.get("messages", []) + [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": response.text},
    ]

    # Return state updates
    return {
        "email_draft": response.text,
        "messages": new_messages,
    }


def notify_mr_hugg(state: EmailState):
    """Alfred notifies Mr. Hugg about the email and presents the draft response"""
    email = state["email"]

    print("\n" + "=" * 50)
    print(f"Sir, you've received an email from {email['sender']}.")
    print(f"Subject: {email['subject']}")
    print(f"Category: {state['email_category']}")
    print("\nI've prepared a draft response for your review:")
    print("-" * 50)
    print(state["email_draft"])
    print("=" * 50 + "\n")

    # We're done processing this email
    return {}


# Step 3: Define our routing logic
def route_email(state: EmailState) -> str:
    """Determine the next step based on spam classification"""
    if state["is_spam"]:
        return "spam"
    else:
        return "legitimate"


# Step 4: Create the StateGraph and define edges
# Create the graph
email_graph = StateGraph(EmailState)

# Add nodes
email_graph.add_node("read_email", read_email)
email_graph.add_node("classify_email", classify_email)
email_graph.add_node("handle_spam", handle_spam)
email_graph.add_node("draft_response", draft_response)
email_graph.add_node("notify_mr_hugg", notify_mr_hugg)

# Start the edges
email_graph.add_edge(START, "read_email")
# Add edges - defining the flow
email_graph.add_edge("read_email", "classify_email")

# Add conditional branching from classify_email
email_graph.add_conditional_edges(
    "classify_email",
    route_email,
    {
        "spam": "handle_spam",
        "legitimate": "draft_response",
    },
)

# Add the final edges
email_graph.add_edge("handle_spam", END)
email_graph.add_edge("draft_response", "notify_mr_hugg")
email_graph.add_edge("notify_mr_hugg", END)

# Compile the graph
compiled_graph = email_graph.compile()


# Step 5: Run the application
# The course runs this at the top level of a notebook cell. In a file it sits
# behind a main guard so that importing this module does not call the LLM.
if __name__ == "__main__":
    # Example legitimate email
    legitimate_email = {
        "sender": "john.smith@example.com",
        "subject": "Question about your services",
        "body": "Dear Mr. Hugg, I was referred to you by a colleague and I'm interested in learning more about your consulting services. Could we schedule a call next week? Best regards, John Smith",
    }

    # Example spam email
    spam_email = {
        "sender": "winner@lottery-intl.com",
        "subject": "YOU HAVE WON $5,000,000!!!",
        "body": "CONGRATULATIONS! You have been selected as the winner of our international lottery! To claim your $5,000,000 prize, please send us your bank details and a processing fee of $100.",
    }

    # Step 6: trace every run in Langfuse. The handler reads LANGFUSE_PUBLIC_KEY,
    # LANGFUSE_SECRET_KEY and LANGFUSE_BASE_URL from the environment (.env).
    langfuse_handler = CallbackHandler()

    # Process the legitimate email
    print("\nProcessing legitimate email...")
    legitimate_result = compiled_graph.invoke(
        {
            "email": legitimate_email,
            "is_spam": None,
            "spam_reason": None,
            "email_category": None,
            "email_draft": None,
            "messages": [],
        },
        config={"callbacks": [langfuse_handler]},
    )

    # Process the spam email
    print("\nProcessing spam email...")
    spam_result = compiled_graph.invoke(
        {
            "email": spam_email,
            "is_spam": None,
            "spam_reason": None,
            "email_category": None,
            "email_draft": None,
            "messages": [],
        },
        config={"callbacks": [langfuse_handler]},
    )

    # Traces are sent in the background; flush so a short script does not exit
    # before they are delivered.
    get_client().flush()
